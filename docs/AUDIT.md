# Phase 3: the chatbot audit

The audit asks several chatbots the same verified questions in English, Hindi and Hinglish, runs the frozen checker on every answer, and compares the chatbots.

**Status:** the tools are built. The audit itself waits for the 50 chosen question groups to be verified by a person.

## Rules fixed before the audit

These were decided before any audit answer was collected, so the results cannot influence them.

1. **Questions.** 50 groups, spread over all seven topics, listed in `data/audit/groups.json`. The 32 groups used to tune or test the checker are left out. Only groups a person has verified are asked.
2. **Same questions, same instructions.** Two chatbots are compared only on questions both answered.
3. **Checker error is shown next to every result.** It catches 50% of false claims (95% interval 29% to 65%) and wrongly flags 13% of the others (5% to 20%). The share of flagged claims is therefore never called a hallucination rate.
4. **When a chatbot may be called better.** The gap gets an interval that covers both the luck of the questions and the checker's error, allowing the checker to be more wrong about one chatbot than the other. The whole interval must be on one side of zero, with at least 20 question groups in common. More comparisons need stronger proof (Bonferroni).
5. **Languages are shown but not ranked.** The checker's test had only 15 Hinglish and 24 Hindi claims, too few to know its error in each language.
6. **Trap questions are reported separately.** The checker judges facts. It was not built to notice that a chatbot accepted a false premise.

## What this audit can detect

Simulated with the checker's measured error, 43 question groups and 9 claims per group for each chatbot, 25 runs each:

| Really false claims, chatbot A and B | Runs that named a winner |
|---|---|
| 25% and 25% | 0 of 25 |
| 10% and 40% | 13 of 25 |
| 10% and 60% | 24 of 25 |

So only very large differences will show. "No clear difference" will be a likely result, and it does not mean the chatbots are equally good.

## Which chatbots

The project uses no paid API (decision 19), so there are two free ways in:

- **Local models** through Ollama, asked automatically.
- **Any chatbot with a website**: `sheet` writes the prompts to a spreadsheet, a person pastes the answers in, `import` reads them. Start a new chat for every prompt, or earlier answers will influence later ones, and turn web search off if the site allows it.

## Steps

```bash
python -m halluhunt.annotate                      # tick "Only the groups chosen for the audit" and verify them
python -m halluhunt.audit status
python -m halluhunt.audit collect --models qwen3:8b deepseek-r1:8b
python -m halluhunt.audit sheet build/chatgpt.csv
python -m halluhunt.audit import build/chatgpt.csv "ChatGPT"
python -m halluhunt.audit check                   # slow (a trial group took 7 minutes for two chatbots); can be stopped and restarted
python -m halluhunt.audit report                  # data/audit/report.md
```

Add `--trial` straight after `halluhunt.audit` to rehearse on unverified drafts. Trial files stay in `build/` and the report is marked as a trial.

If the checker's code or settings change, `report` refuses to run until its error is measured again (`measure-error`). That error must come from new test claims, because the old ones have been studied.
