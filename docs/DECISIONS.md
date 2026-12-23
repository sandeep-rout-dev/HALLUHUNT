# Decision log

| # | Decision | Why | Status |
|---|---|---|---|
| 1 | Project lives in `HALLUHUNT/` inside this repository, on branch `feat/hallucination-auditor` | Matches the one-folder-per-project layout | Done |
| 2 | Never claim "first" to measure the Hindi/Hinglish gap; claim "natural Hinglish, India-specific, commercial chatbots" | arXiv 2609.22138 already measured the gap with synthetic Hinglish on open models | Approved |
| 3 | Backbone is decompose → retrieve → verify; self-consistency is a stretch signal | Claim-level evidence is the product; probes need open weights | Approved |
| 4 | Transliterate Roman Hindi to Devanagari before retrieval, and measure it as an ablation | No evidence that embedders handle Roman Hindi well | Approved |
| 5 | Two verifiers (multilingual NLI and LLM judge), compared in Phase 5 | Cost vs accuracy trade-off we can measure | Approved |
| 6 | Async Python runner + SQLite instead of a job queue and Postgres | Batch runs are offline; fewer moving parts | Approved |
| 7 | ML API on Hugging Face Spaces (or precomputed embeddings) | Free Render-type tiers lack RAM for BGE-M3 + reranker + NLI | Approved |
| 8 | $50 hard cap for the build, $5/day on the public checker, all responses cached | Rule 8 (control costs) | Approved |
| 9 | Drop hidden-state probing and a browser extension | Needs open weights / crowded market | Approved |
| 10 | Product name **HalluHunt**, written as one word; Python package `halluhunt` | User wanted an English name that clearly means "hallucination detector"; HalluCheck and HalluScope were taken | Approved |
| 11 | Dataset stored as JSONL, one file per category, one group per line, sorted by id | Diff-friendly in git; easy to review a single change | Done |
| 12 | One gold answer per group, shared by all three languages, plus accepted variants in any script | The questions are parallel; variants let the scorer accept राजस्थान and Rajasthan | Done |
| 13 | "Verified" requires a date, an annotator name and a copied snippet (≤ 300 chars) for every source; enforced by the schema | Rule 5 (human-verified) and Rule 7 (short snippets only) | Done |
| 14 | Traps are a flag (`is_trap` + `trap_type`) across all categories, not a separate category | Lets us report the invention rate for each topic | Done |
| 15 | The 150 seed groups stay `draft` until a human verifies them; the seeding script is kept in the repo | Only human-verified groups count as gold data | Done |
| 16 | Agreement measured with Cohen's κ on a fixed, stratified 20% sample (30 groups), with reviewers blind to each other | Standard, explainable; stratified so one topic can't dominate | Done |
| 17 | Wikipedia links are checked through the MediaWiki API, using a contact the user provides (`HALLUHUNT_CONTACT`); `.gov.in` timeouts are warnings, not errors | Wikimedia robot policy; we never send personal details without consent; gov sites block foreign or script traffic | Done |
| 18 | Annotation tool is FastAPI + one static HTML page, bound to localhost | Internal tool; no build step, no login needed | Done |
| 19 | The checker pipeline uses **no paid LLM API**: rule-based claim extraction, local NLI verification, template explanations grounded in evidence | User asked to avoid APIs; it also keeps the checker free to run | Approved |
| 20 | Language ID is script + romanised-Hindi lexicon, not an off-the-shelf detector | Off-the-shelf detectors call Hinglish "English"; this is explainable. 450/450 on our questions, which is optimistic (same author as the lexicon); re-measure on real answers in 2f | Done |
| 21 | Skip AI4Bharat IndicXlit; test Hugging Face-native transliteration models instead | IndicXlit needs fairseq, which won't build on Python 3.14 / Windows | Done |
| 22 | Models live in the user's Hugging Face cache, not the project folder | Project is inside OneDrive; 5 GB of weights must not sync | Done |
| 23 | Wikipedia contact = the project's GitHub URL, stored in an uncommitted `.env` | User approved; Wikimedia robot policy | Done |
| 24 | Transliteration = hybrid (keep names/English, dictionary for common Hindi, marianMT only for rare-in-English words, Devanagari-only outputs) | Whole-sentence models destroyed 99-100% of names and invented words; hybrid keeps 100% of names and scores best among name-safe options | Done |
| 25 | BM25+ instead of classic BM25 | Classic BM25's idf collapses to ≤ 0 on short pages | Done |
| 26 | Accept ~15 s/claim on CPU for now; revisit hosting (GPU or smaller models) in Phase 6 | int8 quantization broke on this stack; speed matters for the public site, not for evaluation | Done |
| 27 | Verify whole passages with `mDeBERTa-v3-base-mnli-xnli` | 11/13 vs 9/13 for sentence windows with the 2mil7 model, on identical evidence; single sentences lose their subject | Done |
| 28 | Evidence must name the claim's subject, and the subject's own article is always read | Passing mentions produced a false "supported", the worst kind of error | Done |
| 29 | Strong but conflicting evidence means Not enough evidence, unless the subject's article settles it | Rule 4 (honest verdicts) | Done |
| 30 | Law sections come only from the police academy's correspondence table and cross-checked CrPC tables; unmapped sections are called outdated without guessing the new number | A wrong section number from a hallucination checker would be inexcusable | Done |
| 31 | Explanations are templates around a word-for-word quote | They cannot invent facts | Done |
| 32 | "Possibly invented" is a warning on Not enough evidence, never "false" | A gap in Wikipedia looks the same as a made-up name | Done |
| 33 | Test answers come from local open models (Ollama) | Real, free chatbot answers; no API needed | Done |
| 34 | Calibration and test halves are split by question group; confidence stays empty until calibrated | The same fact in two languages must not leak across halves; no invented confidence | Done |
| 35 | Machine-made labels may only be used for calibration, never for the test half; enforced in code | An accuracy number checked by an AI is not evidence | Done |
| 36 | Six of the first 54 test labels were corrected after a second read, before any test score was seen. Three kept their verdict and got better evidence; three verdicts changed (two to Contradicted, one to Not a claim). The annotator asked for the fixes but did not pick those three verdicts, so they are marked `revised`: the main score leaves them out, and a second score includes them | Wrong labels distort the score, but so do silent edits; showing both scores hides nothing | Done |
| 37 | Verifier settings chosen on the 130 labelled practice claims: NLI model `mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (replaces #27), entailment ≥ 0.8 to support, contradiction ≥ 0.5 to contradict, and the supporting passage needs a reranker score ≥ 0.2 | Calling a false claim true is the worst mistake. The relevance rule lowered it for every model and threshold tried. Averaging two models with more passages looked best on the first 84 claims, but the gain mostly vanished on all 130 with question groups held out, so the simpler, equally fast option won. Cost: somewhat more "Not enough evidence" | Done |
| 38 | Confidence is fitted on the 130 practice claims and shown for the verdict the rules gave; it never changes the verdict. With question groups held out it is off by 5-6 points on average. The checker is frozen here, before the first test run | A test half is only fair if nothing changes after seeing it | Done |
| 39 | The first test score is published as it is (56% accuracy, 1 of 18 false claims approved), with the always-supported baseline and the effect of disputed labels. Later fixes will be scored on new test claims | Rule 2 (evidence over claims); the old test half is no longer unseen | Done |
| 40 | Keep the Hinglish step, but claim no benefit from it: 7 vs 6 of 15 Hinglish claims right | It did no visible harm, and the sample is too small to decide; test again on more Hinglish claims | Done |
| 41 | Keep the frozen checker. Search changes, question translation, larger verdict models, relevance rules and a local chat model as reader were all measured on 200 old labelled claims, and none was better | A change ships only if it is measurably better; extra models would add cost and complexity for nothing | Done |
| 42 | The audit uses 50 question groups chosen in advance from the 118 that never shaped or tested the checker | Otherwise the checker would be judging facts it was tuned on, or questions could be picked to suit a result | Done |
| 43 | Audit local models through Ollama, plus any chatbot whose answers a person pastes into a sheet | Keeps to #19 (no paid API) without limiting the audit to small local models | Done |
| 44 | A chatbot is called better only if an interval covering both question luck and checker error excludes zero, with at least 20 question groups in common | The checker catches only half of the false claims, so a raw gap can come from the checker itself | Done |
