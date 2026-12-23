# Chatbot audit

50 question groups, checker version `72f5d52d3628`.

## How wrong the checker is

- It catches **50%** of false claims (95% interval 29% to 65%, 18 false claims tested).
- It wrongly flags **13%** of the other claims (95% interval 5% to 20%, 52 claims tested).

So a flagged rate below is **not** a hallucination rate. It only helps to compare chatbots, and only when the gap is larger than this error.

## Claims flagged as false

The intervals in the tables cover question luck only, not the checker's mistakes.

| Chatbot | All languages | English | Hindi | Hinglish |
|---|---|---|---|---|
| deepseek-r1:8b | 27% (19% to 34%, n=275) | 25% (16% to 34%, n=93) | 27% (17% to 38%, n=77) | 28% (20% to 36%, n=105) |
| qwen3:8b | 24% (19% to 29%, n=413) | 18% (11% to 26%, n=135) | 28% (19% to 37%, n=137) | 26% (19% to 34%, n=141) |

Languages are shown but not ranked: the checker's own error in each language is not known well enough.

## Which chatbot is better?

- **deepseek-r1:8b and qwen3:8b: No clear difference.** Gap +3 points, interval -9 to +15 including checker error, 40 question groups in common.

A chatbot is called better only when the whole interval is on one side of zero.

## Details

| Chatbot | Answers | Without a checkable claim | Supported | Flagged | Not enough evidence |
|---|---|---|---|---|---|
| deepseek-r1:8b | 120 | 0 | 79 | 73 | 123 |
| qwen3:8b | 120 | 0 | 132 | 99 | 182 |

**Trap questions** (about things that are false or do not exist) are kept out of everything above, because the checker was not built to notice that a chatbot accepted a false premise:

- deepseek-r1:8b: 30 answers, 25 of 79 claims flagged
- qwen3:8b: 30 answers, 25 of 94 claims flagged

**Mistake types** among flagged claims:

- deepseek-r1:8b: wrong attribution 29, wrong date 22, wrong number 11, other 11
- qwen3:8b: wrong attribution 37, other 29, wrong date 17, wrong number 15, outdated fact 1
