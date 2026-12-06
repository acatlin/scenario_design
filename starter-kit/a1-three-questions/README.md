# Assignment 1: three questions, answered from evidence

*Plumtally and its customers are invented for teaching.*

Sam wants to start building "Ask Plumtally" on Monday. Before anyone writes a prompt, you will answer the three questions of Scenario Design for this product, from what eight customers said, and replace the brief with one page that a team (or a coding agent) could build from.

**By the end you can** turn a build-first brief into a one-page scenario brief in which the target user, the key goal and the path each trace to evidence.

**Time:** about 90 minutes. **Work alone.**

**Hand in:** the six files in `work/`, and `AI-LOG.md` from the kit's top folder.

## The three questions

1. Who are your target users?
2. What are their key goals?
3. How can you help them achieve those goals?

They are from Bruce Temkin's 2004 Forrester report on Scenario Design. Lessons 1 to 3 on the course site explain each one.

## Steps

### 0. Guess first (2 minutes)

Read `../world/company.md` and `../world/brief.md`. **Before you open any interview**, write your own answers to the three questions in `work/00-first-guess.md`. It is not marked for being right. You will compare it with the evidence at the end.

### 1. Segments by behaviour (25 minutes)

Read all eight interviews in `../world/interviews/` yourself. They are short. Then fill in `work/01-segments.md`:

- choose two or three **ranges of behaviour** that separate these people by what they do with the numbers;
- place each person on each range, citing a line of theirs, like `[P03.2]`;
- name the segments by behaviour, and say whether plan would have grouped people the same way.

Claude Code can help you find lines: `/evidence what do people do after they look at the numbers?` It lists lines; you decide what they mean.

### 2. The primary persona (15 minutes)

In `work/02-persona.md`, choose which segment to design for first. Temkin's test: the mainstream segment that is hardest to serve. Then write the persona: a composite with a new name, built from at least three interviewees, with evidence on every line. Say who is not the primary persona, why, and what must not be broken for them.

### 3. Goals (15 minutes)

In `work/03-goals.md`, list at least nine goals you heard and sort each as aspirational, tactical or implementation-specific. Choose the key goal. Then pair each of the three business objectives with the customer goal that would produce it.

### 4. The scenario (15 minutes)

In `work/04-scenario.md`, write one scenario: the persona, the goal, the context, the trigger, the path she takes today with the step where it breaks, and what "done" would look like to an observer.

### 5. The scenario brief (15 minutes)

In `work/05-scenario-brief.md`, write the page that replaces Sam's brief. At most 450 words. It ends with three things you do not know yet and with what changed from your first guess.

### 6. Challenge, check, log (10 minutes)

```
/challenge
python scripts/check.py a1
```

Run both from the kit's top folder. Answer the challenges that hold. Fix every `[FAIL]`; finish every `[MORE]`. Fill in the last column of `AI-LOG.md` yourself.

## Rules

- **The AI never plays a customer.** No invented people, quotations or numbers. The checker searches the notes for every quotation of five words or more.
- **You do the judging.** The ranges, the segments, the primary persona, the key goal and the scenario are yours. Claude Code may find lines, tabulate, and argue against you.
- **Every claim about a customer has a line after it.** If you cannot find one, write "assumption" and move the sentence to "What we do not know yet".

## What good work looks like

See `RUBRIC.md`. The short version: a reader who has only your one-page brief could tell who it is for, what that person is trying to get done, and what to build first, and could check every claim against the notes.
