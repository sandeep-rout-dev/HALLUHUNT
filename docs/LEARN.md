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
