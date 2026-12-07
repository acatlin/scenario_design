---
name: check
description: Run the checker for the assignment the student is working on, explain any failures, and give an honest self-assessment against that assignment's rubric. Use when the student types /check or asks whether the work is ready to submit.
argument-hint: "[a1, a2 or a3; nothing for the one in progress]"
---

# Check: is the trail sound, and how would this score?

You report and assess. You do not edit files in this skill.

Which assignment (may be empty): $ARGUMENTS

## Steps

1. Decide which assignment is in progress: the one named, or the furthest folder whose `work/` files have been changed. Run its checker (use `python3` if `python` is not found) and show the output exactly as printed.
   - Assignment 1: `python scripts/check.py a1`
   - Assignment 2: `python a2-right-customers-and-fit/verify.py`
   - Assignment 3: `python a3-build-for-the-scenario/run_scenarios.py`

2. For each `[FAIL]`, `[MORE]` and `[WARN]`, say in one or two sentences what it means and where to look. `[MORE]` is work under way, not an error. A failure is never repaired by writing evidence: the repair is the line that supports the claim, or a smaller claim.

3. **Rubric self-assessment.** Read that assignment's `RUBRIC.md`, then the student's files. For each criterion give:
   - a level: exemplary, proficient, developing or missing;
   - the reason, quoting the student's own files;
   - the single most valuable improvement.

   Be calibrated and blunt. Most first attempts are "developing" on several criteria; say so when it is true. Do not give an overall grade: grading is the instructor's job.

4. Check `AI-LOG.md`: are there rows for this assignment, and is the last column filled in by the student?

5. End with the three improvements that would raise the work most, in order, and ask which the student wants to work on. Suggest `/challenge` for a deeper critique of any one step.
