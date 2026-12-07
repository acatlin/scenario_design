---
name: review
description: Run a scenario review. Walk one scenario (a persona, a goal, a context) through something that has been built, step by step, and record where the path to the goal breaks. Use when the student types /review, or asks whether a build serves the scenario.
argument-hint: "<what to review, e.g. build-a or work/tool> [path to the scenario]"
---

# Review: walk the scenario through the build

A scenario review is the cheapest test of a build: take the persona and the goal, try to reach the goal as that person would, and write down every place the path breaks. Temkin's 2004 report calls expert reviews of this kind one of the most time- and cost-effective ways to test an experience.

You operate the build and report what appears. The student judges, as the persona, whether each step works.

What to review, and the scenario (may be empty): $ARGUMENTS

## Steps

1. Find the scenario: the file the student names, or `a1-three-questions/work/04-scenario.md`, or `SCENARIO.md`. Read the persona, the goal, the context and "done". If there is no written scenario, stop and say that a review needs one.

2. State the persona's starting point in one line: who, where, on what, with how long, wanting what.

3. Walk the path. For each step:
   - run the build as the persona would at this point (the command, the screen, the request) and show **exactly** what comes back;
   - ask the student three questions, one at a time: *Would she know what this is telling her? Would she know what to do next? Is she closer to the goal?*
   - record the step in the review sheet: what she does, what she sees, the student's three answers, and `BREAK` with a reason where any answer is no.

4. Stop when the goal is reached or the persona would give up. Count: steps taken, breaks, words on screen she does not use, and whether "done" was reached.

5. Write the sheet to the file the assignment names (`work/review-a.md`, `work/review-b.md`) or to `REVIEW.md`, in the student's words. End with the three breaks that matter most to the goal, and ask which to fix first.

## Rules

- Do not play the customer. You do not say what she would feel or do; you show what the build does and ask the student, who answers from the evidence. Where the evidence is silent, record `UNKNOWN: ask a real customer`.
- Report the build's output as it is. Do not describe what it was meant to do.
- A review finds breaks; it does not prove fit. Say so at the end: only real customers reaching real goals do that.
- Do not fix the build in this skill.
