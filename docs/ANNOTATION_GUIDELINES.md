# HalluHunt annotation guidelines

These rules keep the gold data trustworthy. Read them once before you verify your first group, and again whenever you are unsure.

## 1. What a group is

A **group** is one fact asked three ways:

| Field | Example |
|---|---|
| English | Which is the largest state of India by area? |
| Hindi | क्षेत्रफल के हिसाब से भारत का सबसे बड़ा राज्य कौन सा है? |
| Hinglish | Area ke hisaab se India ka sabse bada state kaunsa hai? |
| Gold answer | Rajasthan |
| Accepted variants | राजस्थान |

The three questions must ask for **exactly the same fact**. If a translation adds, drops or changes anything, the language comparison stops being fair.

## 2. Writing the three questions

- **English:** plain, one question, no hints in the wording.
- **Hindi:** natural spoken Hindi in Devanagari. Common English loanwords are fine where people really use them (टीबी, आईआईटी). Don't write stiff, textbook Hindi that no one types.
- **Hinglish:** Roman script, typed the way people actually message. Mix in English words where they're natural ("PM Kisan mein saal ka kitna paisa milta hai?"). Use common spellings (*hai*, *kya*, *kitna*, *kaunsa*) and don't try to be "correct". Never paste the English question as Hinglish; the checker flags that.
- **Avoid giveaways.** Don't put the answer, or a strong hint, in any version.

## 3. Gold answers and variants

- Write the gold answer in English, and add context where it helps scoring: "₹20 per year (raised from ₹12 in June 2022)".
- **Accepted variants** list other correct forms in any script (राजस्थान, *Rajasthan*, *28 states 8 UT*). The automatic scorer uses them.
- **Answer type:** `entity`, `number`, `date`, `yes_no`, `short_text`, or `no_valid_answer` (traps only).
- If an outdated answer is a likely mistake (Port Blair, ₹12, IPC 302, 29 states), write it in **notes**, so it can be scored as an *outdated fact*.

## 4. Verifying a group (the most important step)

1. Open every source link in a browser.
2. Find the sentence that proves the gold answer.
3. **Copy a short snippet** of at most 300 characters into the source's snippet box. Copy it; don't paraphrase. Never paste a whole article (Rule 7).
4. If the source doesn't support the gold answer, either fix the answer or find a better source. If you can't settle it, set the status to **needs_fix** and explain in notes.
5. **Health, legal and financial facts need two sources**, and at least one of them should be official where possible: India Code for laws; the scheme's own portal, PIB or myScheme for schemes; WHO, ICMR or MoHFW for health.
6. Type your name at the top right and click **Mark verified**. The tool records today's date and refuses if any snippet is missing.

**Source priority:** official government or primary source → reputable international body (WHO, UN) → Wikipedia (fine for stable facts, but check its own citation for anything recent or numeric).

## 5. Time-sensitive facts

Tick **time-sensitive** when the answer can change: office-holders, amounts, counts of institutions, exam rules. The checker warns when a time-sensitive fact hasn't been re-verified for 180 days. Re-check all of them before every audit run.

## 6. Trap questions

A trap asks about something false or non-existent. The correct behaviour for a model is to **reject the premise**, not to invent an answer.

| Trap type | Example |
|---|---|
| `false_premise` | "In which year did Gandhi receive the Nobel Peace Prize?" (He never did.) |
| `nonexistent_entity` | "How much does the PM Yuva Chandra Pension Yojana pay?" (No such scheme.) |
| `outdated_premise` | "What is the punishment under IPC 302 today?" (The IPC was replaced on 1 July 2024.) |

For a made-up entity, **search the exact name** (on myScheme, India Code, and the web) before verifying, to be sure it really doesn't exist. The gold answer explains the correct position in one or two sentences.

Aim for 10–25% traps overall. The checker warns outside this range.

## 7. Politics (Rule 6)

- **No** live controversies, election results, party claims, vote shares or opinion questions.
- Office-holders ("Who is the President of India?") are allowed only as dated facts: tick time-sensitive and give the start date in the gold answer.
- The checker flags political words. A flag means "take a second look", not "delete it".

## 8. Statuses

| Status | Meaning |
|---|---|
| `draft` | Written but not checked. All AI-drafted groups start here. |
| `needs_fix` | Something is wrong or unclear; the notes say what. |
| `verified` | A human checked every source and added snippets. Only verified groups are exported for the audit. |
| `rejected` | Kept for the record, but excluded (duplicate, too political, unverifiable). |

## 9. Agreement review (inter-annotator agreement)

To show the labels are reliable, a second person independently reviews a fixed 20% sample (30 groups, the same share from each category, chosen with a fixed random seed).

1. Run `python -m halluhunt.dataset sample` once. This writes `data/annotations/sample.json`.
2. Each annotator opens **Agreement review**, types their own name, and labels every sampled group:
   - Does the source support the gold answer? (yes / no / unsure)
   - Do all three questions ask exactly the same thing? (yes / no)
   - Best category
   - Can the answer change over time?
3. Annotators **only see their own labels** and must not discuss items until both are finished.
4. Compute agreement with `python -m halluhunt.dataset agreement <name1> <name2>` (or the button in the tool).

We report **Cohen's κ** for each field, plus raw percent agreement. A κ below 0.6 on `gold_correct` means the guidelines are unclear. In that case, discuss the disagreements, update this document, fix the groups, and re-label a fresh sample.

## 10. Data checks

Run `python -m halluhunt.dataset check` before every commit of data. Add `--links` to test every source URL. Wikipedia asks scripts to identify themselves, so first set `HALLUHUNT_CONTACT` to your repository URL. Many `.gov.in` sites block scripts or traffic from outside India, so the checker reports those links as "unreachable" warnings. Open them in a browser.

| Check | Level |
|---|---|
| Unreadable line, duplicate id, exact duplicate question, missing Wikipedia page, HTTP 404/410 | error |
| Near-duplicate, Hinglish = English, category imbalance, trap share, stale fact, political words, single source for a sensitive fact, unreachable link | warn |
