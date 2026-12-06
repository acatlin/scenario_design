# Scenario design kit

*Plumtally, its customers and every number in this kit are invented for teaching. No real company or person is described.*

This folder is your workspace for three assignments on one case. You join a small company, Plumtally, on the day its technical founder hands the team a brief: build an AI chat box. Over three assignments you find out who the product is really for, decide with data which customers to serve first, and then have a coding agent build for that person and prove that it fits.

| Assignment | Folder | You will | About |
| --- | --- | --- | --- |
| 1. Three questions, answered from evidence | `a1-three-questions/` | Turn the brief into a one-page scenario brief: a primary persona, a key goal and a path, each traced to what customers said | 90 minutes |
| 2. Which customers, and how well does it fit today? | `a2-right-customers-and-fit/` | Test your segments against usage data, choose who to design for first, and measure how well today's product serves them | 3 hours |
| 3. Build for the scenario, and prove the fit | `a3-build-for-the-scenario/` | Write a specification and scenario cases, have Claude Code build to them, and show the fit with checks and a scenario review | 5 hours |

Each folder has its own `README.md` with the steps and a `RUBRIC.md`. Do them in order. Assignments 2 and 3 start from your own earlier work, or from a one-page debrief if your instructor posts one.

**A note on reading ahead.** The later folders show where the case ends up. You can look. Your mark in each assignment is for the route: the evidence behind each choice, in your own words.

## Start here

1. Open this folder in Claude Code (`claude` in a terminal here, or File → Open Folder in the desktop app).
2. Read `world/company.md` and `world/brief.md`. Ten minutes.
3. Open `a1-three-questions/README.md` and begin.

You need Python 3.10 or later for the checking scripts. Nothing has to be installed.

## Three rules

1. **The AI never plays a customer.** It does not invent a person, a quotation or a number. Evidence is what is in this kit: the interview notes, the data and the tickets. In your own projects, evidence is what real people said and did.
2. **You do the judging.** Which behaviour defines a segment, who comes first, which goal is the key one, what "done" means: these are yours. Claude Code can gather, tabulate, compute, build and argue against you.
3. **Every claim has a trail.** Cite interview lines as `[P03.2]`, tickets as `[T0123]`, computed numbers as `[N:key]`. A sentence you cannot trace is a guess: label it as one.

## What Claude Code can do here

`CLAUDE.md` tells it how to behave in this folder: as a coach and a builder, not as a ghost-writer. Five skills are included.

| Type this | It does this |
| --- | --- |
| `/scenario` | Takes you through the three questions for whatever you are about to build, asks for the evidence behind each answer, and writes `SCENARIO.md` in your words. Copy `.claude/skills/scenario/` into your own projects. |
| `/evidence a question` | Finds the interview lines and tickets that bear on a question and lists them word for word with their ids. It does not summarise them into conclusions. |
| `/challenge` | Argues against your current work: where you designed for yourself, for the loudest customer, or for a feature. |
| `/review` | Walks a scenario through something that has been built, step by step, and records where the path breaks. |
| `/check` | Runs the checker for the assignment you are on and assesses your work against its rubric. |

## Checking your work

```
python scripts/check.py a1
python a2-right-customers-and-fit/verify.py
python a3-build-for-the-scenario/run_scenarios.py
```

Use `python3` if `python` is not found. `[OK]` is done, `[MORE]` is not finished yet, `[FAIL]` is wrong and needs fixing. A failure is never fixed by inventing evidence. It is fixed by finding the line that supports the claim, or by making a smaller claim.

## The AI log

`AI-LOG.md` is part of every submission. One row for each substantial request. The last column is yours: what you kept, what you changed, what you overruled, and why.
