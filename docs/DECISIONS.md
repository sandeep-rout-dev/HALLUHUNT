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
