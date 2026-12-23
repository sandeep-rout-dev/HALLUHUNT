# Learning notes

## Phase 0: Research

### What we did and why
Before building, we checked what already exists so our claims are honest. Example: we planned to headline "models hallucinate more in Hinglish". A September 2026 paper had already shown that for small open models using machine-made Hinglish. So our claim became sharper: *real* Hinglish, Indian facts, and the chatbots people actually use.

### Key concepts
- **Hallucination:** a fluent statement that is false or not supported by any evidence.
- **Atomic claim:** the smallest checkable fact. "Delhi, India's capital since 1911, has 3 crore people" holds two claims.
- **Decompose → retrieve → verify:** split the answer into claims, find evidence for each, then judge each claim (FActScore, SAFE, VeriScore).
- **NLI (natural language inference):** given evidence and a claim, predict *entails / contradicts / neutral*. These map to Supported / Contradicted / Not enough evidence.
- **Self-consistency:** ask the same question several times; facts the model doesn't really know tend to change between answers.
- **Calibration:** a "90% confident" label should be right about 90% of the time. Measured with ECE and reliability diagrams.
- **Code-mixing / transliteration:** Hinglish mixes Hindi and English, usually in Roman script ("PM Kisan mein kitne paise milte hain?"). Transliteration turns Roman Hindi into Devanagari so it can match Hindi sources.
- **Parallel benchmark:** the same question in several languages, so any accuracy difference comes from the language, not the question.

### Five interview questions

**1. Why split answers into claims instead of scoring the whole answer?** One answer can mix true and false facts. Claim-level verdicts show exactly what is wrong and let us cite evidence for each part.

**2. Why is "Not enough evidence" a separate verdict?** Missing evidence is not the same as a false claim. Forcing a true/false choice would label true but obscure facts as hallucinations and make the tool overconfident.

**3. Why not just use an existing detector like HHEM?** Its open version was tested in English only, and it checks a claim against a given document, not against world knowledge. We still use it as a baseline to show what our Indic handling adds.

**4. How do you make sure a language gap isn't caused by harder questions?** Use parallel groups: the same fact asked in English, Hindi and Hinglish, written and checked by humans. Report the gap with confidence intervals (bootstrap over groups).

**5. Why can't you use hidden-state probes on GPT or Gemini?** Probes read a model's internal activations. Closed APIs only return text, so we use evidence-based and sampling-based signals instead.

### Trade-offs rejected
- **Hidden-state probes:** strong, but need open weights.
- **Browser extension:** crowded market and Store review overhead; a web app shows the same skills.
- **Embedding Roman Hindi directly, with no transliteration:** no evidence it works; we keep it only as an ablation.
- **Celery/Redis job queue:** benchmark runs are offline batches, so a plain async runner is simpler.

## Phase 1: The dataset (gold standard)

### What we built and why
A benchmark is only as good as its answer key, so we built the **answer key first**. Each *group* is one fact asked three ways (English, Hindi, Hinglish), with one gold answer and its sources. Example: "Which is the largest state by area?" / "क्षेत्रफल के हिसाब से…" / "Area ke hisaab se…" → **Rajasthan** (variants: राजस्थान). If a chatbot gets the English version right and the Hinglish one wrong, the difference can only come from the language.

What we made:
- **Schema** (Pydantic). It rejects bad data at the door: Hindi must be Devanagari, Hinglish must be Roman, traps must say what kind of trap, and "verified" needs a name, a date and a snippet for every source.
- **Storage:** JSONL, one file per category, written atomically (write to a temp file, then swap it in), so a crash can't corrupt the data.
- **Checks:** duplicates (exact, plus near-duplicates using character 3-gram Jaccard similarity), category balance, trap share, stale time-sensitive facts, political words, single-source sensitive facts, and broken links.
- **Agreement:** Cohen's κ on a blind, stratified 20% sample.
- **Annotation tool:** a local web page to edit, verify, review and run checks.
- **150 draft groups** (450 questions) in 7 categories, including 19 traps (13%). They are seed drafts and need human verification.

### Key concepts
- **Gold standard:** the human-checked answers that everything else is measured against. Errors here quietly corrupt every later number.
- **Parallel data:** the same item in several languages. It controls for question difficulty.
- **Cohen's κ:** agreement corrected for chance. κ = (p_o − p_e) / (1 − p_e). Example: two annotators agree on 80% of items. If chance agreement is 50%, κ = 0.6 ("moderate").
- **Stratified sampling:** take the same share from each category, so the sample looks like the whole dataset.
- **Jaccard similarity:** |A ∩ B| / |A ∪ B| over sets of character 3-grams. Robust to small wording changes and works in any script.
- **Atomic write:** write to a temporary file, then `os.replace` it. Readers always see either the old file or the new one, never half of each.

### Five interview questions

**1. Why parallel questions instead of separate datasets for each language?** With separate datasets, a gap could just mean the Hindi questions were harder. Parallel groups ask the same fact, so the only thing that changes is the language.

**2. Why Cohen's κ and not percent agreement?** If 95% of gold answers are correct, two annotators who always say "yes" agree 95% of the time while checking nothing. κ subtracts the agreement you'd expect by chance.

**3. How do you stop the benchmark from going stale?** Every time-sensitive fact has a `verified_on` date. A check warns after 180 days, and we re-verify all of them before each audit run. Outdated answers (Port Blair, IPC 302) are scored as their own error type.

