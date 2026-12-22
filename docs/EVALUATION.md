# Checker evaluation (step 2f)

First accuracy test of the checker on real chatbot answers. The checker was frozen before the run (commit `7fbf870`).

## Setup

- **Answers:** 96 answers from two free local chatbots (`qwen3:8b`, `deepseek-r1:8b`), split into 280 claims.
- **Split by question group:** practice half for choosing settings, test half for the score. One fact never appears in both.
- **Test labels:** made by one person, who did not see the checker's verdicts. 77 of 107 test claims are labelled; the main score uses 70, after leaving out 4 that are not claims and 3 whose verdict the annotator did not pick alone.
- **Practice labels:** 130 machine-made labels. They are never used for the score.

## Result

| Test half, 70 claims from 12 question groups | Value |
|---|---|
| Accuracy | 56% (95% interval 44-68%) |
| Macro F1 | 0.49 (0.35-0.62) |
| "Supported" verdicts that were right | 26 of 27 (96%) |
| False claims called supported | 1 of 18 (6%) |
| True claims recognised | 26 of 48 (54%) |
| False claims caught | 9 of 18 (50%) |
| "Contradicted" verdicts that were right | 9 of 16 (56%) |
| Average gap between confidence and accuracy | 5 points |

By language (accuracy): English 61% (n=31), Hindi 54% (n=24), Hinglish 47% (n=15). The groups are too small to say the languages really differ.

**For comparison:** always answering "supported" would score 69% accuracy here, because most claims are true, but its macro F1 is 0.27 and it would approve every false claim.

## What this means

- **When it says "supported", it is usually right.** That is what the settings were chosen for.
- **It is too cautious and misses a lot.** It answers "not enough evidence" for 23 claims that could be judged.
- **"Contradicted" is not reliable yet.** 7 of 16 were true claims.
- **Finding evidence is the main problem.** 20 of the 31 mistakes had no relevant passage at all (reranker score below 0.2). With a relevant passage, the verdict was right 76% of the time (34 of 45).

## Typical mistakes

| Cause | Example |
|---|---|
| The claim leans on earlier sentences ("this amendment", "this card") and the search loses the topic | A claim about India's voting age got Hungary's constitution |
| Similar name, wrong country | India's UGC (1956) mixed with Pakistan's (1974) |
| Old or different wording not recognised | Orissa / Odisha, Narasimhadeva / Narasingha Deva |
| Garbled Hinglish | "donkey fever" for dengue |
| Wikipedia itself is out of date | Gujarat's coastline: 1,600 km on one page, 2,340 km after the revision. This is the one false claim called supported |

## Limits

- 70 claims from 12 question groups is small, so the intervals are wide.
- One annotator, so there is no agreement score yet.
- Only 4 claims are truly "not enough evidence", so that verdict's score, and with it macro F1, is unstable.
- **Some labels are disputed.** A second read questioned two labels in the main score; the annotator chose to keep them. If both were changed to Contradicted, accuracy would be 53% and false claims called supported 2 of 20 (10%). Also adding the three revised labels gives 53% and 3 of 22 (14%).
- The two chatbots are small. Results on larger ones may differ.

## Without Hinglish handling

The same frozen checker, with Hinglish left in Roman script instead of being turned into Devanagari:

| | With | Without |
|---|---|---|
| Hinglish claims right (n=15) | 7 | 6 |
| All claims right (n=70) | 39 | 38 |
| False claims called supported | 1 of 18 | 1 of 18 |

Only 4 of all 107 test verdicts changed. **A difference of one claim proves nothing:** this test is too small to show whether the Hinglish step helps. Finding the right page matters more at this stage.

## Attempts to improve it (none shipped)

After the test, the old labelled claims (130 practice and 70 test) became development data, and five ideas were measured on them. The frozen checker gets 60% there. None beat it, so the checker is unchanged and the test score above still stands.

| Idea | Right verdicts compared with the frozen checker |
|---|---|
| Search: prefer pages about India, pick topic pages by similarity to the question, use the question for vague claims | 3 fewer of 200 (7 better, 10 worse) |
| The same, plus Hindi and Hinglish questions translated to English (`m2m100_418M`) | 3 fewer of 200 |
| The same, plus claims translated to English for English passages | 4 fewer of 200 |
| Larger or extra verdict models (`xlm-roberta-large-xnli`, `bge-m3-zeroshot-v2.0`), settings chosen with question groups held out | 1 to 3 fewer of 161 |
| Dropping passages much less relevant than the best one | 6 to 8 fewer of 200 |
| A local chat model (`qwen3:8b`) that reads the passages and must quote its proof | 3 fewer of 60, at about 30 seconds a claim |

Most of these gaps are small enough to be chance, so the honest reading is "no gain shown", not "proven worse".

What was learned:

- **The verdict step is a bottleneck too.** In many mistakes the right passage had been found and was misread. "Mid Day Meal scheme ka naya naam PM POSHAN" was called contradicted by a page saying exactly that.
- **Some correct "contradicted" verdicts are lucky.** With the new search, requiring an on-topic passage before contradicting cut the false claims caught from 46% to 32%.
- **The reranker score is not proof of good evidence.** A passage can be on topic without containing the answer.

## Next

A new version of the checker needs a **new** set of test claims, because this half has now been studied. The most promising step not tried is a stronger chat model as the verdict step, which needs a GPU or a paid API.
