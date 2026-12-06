# Scenario Design for Agentic Work

A short course for graduate students who build products for customers with coding agents: five short lessons, three assignments of rising difficulty on one case, done with Claude Code as a teammate, an AI tutor prompt, and an annotated list of sources.

**The site:** https://acatlin.github.io/scenario_design/

The course's argument, in one line: decide who it is for and what they are trying to get done before you tell the agent what to build, then check that it helped.

It teaches Scenario Design, the method set out in Bruce Temkin's 2004 Forrester report, as three questions: who are your target users, what are their key goals, and how can you help them achieve those goals?

## What is here

| Path | What it is |
| --- | --- |
| `index.html` | Home page: the plan for before, during and after class |
| `lessons/` | Five lessons. Each has one win, cited sources, an exercise where you write before you see an answer, and a quiz |
| `assignments.html` | Three assignments on one invented case, with their rubrics |
| `starter-kit/` | The folder students work in for all three: the case, interview notes, usage data, work files, checkers, and rules and skills that make Claude Code a coach and a builder but never a stand-in for a customer |
| `tutor.html` | A prompt that turns an AI assistant into a tutor for a brief you provide |
| `resources.html` | The sources behind the course, with a note on how far to trust each |
| `reference/` | A glossary and a one-page cheat sheet |
| `assets/`, `src/` | One shared stylesheet, and the TypeScript behind the quizzes and exercises |
| `MISSION.md`, `RESOURCES.md`, `NOTES.md`, `learning-records/` | The teaching workspace: why the course exists, its sources, and how to extend it |

Worked solutions, the lecture deck and the demonstration script are not in this repository.

## For students

Start at the site. The assignments page has the kit as a download; unzip it, open the folder in Claude Code, and read its `README.md`.

Three rules hold throughout:

1. The AI never plays a customer. Evidence is what real people said and did.
2. You do the judging: who comes first, which goal is key, what "done" means.
3. Every claim about a customer traces to an interview line, a ticket, or a number you can recompute.

The kit's scripts need Python 3.10 or later and nothing else.

## Building and testing

Needs Node 24 or later.

```sh
npm ci
npm run check        # type-check, build, unit and content tests, HTML validation, internal links
npm run serve        # the built site at http://localhost:4173
npm run check:links  # every external link (slow; run before a release)
```

The pages are plain HTML and also open straight from disk once `npm run build` has produced `assets/js/course.js`.

What the tests hold in place:

- every lesson states its one win, cites its sources, recommends a primary source, points to the tutor, ends with a quiz, and links to the glossary, the cheat sheet and its neighbours;
- every quiz question has four options with the same number of words and nearly the same length, so that formatting gives nothing away;
- the rubrics on the assignments page match the ones in the kit;
- the kit's checkers run on an untouched kit without failing, and catch a quotation that no customer said;
- every internal link and anchor resolves.

GitHub Actions runs the same checks on each pull request and publishes the site from `main`.

## Adding a lesson

`NOTES.md` has the anatomy of a lesson, the conventions, and the examples that are reserved for the lecture and the assignments. Copy `lessons/0001-three-questions.html` as the pattern.

## Sources

The core sources are Forrester Research reports by Bruce D. Temkin and colleagues (2004 to 2010). They are licensed, so the course states their ideas in its own words, cites the report and page, and does not re-host them. The public texts are Forrester's [announcement of the 2004 report](https://www.forrester.com/press-newsroom/forrester-introduces-a-disciplined-approach-to-customer-experience) and a [2012 article by a Forrester analyst](https://uxmag.com/articles/scenario-design-unifies-the-splinternet-experience). Every source is listed on the [resources page](https://acatlin.github.io/scenario_design/resources.html).

The companies, cities, shops and people in the examples are invented, and each page says so.

## Reuse

No open licence has been applied yet. Until one is, please link to the site rather than copying it. Quoted material belongs to its authors. The design system is shared with the sibling course [Design Thinking for Data Scientists](https://acatlin.github.io/pm_designthinking/).
