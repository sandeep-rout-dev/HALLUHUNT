# HalluHunt: Phase 0 research and gap analysis

*Researched: 9 December 2026. Written under the working title "Hallucination Auditor"; renamed HalluHunt (see §8).*

Every claim below has a source in the [Sources](#sources) list. Where I could not confirm something, the text says so. Sources marked † were cited from prior knowledge and not re-opened this session; re-check them before quoting them anywhere public.

---

## 1. Main findings

1. **The "language gap" headline is not new on its own.** A September 2026 preprint ([S1]) built a matched Hindi / English / Hinglish QA set (5,674 items), labelled 17,022 answers from three 7–8B open models, and found all three hallucinate much more in Hindi and Hinglish than in English (Llama-3.1 faithfulness drops from 86.4% in English to about 24%). So we **cannot** claim "first to measure the Hinglish gap".
2. **But that work leaves clear room.** Its Hinglish is **synthetic** (built from XQuAD, IndicQA and a dictionary), its questions are general reading-comprehension QA rather than India-specific facts, it tests only small open models, and the authors themselves ask for validation on natural code-mixed data ([S1]). Nobody I found has run **commercial chatbots** (GPT, Gemini, Claude) and Indian models (Sarvam) on **human-written, India-specific, parallel** questions in all three forms.
3. **Indic factuality benchmarks exist, but none include Roman-script Hinglish.** BHRAM-IL ([S2]) covers Hindi, Gujarati, Marathi and Odia; IndicQuest v2 ([S3]) covers 20 languages; Mu-SHROOM ([S4]) has 150 Hindi test items. None of them has a Hinglish track.
4. **No checker tool I found handles Roman Hindi.** Detectors (HHEM, MiniCheck, RAGAS, RefChecker, Lynx) are English-first. Vectara's open HHEM-2.1 was benchmarked in English only; Hindi appears only in their paid HHEM-2.3 ([S5], [S6]). Browser fact-checkers (VerifyAI, Pinock, FACTAA, HalluCheck) list no Hindi or Hinglish support ([S7]).
5. **Indian legal citations are a strong, specific hook.** On 1 July 2024 the Bharatiya Nyaya Sanhita replaced the Indian Penal Code†. Chatbots quoting old IPC section numbers as current law is a concrete, checkable "outdated fact / wrong citation" error. Existing citation checkers (e.g. FACTAA) focus on DOI, arXiv and PubMed ([S7]).
6. **Free hosting is the main engineering risk.** BGE-M3 plus a reranker plus an NLI model need a few GB of RAM. That does not fit the free tiers of Render or Railway. See §7.

**Positioning in one line:** *we measure and explain how chatbots hallucinate on Indian facts when people ask the way Indians actually type: English, Hindi, and Roman Hinglish.*

---

## 2. Landscape teardown

### 2.1 Detection methods

| Method | Idea | Strength | Weakness for us |
|---|---|---|---|
| **Self-consistency** (SelfCheckGPT†) | Sample the same question several times; facts the model is unsure of vary between samples | Needs no evidence; works on any black-box API | Costs N× calls; a model can be consistently wrong |
| **Semantic entropy†** (Farquhar et al., Nature 2024) | Cluster samples by meaning and measure entropy over clusters | Better uncertainty signal than raw token entropy | Needs an NLI model for clustering, which is weaker in Hindi |
| **Decompose then verify** (FActScore†, SAFE†, VeriScore [S8]) | Split the answer into atomic claims, retrieve evidence, verify each | Claim-level, explainable, gives a precise score | Built and tested in English only; I found no multilingual version ([S8]) |
| **Triplet checking** (RefChecker [S9]) | Claims as (subject, relation, object) triplets | Fine-grained; open-model support | English benchmark |
| **NLI checking** (HHEM [S5], MiniCheck†) | Small classifier: does the evidence entail the claim? | Fast, cheap, runs on CPU | English-trained; Hindi untested in open versions |
| **LLM-as-judge** | Ask a strong LLM to grade with evidence | Handles code-mixing and paraphrase well | Cost, bias toward its own family, needs calibration |
| **Hidden-state probes** ([S1]) | Train a classifier on model internals | Very strong (AUROC 0.88–0.99 in [S1]) | Needs open weights; impossible for GPT, Gemini or Claude |

**Takeaway:** decompose-then-verify is the right backbone, because it gives claim-level explanations, the core of our product. Self-consistency is a useful extra signal for the audit (stretch goal). Probes are out, since we audit closed models.

### 2.2 Benchmarks and leaderboards

| Benchmark | Languages | Hinglish | India-specific | Notes |
|---|---|---|---|---|
| TruthfulQA† | English | No | No | Misconceptions; 817 questions |
| HaluEval† | English | No | No | QA, dialogue, summarisation |
| HalluLens [S10] | English | No | No | Separates intrinsic and extrinsic errors |
| Vectara leaderboard [S6] | English summaries | No | No | Measures RAG faithfulness, not world knowledge; now judged by paid HHEM-2.3 |
| Poly-FEVER [S11] | 11 incl. Hindi | No | No | Translated FEVER-style claims |
| Mu-SHROOM [S4] | 14 incl. Hindi | No | No | Span-level labels; 50 val / 150 test Hindi items; high annotator disagreement |
| HalluVerse-M3 [S12] | en, ar, tr, hi | No | No | Hindi was the hardest language |
| BHRAM-IL [S2] | hi, gu, mr, or, en | No | Partly (one category) | 36k questions; even top models score 0.23 primary |
| IndicQuest v2 [S3] | 20 Indic | No | **Yes** | Agent-generated, human-judged; 6 models |
| Hinglish probing paper [S1] | en, hi, Hinglish | **Synthetic** | No | Closest prior work |
| Hinglish-LLM-Bench, HinglishEval [S13] | Hinglish | Yes | No | Reasoning and generation quality, not facts |

### 2.3 Products and tools

| Tool | Type | Open? | Notes |
|---|---|---|---|
| Vectara HHEM-2.1-Open [S5] | Detector model | Apache-2.0 | T5-base; English benchmarks only |
| MiniCheck† | Detector model | Open | 770M fact-checker; English |
| Patronus Lynx [S14] | Detector LLM | CC BY-NC (sources disagree) | 8B / 70B |
| RAGAS, DeepEval [S14] | Eval frameworks | Open | Claim-level faithfulness against *given context*, not world facts |
| NeMo Guardrails [S14] | Runtime rails | Open | Grounding rails for RAG apps |
| Galileo Luna, Arize Phoenix [S14] | Commercial / source-available | Partly | Enterprise observability |
| VerifyAI, Pinock, Verity, HalluCheck, ScrutinyAI [S7] | Browser extensions | Mostly closed | Claim highlights and scores; no stated Indic support; no independent accuracy reviews found |
| FACTAA [S7] | Extension | Closed | Checks DOI / arXiv / PMID citations |
| BOOM, Factly (Tagore AI) [S15] | Indian human fact-checkers | — | Check viral claims, not chatbot answers; Factly's AI chatbot status unclear |

---

## 3. Gap matrix

✅ = yes · ◐ = partial · ❌ = no · ? = could not confirm

| Feature | SelfCheckGPT / FActScore / SAFE | HHEM / MiniCheck | RAGAS / DeepEval | Browser extensions | BHRAM-IL / IndicQuest | Hinglish probe paper [S1] | **Us (planned)** |
|---|---|---|---|---|---|---|---|
| Devanagari Hindi | ❌ | ◐ (paid HHEM only) | ? | ? | ✅ | ✅ | ✅ |
| Roman-script Hinglish | ❌ | ❌ | ❌ | ❌ | ❌ | ◐ synthetic | ✅ natural, human-written |
| India-specific facts | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ |
| Parallel en/hi/Hinglish questions | ❌ | ❌ | ❌ | ❌ | ◐ (no Hinglish) | ✅ | ✅ |
| Audits commercial chatbots | ◐ | ◐ (leaderboard) | ❌ | — | ✅ | ❌ | ✅ |
| Claim-level verdicts | ✅ | ◐ | ✅ | ✅ | ❌ | ❌ | ✅ |
| Evidence + "why" explanation | ◐ | ❌ | ◐ | ◐ | ❌ | ❌ | ✅ |
| Calibrated confidence + abstain | ❌ | ◐ score only | ❌ | ? | ❌ | ❌ | ✅ (per language) |
| Hallucination type labels | ❌ | ❌ | ❌ | ❌ | ◐ | ❌ | ✅ |
| Fake citation / legal section check | ❌ | ❌ | ❌ | ◐ (papers only) | ❌ | ❌ | ✅ (incl. IPC → BNS) |
| Trap / false-premise questions | ❌ | ❌ | ❌ | — | ◐ | ❌ | ✅ |
| Consumer-grade UI | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ |
| Open data + method | ✅ | ✅ | ✅ | ❌ | ✅ | ? | ✅ |

**Where everyone is weak:** natural Hinglish, India-specific facts *inside a checker tool*, calibrated per-language confidence, and explanations a non-expert can read.

---

## 4. Differentiator shortlist

Each candidate from the brief was checked against §2–3. Two changed wording because prior work exists.

| # | Differentiator | Already exists? | Our honest claim |
|---|---|---|---|
| D1 | **Natural Hinglish parallel audit** of commercial + Indian chatbots on India-specific facts | Partly: [S1] has synthetic Hinglish, open models, general QA | "Human-written Hinglish, India-specific, commercial chatbots". Never "first language-gap study" |
| D2 | **Hinglish-native checker**: claim extraction and retrieval that bridge Roman Hindi → Devanagari → English evidence | Not found in any tool | Measured by per-language F1 and an ablation with and without transliteration |
| D3 | **Claim highlights + evidence cards + grounded "why"** | Extensions do highlights; none in Hindi or Hinglish | Explanations cite only retrieved snippets |
| D4 | **Calibrated confidence per language, with abstention** | Not found | Report ECE for each language. A "calibration gap" between languages is a second possible finding |
| D5 | **Trap questions** (made-up schemes, laws, people) in all three languages | Partly (BHRAM-IL, TruthfulQA-style) | "Invention rate" per model per language |
| D6 | **Indian legal and citation checker** (IPC vs BNS sections, India Code links, URLs, paper titles) | Paper-citation checkers exist; Indian law not found | Specific, demo-friendly, and easy to explain in interviews |
| D7 | **Hallucination taxonomy** (invented entity, wrong number/date, wrong attribution, outdated fact, fake citation, language drift) | Partial in BHRAM-IL (language drift) | Labelled on every contradicted claim |
| D8 | **Public, versioned, reproducible audit** | Leaderboards exist, not for this | Dataset + code + cached responses, with a version tag |
| ~~D9~~ | ~~Hidden-state probing~~ | Done well by [S1] | Dropped: needs open weights |
| ~~D10~~ | ~~Browser extension~~ | Many exist | Dropped: crowded, and Store review adds work |

---

## 5. Feasibility

| # | Difficulty | Cost | CV value | Depends on | Verdict |
|---|---|---|---|---|---|
| D1 Natural Hinglish audit | Medium (dataset is the hard part) | ~$25 | ★★★★★ headline | Phase 1 dataset | **Core** |
| D2 Hinglish-native checker | High | Low (open models) | ★★★★★ | Transliteration, LID, retrieval | **Core** |
| D3 Highlights + evidence + why | Medium | Low | ★★★★ demo | D2 | **Core** |
| D4 Calibration per language | Medium | Free | ★★★★ interview depth | Gold labels | **Core** |
| D5 Trap questions | Low | Included | ★★★★ | Phase 1 | **Core** |
| D7 Taxonomy | Low–medium | Small | ★★★ | D2 | **Core** (6 types) |
| D6 Legal / citation checker | Medium | Free | ★★★★ | India Code access | **Stretch** (IPC→BNS map first) |
| D8 Versioned public audit | Low | Free | ★★★ | Phase 3 | **Core** (light version) |
| Self-consistency signal | Low | 3–5× audit calls | ★★★ | Audit runner | **Stretch** |
| Hidden-state probes, extension | — | — | — | — | **Skip** |

**Kill criteria (stop and rethink if):**
- After 100 groups, models show **no** measurable gap between languages on our questions. The audit is then still valid, but the headline changes.
- Our checker's Hinglish F1 is not better than the "no Indic handling" ablation. That would mean D2 adds nothing.

---

## 6. Model and cost plan

### 6.1 Chatbots to audit (4 + 1 optional)

Chosen to compare global and Indian models at a budget we can afford. Final model versions are picked at run time.

| Slot | Candidate | Why |
|---|---|---|
| OpenAI | GPT-5 mini class | Most-used family |
| Google | Gemini Flash class | Strong Hindi; cheap |
| Anthropic | Claude Haiku 5.5 (`claude-haiku-5-5`) | Cheap; one current flagship-tier run optional |
| Open | Llama or GPT-OSS via Groq | Open-weight comparison |
| Indian (optional) | Sarvam-105B | Indian-built; tests the "local model knows India better" assumption |

### 6.2 Our pipeline models (all justified in §6.4)

| Step | Model | Runs on | Cost |
|---|---|---|---|
| Script + language ID | Unicode script check + AI4Bharat IndicLID† (has Roman-Indic classes) | CPU | Free |
| Transliteration | AI4Bharat IndicXlit† (Roman → Devanagari) | CPU | Free |
| Claim extraction | Small LLM with structured output (Haiku 5.5 or Gemini Flash-Lite) | API | ~$0.0005 / answer |
| Embeddings | **BGE-M3** (best or near-best on Hindi-BEIR and 8/13 Indian languages in IndicRAGSuite [S16]) | CPU / GPU | Free |
| Keyword search | BM25 over Devanagari + English + transliterated text | CPU | Free |
| Reranker | bge-reranker-v2-m3 | CPU | Free |
| Verifier A | mDeBERTa-v3-base-mnli-xnli (lists Hindi [S17]) | CPU | Free |
| Verifier B | LLM judge given the evidence | API | ~$0.0003 / claim |
| Baselines | Plain LLM judge (no retrieval); HHEM-2.1-Open; retrieval + NLI without transliteration | — | Small |

**Open risk:** I found no clean Hindi IndicXNLI score for that mDeBERTa checkpoint ([S17]). Phase 2 measures it on our own claims before we rely on it. If it is weak, Verifier B becomes the main verifier and the NLI model becomes a cheap first filter.

### 6.3 Estimated cost

Prices are per million tokens. Claude prices are from Anthropic's model table (cached 3 Nov 2026). Other prices come from aggregator sites that disagree with each other ([S18]), so I re-check them on official pages before any run.

**Benchmark (Phase 3), 500 groups × 3 languages = 1,500 questions, 1 answer each:** about 0.1M input and 0.5M output tokens per model.

| Model | ~Price in / out | Cost per model |
|---|---|---|
| Claude Haiku 5.5 | $0.10 / $0.50 | ~$0.30 |
| GPT-5 mini class | ~$0.25 / $2.00 | ~$1.00 |
| Gemini Flash class | ~$0.75 / $3.75 | ~$2.00 |
| Llama / GPT-OSS on Groq | ~$0.15 / $0.60 | ~$0.35 |
| Sarvam-105B | ₹4–29 / ₹16–73 (sources conflict [S19]) | under ₹50; ₹1,000 free credit |

| Item | Estimate |
|---|---|
| Audit, 5 models, 1 sample | **~$4** |
| Self-consistency (stretch, 5 samples) | +~$16 |
| Scoring answers with our checker (~6 claims × 7,500 answers, LLM judge on Haiku 5.5) | ~$8–12 |
| Building the dataset (draft help, translation checks) | ~$3 |
| Phase 2/5 experiments and ablations | ~$5–10 |
| **Total to build** | **~$25–45** |
| Live checker, per check | ~$0.001–0.003 (≈ 300–1,000 checks per $1) |

**Proposed guardrails:** hard cap of **$50** for the whole build, a **$5/day** cap on the public checker, every response cached by hash of (model, prompt, settings), and a cost estimate shown to you before any run over $2.

### 6.4 Why these choices (short)
- **BGE-M3** gives dense and sparse vectors from one model, and has the strongest published Hindi retrieval evidence I found ([S16]).
- **Transliterate, don't just embed.** I found no benchmark showing embedding models handle Roman Hindi well. The one romanisation-trained model I found uses synthetic data ([S16]). Transliteration is also an easy ablation to measure.
- **Two verifiers** let Phase 5 show a real comparison (cheap NLI vs LLM judge), which is a good interview story.

### 6.5 Stack changes I recommend

| Brief said | I suggest | Why |
|---|---|---|
| Background job queue | Plain async Python runner + SQLite cache to start | Benchmark runs are offline batches; Celery or Redis adds parts with no gain |
| Backend on Render / Railway / Fly | **Hugging Face Spaces** (free CPU, ~16 GB RAM†) for the ML API, or precompute embeddings and use a small API host | Free Render-type tiers are too small for BGE-M3 + reranker + NLI |
| Postgres | SQLite now, Postgres only if the public site needs it | Dataset is small; SQLite file is easy to version |
| Rest of stack | Keep it (Next.js, Tailwind, shadcn/ui, Framer Motion, Recharts, pytest, Vitest, Playwright, Vercel) | Fine as proposed |

### 6.6 Sources for retrieval
Wikipedia (Hindi + English, CC BY-SA: short snippets with attribution), Wikidata (CC0), India Code (laws), PIB, myScheme (government schemes), WHO / ICMR / MoHFW for health myths. robots.txt and terms are checked per source in Phase 2 before any crawling. There is no Hinglish Wikipedia, so Hinglish claims are always bridged through transliteration or translation.

---

## 7. Risks

| Risk | Mitigation |
|---|---|
| Labelling 1,500 questions is slow | Start with 150 groups; LLM drafts translations, a human checks every one |
| Only one annotator | Ask a classmate to label a 20% sample; report Cohen's κ |
| Facts go stale (CMs, scheme amounts) | `verified_on` date + `time_sensitive` flag; stale-fact check script |
| LLM judge favours its own family | Use a judge from a family we are *not* ranking first, and validate against a human-labelled sample |
| Political content | Benchmark excludes live controversies and elections; office-holders only as dated facts |
| Health / legal / financial claims | "Verify with an expert" note in the UI |
| Hosting memory | §6.5 |

---

## 8. Names and pitch

**Chosen name: HalluHunt** (picked 9 Dec 2026). You wanted an English name that says "hallucination detector" at a glance.

Names considered on the way:

| Name | Result |
|---|---|
| Kasauti, Parakh, Tathya, SachCheck, Pramaan | First shortlist (Hindi words). Dropped: the meaning isn't obvious to English readers |
| HalluCheck | Taken by a Firefox add-on ([S7]) |
| HalluScope | Two 2026 hallucination research projects already use it (HalluScope-8B, an LVLM benchmark) |
| MirageCheck | Free in my search; picked briefly, then replaced |
| **HalluHunt** | No exact match found. Similar names exist (ICLR 2026 paper "HallucinationHunter", a learning game "Hallucination Hunt"), so we always write it as one word: **HalluHunt** |

I have not checked trademarks or domains.

**One-line pitch:** *HalluHunt hunts down hallucinations in what AI chatbots tell you about India, claim by claim, in English, Hindi and Hinglish, and shows the evidence.*

---

## Sources

- [S1] Does the Truthfulness Signal Survive Code-Mixing? (2026) — https://arxiv.org/abs/2609.22138
- [S2] BHRAM-IL (BHASHA 2025) — https://arxiv.org/abs/2512.01852 · https://huggingface.co/datasets/sambhashana/BHRAM-IL
- [S3] L3Cube-IndicQuest v2 — https://arxiv.org/pdf/2608.15535 · v1: https://arxiv.org/abs/2409.08706
- [S4] Mu-SHROOM, SemEval-2025 Task 3 — https://arxiv.org/abs/2504.11975
- [S5] HHEM-2.1-Open — https://huggingface.co/vectara/hallucination_evaluation_model · https://www.vectara.com/blog/hhem-2-1-a-better-hallucination-detection-model
- [S6] Vectara leaderboard — https://raw.githubusercontent.com/vectara/hallucination-leaderboard/main/README.md · https://arxiv.org/abs/2505.04847v2
- [S7] Browser extensions — https://chromewebstore.google.com/detail/ddbdpkkmeaenggmcooajefhmaeobchln (VerifyAI) · https://chromewebstore.google.com/detail/fpbipgedgjohhmijmbmmnilfjplehhgh (Pinock) · https://chromewebstore.google.com/detail/factaa/hdbimkefkfbebffchgpgfkpkglmmkpab (FACTAA) · https://addons.mozilla.org/firefox/addon/hallucheck/ · https://www.producthunt.com/products/https-scrutiny-ai-com
- [S8] VeriScore — https://arxiv.org/abs/2406.19276 · VeriFastScore — https://arxiv.org/pdf/2505.16973
- [S9] RefChecker — https://arxiv.org/abs/2405.14486
- [S10] HalluLens — https://arxiv.org/abs/2504.17550
- [S11] Poly-FEVER — https://arxiv.org/abs/2503.16541
- [S12] HalluVerse-M3 — https://arxiv.org/html/2602.06920
- [S13] https://github.com/kartik-pareek-ai/Hinglish-LLM-Bench · https://github.com/kancharla-vyshnavi/HinglishEval-A-Multi-Dimensional-Benchmark-for-Hindi-English-Code-Mixed-Generation
- [S14] Tool round-ups (vendor-written, used only for tool lists) — https://www.giskard.ai/knowledge/the-best-hallucination-detection-tools-for-llms-and-ai-agent-2026 · https://www.braintrust.dev/articles/best-hallucination-detection-tools-2026 · https://futureagi.com/blog/top-5-ai-hallucination-detection-tools-2025/
- [S15] https://www.boomlive.in/methodology · https://ai.google.dev/competition/projects/factly
- [S16] Hindi-BEIR — https://arxiv.org/abs/2408.09437 · IndicRAGSuite — https://arxiv.org/pdf/2506.01615 · https://huggingface.co/cidcodes/indic-e5-small
- [S17] https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli · IndicXNLI — https://arxiv.org/abs/2204.08776
- [S18] Pricing aggregators (disagree; re-check official pages) — https://www.morphllm.com/llm-api-pricing · https://aitokencost.pages.dev/pricing/
- [S19] Sarvam pricing — https://docs.sarvam.ai/api/getting-started/pricing
- † From prior knowledge, not re-opened this session: SelfCheckGPT (arXiv 2303.08896), FActScore (2305.14251), SAFE (2403.18802), TruthfulQA (2109.07958), HaluEval (2305.11747), MiniCheck (2404.10774), semantic entropy (Nature, 2024, doi:10.1038/s41586-024-07421-0), IndicLID (2305.15814), IndicXlit / Aksharantar (2205.03018), BNS in force from 1 July 2024, Hugging Face Spaces free-tier RAM.
