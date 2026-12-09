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
| 2d | Verification with NLI, plus the label mapping | |
| 2e | Taxonomy, citation and legal-section checks, explanations | |
| 2f | Claim-level gold set (hand-labelled) + calibration + evaluation | |

## Why no LLM, and what it costs us

| Step | Without LLM | Weakness we accept | Mitigation |
|---|---|---|---|
| Claim extraction | Sentence + clause rules | Misses implicit claims; coarse on long sentences | Evaluate on a hand-split sample; local LLM (Ollama) as an optional ablation later |
| Verification | NLI model | Weaker reasoning over numbers and dates | Rule checks for numbers/dates before NLI |
| Explanation | Template + evidence sentence | Less fluent | Cannot invent facts, which matters more for trust |
| Phase 3 audit | Local open models via Ollama | Can't call GPT/Gemini/Claude automatically | Decide in Phase 3 (APIs or a small hand-collected set) |

## Evaluation data we still need (step 2f)

The Phase 1 dataset holds *questions*. The checker needs *claims with labels*. Plan: collect ~100 chatbot answers to our questions, split them into claims by hand, and label each claim Supported / Contradicted / Not enough evidence, with the evidence sentence. A second annotator labels 20% for κ.

## Known limitations so far

- **Language ID** scored 450/450 on our questions, but the lexicon and the Hinglish questions share an author, so expect lower accuracy on real answers.
- **Topic detection in Hindi and Hinglish.** Subject-object-verb order puts names side by side ("Taj Mahal Shah Jahan ne banwaya"), so pronoun resolution can pick a merged name. Devanagari has no capital letters, so Hindi pronouns are not resolved at all. The verifier will get the previous sentence as context to soften this.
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
