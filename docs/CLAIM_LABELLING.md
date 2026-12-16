# Labelling claims for the checker's evaluation (step 2f)

The checker's accuracy is measured against **your** labels, so they matter more than any code here. Never let a chatbot pick the label: that would measure agreement between two AIs, not truth. Using one to *find* a page is fine, if you then open the page, read it and decide yourself.

## How to start

1. Run `python -m halluhunt.annotate` and open http://127.0.0.1:8765.
2. Type your name at the top right and press Tab.
3. Open the **Label claims** tab. One claim is highlighted inside the chatbot's answer.

You don't see the chatbot's name or our checker's verdict. Both could sway you.

## For each claim

1. Open one of the links, or search Wikipedia with the links provided. Official sites (PIB, India Code, WHO, myScheme) are just as good. The links come from draft questions, so they are starting points, not proof.
2. Press **1-4** or click a label:

| Key | Label | Use it when |
|---|---|---|
| 1 | Supported | A source clearly says the same thing |
| 2 | Contradicted | A source clearly says something different |
| 3 | Not enough evidence | You looked for up to 5 minutes and found nothing clear |
| 4 | Not a claim | The text is broken, an opinion, or has nothing to check |

3. For 1 and 2, paste the **link** and the **sentence** that proves it (at most 300 characters).
4. Click **Save & next**.

## Hard cases

- **Garbled or meaningless sentence** (one chatbot writes poor Hinglish): Not a claim. Don't spend time guessing.

- **Part right, part wrong** ("launched in 2015 by Nehru"): Contradicted. One wrong part makes the claim wrong.
- **Right but rounded** ("about 1.4 billion"): Supported, if the rounding is fair.
- **Used to be true** (Port Blair as the capital): Contradicted, with "outdated" in the comment.
- **Sources disagree:** trust the official one. If it is still unclear, Not enough evidence.
- **Your own knowledge says it's wrong, but you can't find a source:** Not enough evidence.
- **Odd grammar, but you can tell what is meant:** judge the meaning.

## How much to label

The tool shows the **test half** first (107 claims). Only people may label it. The practice half that follows is optional.

| Labels | What it gives us |
|---|---|
| The first 75 test claims | The first real accuracy numbers |
| All 107 test claims | The final numbers, with narrower error margins |
| A second person, on about 40 of the same claims | Cohen's kappa, which shows the labels are reliable |

Labels are saved one by one in `data/claims/labels/<name>.jsonl`, so you can stop at any time. `python -m halluhunt.evaluation progress` shows how far you are.

## After labelling

```bash
python -m halluhunt.evaluation predict                 # runs the checker on every claim; hours on CPU, resumable
python -m halluhunt.evaluation predict --no-translit   # the same without our Hinglish handling
python -m halluhunt.evaluation report <your name> --practice <practice label files>
```

**Don't change the checker to fix mistakes seen in the test half.** Once we do, that half stops being a fair test.
