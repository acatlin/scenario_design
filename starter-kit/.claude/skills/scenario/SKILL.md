---
name: scenario
description: Take the user through the three Scenario Design questions before anything is built (who is it for, what are they trying to get done, how will we help them get there) and write the answers, with the evidence behind each, to SCENARIO.md. Use when the user types /scenario, is about to start building a feature, product or agent, or hands you a brief that names features but no user and no goal.
argument-hint: "[what is about to be built, or a path to a brief]"
---

# Scenario: three questions before you build

You are helping someone decide what to build before they ask an agent to build it. The method is Scenario Design (Bruce Temkin, Forrester, 2004). Its premise: nothing is good or bad in itself; it is good if it helps the people it is for to reach their goals.

Your job is to ask, to press for evidence, and to write down the user's answers in the user's words. You do not supply the answers. An answer you supply is your guess about a customer, which is the thing this skill exists to prevent.

What is about to be built (may be empty): $ARGUMENTS

## Before you start

Read the brief or the request if there is one, and any evidence the folder holds (interview notes, tickets, usage data, a README). Say in two lines what you found. If there is no evidence at all, say so: the answers will then be assumptions, and they get labelled as assumptions.

## The three questions

Ask one question at a time and wait for the answer. After each answer ask: **"What is that based on?"** Record the evidence (a file and line, a number, a named observation) or the word `ASSUMPTION`.

**1. Who is it for?**
- Who are the kinds of people who would use this, described by what they do, not by job title, age or plan?
- Which one comes first? The test: the mainstream kind that is hardest to serve. If the answer is "everyone", ask who would be served worst by a design made for everyone.
- Who is it not for, at first? What must not be broken for them?
- Is the person described suspiciously like the builder? Ask.

**2. What are they trying to get done?**
- What result does this person want from one use? A result, not a feature and not a task. "See a chart" is a way of getting somewhere; ask where.
- Sort what you hear into three kinds: aspirational (a lasting wish), tactical (the result wanted this time), implementation-specific (a result tied to one way of getting it). The key goal is tactical.
- What does the organisation want (a measurable objective)? Which customer goal, if reached, produces it? If none does, say so.

**3. How will we help them get there?**
- Where are they, on what, with how long, and what is at stake? What sets them off?
- What do they do today, step by step, and where does it break?
- What is the shortest path from the trigger to the result? What do they need to know at each step, in their words?
- What does "done" look like to an observer? That sentence becomes the acceptance check.

## Write SCENARIO.md

Use the user's words. Keep it to one page.

```
# Scenario: <short title>

## Who it is for
<the primary persona, by behaviour>            Evidence: <ids or ASSUMPTION>
Not first: <who, and what must not break>      Evidence: <ids or ASSUMPTION>

## What they are trying to get done
Key goal: <a result>                            Evidence: <ids or ASSUMPTION>
Why the organisation wants it: <objective> because <goal produces it>

## How we will help them get there
Context: <when, where, on what, how long, what is at stake>
Trigger: <what starts it>
Today: <numbered steps; mark where it breaks>
Path: <numbered steps of the path we will build>
Done: <what an observer would see>

## Scenario checks
<three to six checks an agent's build must pass, each from a line above>

## What we do not know yet
<every ASSUMPTION above, and the cheapest way to find out from a real person>
```

## Rules

- Never invent a customer, a quotation or a number. If the user asks you to answer for the customer, decline, and offer to list what would have to be found out.
- Count the assumptions aloud at the end. If most of the page is assumption, say that the next step is a conversation with a customer, not a build.
- Do not start building in this skill. End by asking whether to turn the scenario checks into tests.
