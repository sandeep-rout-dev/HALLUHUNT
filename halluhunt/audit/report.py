"""Turn the audit's verdicts into a report that never claims more than the checker can show."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations

from halluhunt.dataset.schema import Lang, QuestionGroup

from .run import AnswerVerdict, AuditAnswer, is_current
from .stats import FALSE, MIN_GROUPS, CheckerError, compare, rate_interval

LANGS = {"en": "English", "hi": "Hindi", "hinglish": "Hinglish"}


def _summary(verdicts: list[AnswerVerdict]) -> dict:
    labels = Counter(c.label for v in verdicts for c in v.claims)
    n, groups = sum(labels.values()), defaultdict(lambda: [0, 0])
    for v in verdicts:
        g = groups[v.question_id.rsplit("-", 1)[0]]
        g[0] += sum(c.label == FALSE for c in v.claims)
        g[1] += len(v.claims)
    return {"answers": len(verdicts), "no_claims": sum(not v.claims for v in verdicts), "claims": n,
            "flagged": labels[FALSE], "supported": labels["supported"], "undecided": labels["not_enough_evidence"],
            "flagged_rate": labels[FALSE] / n if n else None,
            "interval": rate_interval([tuple(g) for g in groups.values()]) if n else None}


def build(groups: list[QuestionGroup], answers: list[AuditAnswer], verdicts: list[AnswerVerdict], error: CheckerError,
          checker: str, drafts: bool = False) -> dict:
    if error.checker != checker:
        raise ValueError(f"the error rates were measured on checker {error.checker}, but this is {checker}")
    questions = {g.question_id(lang): (g, g.questions[lang]) for g in groups for lang in Lang}
    by_key = {(v.model, v.question_id): v for v in verdicts}
    good: dict[str, dict[str, AnswerVerdict]] = defaultdict(dict)
    unchecked = outdated = 0
    for a in answers:
        v = by_key.get((a.model, a.question_id))
        if a.question_id not in questions or questions[a.question_id][1] != a.question:
            outdated += 1
        elif not is_current(v, a, checker):
            unchecked += 1
        else:
            good[a.model][a.question_id] = v

    plain = {m: {q: v for q, v in vs.items() if not questions[q][0].is_trap} for m, vs in good.items()}
    models = {}
    for m in sorted(good):
        models[m] = {"all": _summary(list(plain[m].values())),
                     "traps": _summary([v for q, v in good[m].items() if q not in plain[m]]),
                     "by_language": {lang: _summary([v for q, v in plain[m].items() if q.endswith("-" + lang)])
                                     for lang in LANGS},
                     "mistakes": dict(Counter(c.mistake or "other" for v in plain[m].values() for c in v.claims
                                              if c.label == FALSE).most_common())}

    pairs = list(combinations(models, 2))
    comparisons = []
    for a, b in pairs:
        counts: dict[str, list[list[int]]] = defaultdict(lambda: [[0, 0], [0, 0]])
        for q in plain[a].keys() & plain[b].keys():
            for side, v in enumerate((plain[a][q], plain[b][q])):
                cell = counts[questions[q][0].id][side]
                cell[0] += sum(c.label == FALSE for c in v.claims)
                cell[1] += len(v.claims)
        paired = {g: (tuple(x), tuple(y)) for g, (x, y) in sorted(counts.items())}
        r = compare(paired, error, len(pairs))
        comparisons.append(r | {"a": a, "b": b, "better": {"a": a, "b": b, None: None}[r["better"]]})

    caught, alarm = error.intervals()
    return {"trial": drafts, "checker": checker, "groups": len(groups), "unchecked": unchecked, "outdated": outdated,
            "checker_error": {"caught": error.caught, "caught_interval": caught, "false_alarm": error.false_alarm,
                              "false_alarm_interval": alarm, "false_claims": sum(g[1] for g in error.groups),
                              "other_claims": sum(g[3] for g in error.groups)},
            "models": models, "comparisons": comparisons}


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{x:.0%}"


def _rate(s: dict) -> str:
    if s["flagged_rate"] is None:
        return "–"
    lo, hi = s["interval"]
    return f"{_pct(s['flagged_rate'])} ({lo:.0%} to {hi:.0%}, n={s['claims']})"


def to_markdown(r: dict) -> str:
    e = r["checker_error"]
    (cl, ch), (fl, fh) = e["caught_interval"], e["false_alarm_interval"]
    out = ["# Chatbot audit", ""]
    if r["trial"]:
        out += ["> **TRIAL RUN on unverified draft questions. Do not publish or quote these numbers.**", ""]
    out += [f"{r['groups']} question groups, checker version `{r['checker']}`.", "", "## How wrong the checker is", "",
            f"- It catches **{_pct(e['caught'])}** of false claims (95% interval {cl:.0%} to {ch:.0%}, "
            f"{e['false_claims']} false claims tested).",
            f"- It wrongly flags **{_pct(e['false_alarm'])}** of the other claims (95% interval {fl:.0%} to {fh:.0%}, "
            f"{e['other_claims']} claims tested).", "",
            "So a flagged rate below is **not** a hallucination rate. It only helps to compare chatbots, "
            "and only when the gap is larger than this error.", "", "## Claims flagged as false", "",
            "The intervals in the tables cover question luck only, not the checker's mistakes.", "",
            "| Chatbot | All languages | " + " | ".join(LANGS.values()) + " |", "|---|---|" + "---|" * len(LANGS)]
    for m, s in r["models"].items():
        out.append(f"| {m} | {_rate(s['all'])} | " + " | ".join(_rate(s["by_language"][x]) for x in LANGS) + " |")
    out += ["", "Languages are shown but not ranked: the checker's own error in each language is not known well enough.",
            "", "## Which chatbot is better?", ""]
    if not r["comparisons"]:
        out.append("Only one chatbot has been checked, so there is nothing to compare.")
    for c in r["comparisons"]:
        if c["gap"] is None:
            out.append(f"- **{c['a']} and {c['b']}**: no checked questions in common.")
            continue
        verdict = f"{c['better']} is better" if c["better"] else "No clear difference"
        few = f" Fewer than {MIN_GROUPS} groups is too few to call a winner." if c["too_few"] else ""
        out.append(f"- **{c['a']} and {c['b']}: {verdict}.** Gap {c['gap'] * 100:+.0f} points, interval "
                   f"{c['low'] * 100:+.0f} to {c['high'] * 100:+.0f} including checker error, "
                   f"{c['groups']} question groups in common.{few}")
    out += ["", "A chatbot is called better only when the whole interval is on one side of zero.", "", "## Details", "",
            "| Chatbot | Answers | Without a checkable claim | Supported | Flagged | Not enough evidence |",
            "|---|---|---|---|---|---|"]
    for m, s in r["models"].items():
        a = s["all"]
        out.append(f"| {m} | {a['answers']} | {a['no_claims']} | {a['supported']} | {a['flagged']} | {a['undecided']} |")
    out += ["", "**Trap questions** (about things that are false or do not exist) are kept out of everything above, "
            "because the checker was not built to notice that a chatbot accepted a false premise:", ""]
    out += [f"- {m}: {s['traps']['answers']} answers, {s['traps']['flagged']} of {s['traps']['claims']} claims flagged"
            for m, s in r["models"].items()]
    out += ["", "**Mistake types** among flagged claims:", ""]
    out += [f"- {m}: " + (", ".join(f"{k.replace('_', ' ')} {n}" for k, n in s["mistakes"].items()) or "none")
            for m, s in r["models"].items()]
    if r["unchecked"] or r["outdated"]:
        out += ["", f"Left out: {r['unchecked']} answers not checked yet, {r['outdated']} to questions that changed "
                "or are not in the audit."]
    return "\n".join(out) + "\n"
