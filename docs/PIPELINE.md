# Phase 2 plan: the checker pipeline (no paid API)

You decided on 9 Dec 2026 that the pipeline runs **without any paid LLM API**. Everything runs locally on CPU (no GPU on the dev machine; 28 GB RAM).

```
answer text
  └─ 1. language ID (per token: en / hi / Hinglish)            lang.py
  └─ 2. claim extraction (sentences → atomic, checkable claims) claims.py
        + pronoun resolution, character spans for highlighting
  └─ 3. normalisation: Hinglish → Devanagari (transliteration)  translit.py
  └─ 4. evidence retrieval                                      retrieve.py
        Wikipedia search API (en + hi) → passages
        → BM25 + BGE-M3 dense (hybrid, reciprocal rank fusion)
        → bge-reranker-v2-m3 → top-k evidence sentences
  └─ 5. verification: multilingual NLI (mDeBERTa-xnli)           verify.py
        → Supported / Contradicted / Not enough evidence + raw score
  └─ 6. hallucination type (rules over claim + evidence)         taxonomy.py
  └─ 7. citation / link / legal-section checks                   citations.py
  └─ 8. calibration (isotonic / temperature) → confidence       calibrate.py
  └─ 9. explanation built from the evidence sentence             explain.py
```

## Build steps (each ends with tests + a commit)

| Step | What | Status |
|---|---|---|
| 2a | Language ID, Hinglish normalisation, rule-based claim extraction | done |
| 2b | Transliteration: compare 2 candidate models on our parallel questions | done: hybrid chosen |
| 2c | Retrieval: Wikipedia search + hybrid BM25/BGE-M3 + reranker, with caching | done |
| 2d | Verification with NLI, plus the label mapping | done: 24/28 on the live smoke test |
| 2e | Taxonomy, citation and legal-section checks, explanations | done: 13/14 verdicts and 13/14 mistake types on held-out claims |
| 2f | Claim-level gold set (hand-labelled) + calibration + evaluation | code done; needs human labels |

## Why no LLM, and what it costs us

| Step | Without LLM | Weakness we accept | Mitigation |
|---|---|---|---|
| Claim extraction | Sentence + clause rules | Misses implicit claims; coarse on long sentences | Evaluate on a hand-split sample; local LLM (Ollama) as an optional ablation later |
| Verification | NLI model | Weaker reasoning over numbers and dates | Rule checks for numbers/dates before NLI |
| Explanation | Template + evidence sentence | Less fluent | Cannot invent facts, which matters more for trust |
| Phase 3 audit | Local open models via Ollama | Can't call GPT/Gemini/Claude automatically | Decide in Phase 3 (APIs or a small hand-collected set) |

## Step 2f: the real evaluation (in progress)

1. **Answers.** `qwen3:8b` and `deepseek-r1:8b`, running locally in Ollama, answer 32 of our questions in all three languages (96 answers). One model answers all three versions of a question, so a language difference is never a model difference.

   *Finding on the way:* left to themselves, the two models answered only 7 of 32 Hinglish questions in Hinglish (17 in Hindi script, 8 in English). Asked explicitly to reply in Hinglish, they managed 22 of 32. Results are therefore reported by the language each claim is *written* in.
2. **Claims.** The answers are split into 280 claims automatically (98 English, 105 Hindi, 77 Hinglish). Each question group goes entirely into the calibration half or the test half, so no fact appears in both.
3. **Labels.** People label the test half in the annotation tool without seeing the checker's verdict or the chatbot's name ([guide](CLAIM_LABELLING.md)). A second person labels about 40 for Cohen's kappa. The calibration half may use machine labels, kept in separate files.

   *Change on 17 Dec 2026, before any accuracy was computed:* the first 49 labels were a mix: most were made by a person and some were chosen by ChatGPT, without a record of which. To be safe, every question they touched was moved to the calibration half (67 claims), leaving 107 test claims from 13 questions that no AI has labelled. The report refuses machine labels for the test half.
4. **Calibration.** Logistic regression on four scores turns them into a confidence, fitted on the calibration half only. Until then `confidence` is empty: the checker never shows a made-up number.
5. **Report.** Precision, recall and F1 per verdict and language with 95% intervals, calibration error, how often a false claim is called supported, and an ablation without Hinglish handling.

## Known limitations so far

- **Language ID** scored 450/450 on our questions, but the lexicon and the Hinglish questions share an author, so expect lower accuracy on real answers.
- **What "it" refers to.** "It", "यह" and "yeh" are replaced by the topic only when the topic is a Wikipedia title that opens the first sentence and the swap is safe. "He", "they" and "this event" are left as they are: a wrong name would turn a true sentence into a false claim.
- **Clause splitting** is conservative: it only splits when both halves contain a verb. Long sentences with many facts may stay as one claim.

## Step 2b result: transliteration (150 Hinglish questions, CPU)

| Strategy | chrF vs Hindi question | Names kept | Sec / sentence |
|---|---|---|---|
| No change | 0.9 | 100% | 0 |
| marianMT, whole sentence | 34.4 | 1% | 3.26 |
| BART, whole sentence | 34.0 | 0% | 2.08 |
| Hybrid (dictionary only) | 22.1 | 100% | 0.00 |
| **Hybrid + marianMT for rare-in-English words (chosen)** | **24.0** | **100%** | **0.17** |

