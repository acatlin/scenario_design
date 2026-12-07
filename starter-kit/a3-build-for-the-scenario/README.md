# Assignment 3: build for the scenario, and prove the fit

*Plumtally, the shop and its customers are invented for teaching.*

Sam's team is going to build something either way. In this assignment you have Claude Code build twice from the same data: once from Sam's feature list (that build is done for you: Build A), and once from your scenario (Build B). Then you show, with checks and a scenario review, which one helps your persona reach her goal.

**By the end you can** turn a scenario into a specification and a set of scenario checks for a coding agent, have the agent build to them, and show with the checks and a scenario review how well the result fits the person it is for.

The idea to leave with: **the same coding agent builds a very different thing from a scenario brief than from a feature list, and a scenario can be turned into checks that show the difference.**

**Time:** about 5 hours. **Work alone.**

**Hand in:** everything in `work/`: `review-a.md`, `SPEC.md`, `cases/` (at least eight cases), `tool/sunday.py`, `review-b.md`, `fit-report.md`, and `out/` with the results of your first and last runs. Add `AI-LOG.md` from the kit's top folder.

## What you start from

- **Your persona and your key scenario** from assignment 1, with whatever assignment 2 changed, or the instructor's debrief if one was posted. Below, your key scenario is called **S1**. This shop belongs to someone who reorders stock from suppliers; if your persona does not, use the debrief's persona and scenario for this assignment and say so at the top of `SPEC.md`.
- `shop/`: one shop's data, small enough to check by hand. Read `shop/README.md` first.
- `build-a/`: Build A, what Claude Code built from Sam's brief alone. Read `build-a/README.md`.
- `run_scenarios.py`: runs your cases against your tool and reports.
- `work/`: the templates, and three worked example cases in `work/cases/`.

Run every command below from this folder (`a3-build-for-the-scenario`). From the kit's top folder, put `a3-build-for-the-scenario/` in front of the file names. Use `python3` if `python` is not found.

## The steps

### 1. Scenario review of Build A (45 minutes)

```
python build-a/ask_plumtally.py --shop shop
```

Walk S1 through Build A as your persona would, step by step, from the trigger to the moment she reaches the goal or gives up. Record each step in `work/review-a.md`: what she does, what she sees, and three answers. Would she know what this is telling her? Would she know what to do next? Is she closer to the goal? Write `BREAK` and the reason wherever an answer is no.

What she types must come from the evidence: her own words in the notes, with the line cited, such as `[P01.8]`. Where the notes are silent, write `UNKNOWN: ask a real customer`. Paste what the build shows in code blocks or `backticks`: double quotation marks are for customers' words, and the citation checker looks for every one in the notes. Typing `/review build-a` in Claude Code runs the build for you and asks you the three questions; the answers are yours.

### 2. The specification (60 minutes)

Turn your scenario into `work/SPEC.md`: the document Claude Code will build from. The template has a heading for each part: who it is for, the key goal, the context, the path, what "done" means, the rules in plain words, the answer screen, the words she uses and the words to keep out, requests from someone else, what is out of scope, the tool contract, and your assumptions. Every item names its evidence, an interview line or the word **Assumption**.

The rules decide what to reorder, how much, and whether she can pay. You may start from the reference rules below or write your own. Either way, `SPEC.md` states them in plain words, precisely enough that you can work a case out by hand.

The reference rules:

1. Weekly rate: the average units sold a week over the last four full weeks.
2. Days of cover: units on hand ÷ (weekly rate ÷ 7).
3. Reorder if the days of cover are fewer than the lead time + 7 days (she orders only on Mondays).
4. Quantity: enough for the lead time + 28 days of sales, minus the units on hand, rounded up to whole packs and never below the minimum order.
5. Cost: units × restock cost.
6. She can pay if the total cost is no more than the money in the account minus the bills due this week.
7. If she cannot: keep the products with the fewest days of cover until the money runs out, and list the rest as waiting, at risk of running out.
8. A product with fewer than four weeks of history uses what there is, and is marked unsure.
9. A spike (last week at least double the average of the three weeks before) is mentioned.

These rules leave gaps. What if a product sold nothing? What if a stock count is missing? Does 'until the money runs out' stop at the first product that does not fit, or try the next, cheaper one? What happens when the answer is too long for the screen? Close each gap in `SPEC.md`, or Claude Code will close it for you with its own guess.

Check the trail from the kit's top folder:

```
python scripts/check.py cite a3-build-for-the-scenario/work/SPEC.md
```

### 3. Scenario cases (60 minutes)

A case is one Sunday: what is different about the shop's data that week, and what the answer must contain. Write at least eight cases in `work/cases/`, one JSON file each. Three are worked for you (`01`, `02`, `08`); read `work/cases/README.md` for the format. Add at least these:

| Case | The Sunday |
| --- | --- |
| `01` (extend it) | The plain Sunday: add the units for each product, the total, and the yes or no, under your rules |
| `03` | Nothing to reorder |
| `04` | A product with too little history |
| `05` | A minimum order larger than the need |
| `06` | A sudden spike |
| `07` | Missing stock data |

Work every expected value out **by hand**, from the shop's files and your `SPEC.md`, before the tool exists, and put the working in the case's `"working"` lines. Every check names its evidence. `python run_scenarios.py --kinds` lists the patches and checks you can use.

