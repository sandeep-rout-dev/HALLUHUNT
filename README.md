# HalluHunt

HalluHunt hunts down hallucinations in what AI chatbots tell you about India, claim by claim, in English, Hindi and Hinglish, and shows the evidence.

**Status:** Phase 2 (checker) works end to end and has had its first evaluation. Phase 3 (comparing chatbots) has its tools ready and waits for 50 question groups to be verified by a person; see [docs/AUDIT.md](docs/AUDIT.md). See `docs/` for research, decisions, guidelines and learning notes.

## How good is the checker?

First test on 70 hand-labelled claims from two small local chatbots (details and limits in [docs/EVALUATION.md](docs/EVALUATION.md)):

- When it says **supported**, it was right 26 of 27 times. It approved 1 of 18 false claims.
- Overall accuracy is **56%** (95% interval 44-68%), macro F1 0.49. It often says "not enough evidence" when evidence exists, and its "contradicted" verdicts are right only 9 of 16 times.

It is a careful early version, not a finished fact-checker.

## Setup

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev,ml]"     # Windows; use .venv/bin/python elsewhere
```

Put `HALLUHUNT_CONTACT=<your repo URL>` in a `.env` file: Wikipedia requires contact details from scripts. The first check downloads about 5 GB of models.

## Check an answer

```python
from halluhunt.pipeline.checker import Checker

for c in Checker().check("Taj Mahal Akbar ne banwaya tha.").claims:
    print(c.verdict["label"], c.mistake, "|", c.claim.text, "|", c.explanation["text"])
```

`python scripts/live_test.py` runs 28 claims with known answers (about 8 minutes on CPU).

## Compare chatbots

```bash
python -m halluhunt.audit status        # steps, rules and limits: docs/AUDIT.md
```

## Dataset tools

```bash
python -m halluhunt.annotate                         # annotation tool at http://127.0.0.1:8765
python -m halluhunt.dataset check                    # quality checks
python -m halluhunt.dataset check --links
python -m halluhunt.dataset stats
python -m halluhunt.dataset sample                   # agreement sample (20%, stratified)
python -m halluhunt.dataset agreement <name1> <name2>
python -m halluhunt.dataset export                   # verified questions -> build/questions.jsonl
python -m pytest
```

Data lives in `data/groups/<category>.jsonl`. The first 150 groups are seed drafts, marked `draft` until a human verifies each one against its source (see `docs/ANNOTATION_GUIDELINES.md`).