chrF is only a proxy. The Hindi questions are free translations that spell names in Devanagari, which rewards the whole-sentence models. Those models drop and invent words, though ("2023 ka G20 summit" → "का गी20 सुमित"), and destroy the names retrieval needs. The hybrid keeps names, numbers and English words; converts ~300 common Hindi words from a dictionary; treats a lower-case word as Hindi when it is rare in English (wordfreq Zipf < 3); and accepts a model output only if it is fully Devanagari. The final judge is downstream accuracy, measured in the 2f ablation (with vs without transliteration).

## Step 2c result: retrieval

Wikipedia search (en + hi, with relaxed fallback queries) → ~3-sentence passages → BM25+ top 24 → BGE-M3 dense → reciprocal rank fusion → bge-reranker-v2-m3 → top 3. Spot checks find the right page and passage in English, Hindi and Hinglish (PM-KISAN, Taj Mahal, Chilika Lake).

**Speed on the dev laptop (CPU only):** ~13-17 s per claim after cutting sequence lengths and candidate counts (was ~25 s). int8 quantization failed on this PyTorch/transformers version. That's fine for development and offline evaluation; a fast public checker needs a GPU host or smaller models (decide in Phase 6).

## Step 2d result: verification and the first full live run

`python scripts/live_test.py` runs 28 hand-picked claims through live Wikipedia and the real models (about 15 s per claim on CPU). Fixes were tuned on the first 13 claims; the other 15 were written before the checker was ever run on them.

| | English | Hindi | Hinglish | Total |
|---|---|---|---|---|
| First run (13 development claims) | 5/5 | 2/4 | 3/4 | 10/13 |
| After fixes, development | 5/5 | 4/4 | 3/4 | 12/13 |
| **After fixes, held out** | **4/5** | **4/5** | **4/5** | **12/15** |

This is a smoke test, **not an evaluation**: the sample is tiny and the claims are short and simple. Real numbers come from step 2f. No false claim was marked supported in the final run.

What changed, and why:
- **Subject article.** The longest opening of the claim that is a real Wikipedia title ("Taj Mahal Akbar ne..." -> "Taj Mahal") is always read. It needs no capital letters, so it works in Devanagari.
- **Evidence must name the subject.** A page about Akbar's own tomb had "supported" the claim that Akbar built the Taj Mahal.
- **Whole passages, not sentences:** a single sentence often loses its subject ("It was built ...").
- **`mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`,** chosen on 130 labelled practice claims. It replaced the `mnli-xnli` version, which had won an early test of only 13 claims.
- **Supporting needs more proof than contradicting** (0.8 vs 0.5), and the passage must be about the claim (reranker score of at least 0.2). Otherwise the answer is Not enough evidence.
- **Conflicting evidence** (support and contradiction both strong) trusts the subject's article, otherwise gives Not enough evidence.
- **Network retries.** One dropped connection used to crash the whole check.

Known misses, left for calibration in 2f: a true claim called contradicted (Goa, 1961, Hindi); a true claim called undecided because evidence disagreed (Plassey, 1757); the number rule comparing unrelated numbers (300 boats vs 250 sq km); one false claim left undecided (Chilika Lake in Bihar, Hinglish). Some correct verdicts also cite a weak passage, such as a bibliography line, so evidence choice needs work in 2e.

## Step 2e result: citations, mistake types, explanations

14 new claims were written with their expected verdict and mistake type before running them.

| | English | Hindi | Hinglish | Total | Mistake type |
|---|---|---|---|---|---|
| **Held out for 2e** | 5/6 | 4/4 | 4/4 | **13/14** | **13/14** |
| Claims from 2d (already seen) | 8/10 | 8/9 | 8/9 | 24/28 | not labelled |

No false claim was marked supported. Same warning as in 2d: a smoke test on short claims, not an evaluation. The one held-out miss (a made-up laptop scheme judged with an unrelated page) was fixed afterwards and re-checked by hand, so it no longer counts as held out.

- **Citations** (`citations.py`): links (HTTP), DOIs (doi.org + Crossref title), arXiv ids, and section numbers of the IPC, CrPC, Evidence Act, BNS, BNSS, BSA and Constitution. "Could not check" is never reported as fake. Pasted links are never allowed to reach private or local addresses. Paper *titles* without an id are not checked yet.
- **Old law, new law** (`laws.py`): 26 IPC and 6 CrPC sections mapped to their BNS / BNSS numbers from the police training academy's correspondence table, plus the common half-update "BNS 302 = murder" (BNS 302 is about hurting religious feelings). An old section is flagged as outdated but the verdict is left alone, because the old code still applies to older offences.
- **Mistake types** (`taxonomy.py`): wrong date, wrong number, wrong attribution, outdated fact, fake citation, possibly invented entity. Rules, not a model, so each label can be explained.
- **Explanations** (`explain.py`): templates in the claim's language around a word-for-word quote, plus an expert note for health, legal and money claims. Law details are in English only for now.
- **Evidence**: reference lists are skipped, the most relevant of several equally strong passages is quoted, and numbers are compared only when they count the same thing.

Known misses: evidence that "disagrees" with a true claim (Konark in Odisha, Plassey in 1757), Goa 1961 in Hindi, Chilika Lake in Bihar in Hinglish. The contradiction score fires too easily; step 2f calibrates it on labelled data instead of hand-tuning it here.

## Step 2f result: evaluation

Settings and confidence were fitted on 130 practice claims, then the frozen checker was scored once on 70 hand-labelled test claims: 56% accuracy, "supported" right 26 of 27 times. Most mistakes come from not finding the right passage. See `docs/EVALUATION.md`.
