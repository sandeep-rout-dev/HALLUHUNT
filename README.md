# HalluHunt

HalluHunt hunts down hallucinations in what AI chatbots tell you about India, claim by claim, in English, Hindi and Hinglish, and shows the evidence.

**Status:** Phase 2 (checker pipeline): steps 2a-2e work end to end; 2f (evaluation) is in progress. Phase 1's questions still need human verification. See `docs/` for research, decisions, guidelines and learning notes.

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