Never copy a value from the tool's output into a case. When the tool and your hand working disagree, find out which is wrong.

### 4. Build B (30 minutes)

Have Claude Code build `work/tool/sunday.py` from your `SPEC.md`. Give it the specification, the shop folder and the tool contract below. **Do not show it your cases**: they are your held-out test set, and a tool built to pass them proves nothing. A prompt that works:

```
Build the tool that work/SPEC.md describes, in work/tool/sunday.py. Python 3.10 or later,
standard library only, no network. The contract is in the tool contract section of SPEC.md.
Follow the rules exactly. Where SPEC.md is silent or unclear, do not guess about the customer:
ask me, or choose the simplest behaviour and list it under ASSUMPTIONS at the top of the file.
Run it on shop/ in both modes and show me the output. Do not open work/cases/.
```

Every question Claude Code asks you is a gap in your specification: write the answer into `SPEC.md`, not only into the chat. Then run the cases, and keep this first run:

```
python run_scenarios.py
```

Copy `work/out/results.json` to `work/out/results-first.json` before you change anything.

### 5. Review and iterate (60 minutes)

Walk S1 through Build B in `work/review-b.md`, as in step 1. Then walk it again on two or three harder Sundays: `python run_scenarios.py --show` prints the screen for each case. Read the `ASSUMPTIONS` at the top of the tool: each one is a place where the agent filled a gap. For each, ask what she would see on a Sunday where it matters.

For each break you find: change `SPEC.md` (most breaks are gaps in the specification), add or tighten a check so that the break fails a case, have Claude Code fix the tool (now you may show it the failures), and run the cases again. Do at least one round. Your last run's `work/out/results.json` is part of what you hand in.

### 6. Fit report (30 minutes)

One page in `work/fit-report.md`: checks passed on the first build and on the last; steps to the goal in Build A and in Build B; where the agent filled a gap with its own assumption and what in your specification corrected it; and what is still unknown and needs a real customer.

## The tool contract

```
python work/tool/sunday.py --shop <folder>                  the answer, as plain text for a phone screen
python work/tool/sunday.py --shop <folder> --json           one JSON object instead
python work/tool/sunday.py --shop <folder> --ask "<words>"  optional: the words someone typed
```

The JSON object holds:

| Field | What it holds |
| --- | --- |
| `reorder` | What to order on Monday: a list of objects, each with `product` (the name), `units` and `cost`. You may add `id`. When money is short, only what fits. |
| `total_cost` | The cost of the `reorder` list, as a number. |
| `money_available` | Money in the account minus the bills due this week, as a number. |
| `affordable` | `true` if everything that needs ordering fits in `money_available`; `false` if anything had to wait. |
| `wait` | Products that need ordering but do not fit in the money: a list of names. |
| `unsure` | Products whose answer rests on thin or missing data: a list of names. |
| `declined` | `true` only when `--ask` asked for something the tool does not do. Leave it out, or `false`, otherwise. |

`--ask` is how a case tests a request from the wrong user. A case gives the words; the tool decides whether they are the question it answers. If they are not, it says so briefly, does not attempt the request, and sets `declined` to `true`. Which requests to turn away, and what to say, is part of your `SPEC.md`.

The tool reads the shop folder and never changes it. It exits with code 0 when it has answered (a declined request is an answer), and with a message on the error stream and a non-zero code when it cannot read the shop. `work/tool.json` tells the checker how to start it; the word `python` there is replaced by the Python that runs the checker.

## Rules

- **The AI never plays the customer.** It runs the builds and does the arithmetic. It does not decide what your persona would type, feel or choose. You answer the review questions, from the evidence.
- **You write the specification and the cases, and you judge. Claude Code builds.**
- **Expected values are worked by hand,** never copied from a tool's output.
- **Every check names its evidence:** an interview line such as `[P06.2]` or a section of your `SPEC.md`. The checker warns when one is missing.
- Do not edit `shop/` or `build-a/`. The checker patches a copy of the shop for each case.

## Working with Claude Code

- Claude Code builds; it does not write your specification, your cases or your reviews. `CLAUDE.md` asks it to stop and ask where your specification is silent. When it does, the question tells you what your specification is missing.
- Keep the first build blind to the cases. After the first run, sharing the failures is fine.
- `/review` walks a scenario through a build; `/check` runs this checker and assesses your work against `RUBRIC.md`; `/challenge` argues against your specification.
- Add a row to `AI-LOG.md` for each substantial request. In the last column, say what you kept, changed or overruled.

## What the checker tells you

`[OK]` a check passed. `[FAIL]` a check failed: fix the tool, or the case if your hand working was wrong. `[MORE]` not finished yet (no tool yet, or fewer than eight cases). `[WARN]` worth a look (a check with no evidence, or a citation that is not in the notes).

It exits with 0 when nothing has failed: every check passed, or the work is simply not finished yet (no tool built, no cases). It exits with 1 when a check fails, the tool crashes or a case file is malformed, and with 2 when it cannot run at all (`work/tool.json` or the shop data is missing).

## What good work looks like

See `RUBRIC.md`. The short version: a reader can follow each line of your specification to a line of evidence, can check each expected value with a pencil, and can see from your two reviews and your fit report where Build A breaks, where Build B first broke, and what you changed.
