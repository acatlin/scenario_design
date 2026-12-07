# Notes

Working notes for whoever teaches from, or extends, this workspace. See `MISSION.md` for the why.

## Who the learners are

- Graduate data science students who build for customers with coding agents. Strong on statistics, modelling and code. No design, product or customer-experience background is assumed: every term is defined on the site.
- They have Claude Code. The demonstration and the three assignments are agentic by design (files, scripts, a built artefact), not chat-only.
- The site is written to the student ("you"). Instructor-only material lives in `instructor/`, which Git ignores and which is never published.

## Teaching decisions

- **One argument.** Decide who it is for and what they are trying to get done before you tell the agent what to build; then check that it helped them get there. Every lesson, the deck, the demonstration and the assignments repeat it.
- **Customer fit has two sides, taught equally.** *Right customers*: which customers to serve first (lesson 2, assignment 2 steps 1 to 3). *Solution fit*: how well the thing helps the chosen customer reach the goal (lesson 4, assignment 2 steps 4 and 5, assignment 3).
- **Evidence first, and honest about its age.** The core sources are Forrester reports from 2004 to 2010. Lessons say when a number is old, how big the sample was and who paid. A claim that could not be verified against a page that was opened, or against the instructor's copy of a report, was left out.
- **Cite and paraphrase; do not re-host.** The Forrester and Temkin Group reports are licensed. The site states their ideas in its own words, with the report, date and page. Direct quotation is rare and short. Figures from the reports are not reproduced: the site draws its own.
- **No link to a login wall.** No Forrester account is available to this course. If a source needs a login, skip it: do not link to it from the site, and cite a client report by title and date with no link. Forrester's press releases, blog posts and podcast notes are public and can be linked. A report's page shows a short public summary and then asks for a client login, so it is not linked, and a claim taken from such a summary says so.
- **One glossary.** Terms follow `reference/glossary.html` everywhere. A new term needs a new entry.
- **Retrieval over re-reading.** Each lesson ends with a quiz that brings back earlier lessons, and has one exercise where the learner writes before seeing a worked answer.
- **Fair quizzes.** Within a question every option has the same number of words, and lengths stay within 12 characters. `tests/content.test.ts` enforces this.
- **The AI never plays a customer.** In the kit, evidence is the interview notes, the data and the tickets. The assignment 1 checker searches the notes for every quotation of five words or more.
- **Separate problems.** The demonstration (a city's parking permits), the assignments (Plumtally, a numbers service for small online shops), the tutor's practice briefs and the small examples inside lessons are all different, so that watching one does not give away another.
- **One case across three assignments.** Assignments 2 and 3 start from the student's own earlier work or from a one-page debrief in `instructor/handouts/`. The kit is one download; its README says openly that later folders show where the case ends up, and that marks are for the route.

## Conventions

- Lessons: `lessons/000N-dash-case.html`, numbered in teaching order, four to six in total (a test enforces the count).
- Shared look: `assets/css/course.css`, the same design system as the sibling site *Design Thinking for Data Scientists*. No inline `<style>` and no `style=""` attributes (the HTML validator rejects them).
- Interactive pieces are TypeScript in `src/`, bundled to one classic script so that pages also open from disk.
- British spelling in running text.
- No names of the instructor, the institution or the course on the public site. Invented people have first names only, and each page that uses an invented example says so.
- Citations in the kit: interview line `[P03.2]`, ticket `[T0123]`, computed number `[N:key]`.

## The lessons

| # | File | Title | The one win |
| --- | --- | --- | --- |
| 1 | `lessons/0001-three-questions.html` | Three questions before you build | Rewrite a build-first brief as three answered questions, and mark which answers are evidence and which are guesses |
| 2 | `lessons/0002-who-exactly.html` | Who, exactly? | Sort customers by what they do, choose a primary persona, and say who is not first |
| 3 | `lessons/0003-goals-not-features.html` | Goals, not features | Tell a goal from a feature, a task and a company objective, and write a scenario with a checkable "done" |
| 4 | `lessons/0004-does-it-fit.html` | Does it fit? | Run a scenario review and score the fit: goal reached, effort, feeling |
| 5 | `lessons/0005-scenario-design-for-agents.html` | Scenario design for agentic work | Turn a scenario into a specification and scenario checks for a coding agent |

## Examples that are reserved

Do not work these through in a lesson:

- **Riverbend parking permits**: the lecture demonstration (`instructor/demo/`).
- **Plumtally**: the three assignments (`starter-kit/`, `instructor/world/WORLD.md`).
- **The tutor's practice briefs**: on `tutor.html`.

Invent a different small example for a lesson and say that it is invented.

## How to write a lesson

Copy the shell and the order of parts from `lessons/0001-three-questions.html`: progress bar and eyebrow (`Lesson N of 5 · about M minutes`); `h1`; `.lede`; `.callout.win` with one win; two to four `h2` sections, each opening with something sourced; one inline SVG figure if a picture carries the idea; a `.callout.ds` box that translates into data science terms and says where the analogy breaks; one `.reveal` exercise; `.callout.source` naming one primary source; `.callout.ask` linking `../tutor.html`, the glossary and the cheat sheet; one `section.quiz`; a `.meta` line with the date sources were read; `.pager`. Target 900 to 1,300 words. One idea per lesson.

Quizzes: five to seven questions as JSON inside `section.quiz`. Quiz id `lesson-N`; question ids `lN-q1`, `lN-q2`. Four options, one right, same number of words in each option. From lesson 2 on, the last two questions reach back to earlier lessons and begin "From lesson N."

Before calling a lesson done: `npm run check`, then open the page at desktop and phone widths and read it through.