**4. Why include trap questions?** Normal questions measure what a model knows. Traps measure whether it **invents** an answer when there isn't one. That is the more dangerous failure, and the one users can't easily spot.

**5. The seed questions were written quickly as drafts. Doesn't that risk errors or bias?** It could, in two ways: the wording might be unnatural, and the gold answers might contain mistakes. We reduce both: every group needs a human to check it against a real source and paste a snippet, a second annotator reviews a blind sample, and we report agreement. Only verified groups are exported for the audit.

### Trade-offs rejected
- **SQLite for the dataset:** good for queries, but binary diffs make it hard to review changes in git. JSONL wins at this size; SQLite comes later for audit runs.
- **Separate gold answers per language:** adds work and invites inconsistencies; one gold plus variants is enough.
- **Fetching every Wikipedia page directly:** blocked by Wikimedia's robot policy and wasteful; one API call checks 50 titles.
- **A React app for the internal tool:** a build step for a localhost-only page wasn't worth it.

## Phase 2: The checker

### What we built and why
The checker reads a chatbot's answer and gives a verdict for every claim, with the evidence. It uses no paid API, so it is free to run and every step can be explained:

1. **Language:** decide English, Hindi or Hinglish from the script and a list of Roman Hindi words.
2. **Claims:** split the answer into sentences that can be checked, and replace "it" or "yeh" when the subject is clear.
3. **Transliteration:** "kis saal bana" -> "किस साल बना", so Hinglish can match Hindi pages. Names stay as they are.
4. **Evidence:** search English and Hindi Wikipedia by keywords and by meaning, then let a reranker pick the best 3 passages.
5. **Verdict:** an NLI model compares each passage with the claim, and a number check catches "1953" vs "1631".
6. **Explanation:** a template around an exact quote, the type of mistake, a check of any cited links or law sections, and a confidence score.

**The result:** on 70 labelled claims from real chatbots, "supported" was right 26 of 27 times, but overall accuracy was only 56%. The checker is careful, and it misses a lot. Full numbers and limits: `docs/EVALUATION.md`.

### Key concepts
- **BM25 and dense retrieval:** BM25 matches words; dense retrieval matches meaning using vectors. Names need the first, paraphrases the second.
- **Reciprocal rank fusion (RRF):** merges two ranked lists using positions only, score = Σ 1/(k + rank), so their different scales don't matter.
- **Reranker:** reads the claim and passage together. More accurate than comparing vectors but slower, so it only sees the top candidates.
- **Precision and recall:** of the claims we called supported, how many were (precision)? Of all the true claims, how many did we find (recall)? Ours: 96% and 54%.
- **Macro F1:** the average F1 over the verdicts, so a rare verdict counts as much as a common one.
- **Practice and test halves:** settings are chosen on one half and scored on the other. The split is by question group, because the same fact in two languages would leak.
- **Leave-one-group-out:** choose settings with one group hidden, test on it, repeat for every group. It shows whether a "best" setting was luck.
- **Calibration error (ECE):** the average gap between stated confidence and real accuracy. Ours is about 5 points.
- **Bootstrap interval:** resample the question groups many times and see how much the score moves.

### Five interview questions

**1. Your accuracy is 56%. Always saying "supported" gets 69%. Is the checker useless?** No, but the comparison is fair and I report it. Most claims are true, so that baseline looks good while approving every false claim; its macro F1 is 0.27 against our 0.49. Ours let through 1 of 18 false claims. The weakness is real, though: it misses about half the true claims.

**2. What is the biggest source of mistakes?** Finding evidence. 20 of 31 mistakes had no relevant passage. When there was one, the verdict was right 76% of the time. So I would fix search before trying a bigger verdict model.

**3. How did you avoid fooling yourself when tuning?** On the first 84 practice claims, one setting cut the worst error from 21% to 7%. On all 130, with question groups held out, most of that gain vanished. I chose a simpler setting whose key rule helped every model I tried, then froze the checker before the test run.

**4. Why treat "false claim called supported" as the worst mistake?** The user trusts the tool and repeats something false. "Not enough evidence" only costs them a search. So supporting needs a score of 0.8, contradicting 0.5.

**5. How trustworthy are your labels?** One person labelled the test claims without seeing the checker's verdicts. A second read questioned a few labels, and I publish how the score changes if they are wrong. The next step is a second annotator and Cohen's κ.

**Bonus: did your Hinglish step help?** I can't show that it did. With it, 7 of 15 Hinglish claims were right; without it, 6. One claim is noise, so I don't claim a benefit.

**Bonus: tell me about something that didn't work.** I expected better search to fix most mistakes, because 20 of 31 had no relevant passage. I tried five ideas, including two larger models and a local chat model as the judge, and measured each on 200 labelled claims. None beat the original, so I shipped none of them. Reading the mistakes one by one taught me more than the scores: often the right passage was there and the small verdict model misread it. I should have read them before building anything.

### Trade-offs rejected
- **A large model as the judge:** probably more accurate, but it costs money, is hard to explain, and can hallucinate too.
- **The setting with the best practice score:** it didn't hold up on held-out groups and needed two models.
- **Fixing the checker after seeing the test mistakes and reporting the better score:** the test would no longer be fair.
- **A single sentence as evidence:** "It was built in..." loses its subject.
