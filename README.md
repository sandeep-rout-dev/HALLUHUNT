# HalluHunt

HalluHunt hunts down hallucinations in what AI chatbots tell you about India, claim by claim, in English, Hindi and Hinglish, and shows the evidence.

**Status:** Phase 1 (dataset). See `docs/` for research, decisions, guidelines and learning notes.

## Setup

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"     # Windows; use .venv/bin/python elsewhere
```

## Dataset tools

```bash
python -m halluhunt.annotate                         # annotation tool at http://127.0.0.1:8765
python -m halluhunt.dataset check                    # quality checks
HALLUHUNT_CONTACT=<your repo URL> python -m halluhunt.dataset check --links
python -m halluhunt.dataset stats
python -m halluhunt.dataset sample                   # agreement sample (20%, stratified)
python -m halluhunt.dataset agreement <name1> <name2>
python -m halluhunt.dataset export                   # verified questions -> build/questions.jsonl
python -m pytest
```

Data lives in `data/groups/<category>.jsonl`. The first 150 groups are seed drafts, marked `draft` until a human verifies each one against its source (see `docs/ANNOTATION_GUIDELINES.md`).
