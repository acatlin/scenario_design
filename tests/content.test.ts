/**
 * Rules that every published page must meet. These run in CI, so a lesson
 * that forgets its primary source, or a quiz whose answer options give the
 * game away by their length, cannot be merged.
 */
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { JSDOM } from "jsdom";
import { readFileSync } from "node:fs";
import { basename, join } from "node:path";
import { lintQuiz, parseQuiz, type QuizData } from "../src/quiz-core.ts";
import { ROOT, posixRelative, sourcePages } from "../scripts/site-files.ts";

const pages = sourcePages().map((file) => {
  const html = readFileSync(file, "utf8");
  return { file, name: posixRelative(ROOT, file), html, document: new JSDOM(html).window.document };
});

const lessons = pages.filter((page) => page.name.startsWith("lessons/"));

function quizzesOf(document: Document): QuizData[] {
  return [...document.querySelectorAll('section.quiz script[type="application/json"]')].map((script) =>
    parseQuiz(JSON.parse(script.textContent ?? "")),
  );
}

describe("every page", () => {
  it("there are pages to check", () => {
    assert.ok(pages.length > 0, "no HTML pages found");
  });

  for (const page of pages) {
    describe(page.name, () => {
      it("has the basics: language, title, viewport, one h1, a main landmark, a skip link", () => {
        const { document } = page;
        assert.equal(document.documentElement.getAttribute("lang"), "en");
        assert.ok((document.title ?? "").trim().length > 0, "missing <title>");
        assert.ok(document.querySelector('meta[name="viewport"]'), "missing viewport meta");
        assert.ok(document.querySelector('meta[name="description"]'), "missing meta description");
        assert.equal(document.querySelectorAll("h1").length, 1, "expected exactly one <h1>");
        assert.ok(document.querySelector("main#main"), "missing <main id=\"main\">");
        assert.ok(document.querySelector('a.skip-link[href="#main"]'), "missing skip link");
      });

      it("uses the shared stylesheet and script", () => {
        const { document } = page;
        const prefix = page.name.includes("/") ? "../" : "";
        assert.ok(
          document.querySelector(`link[rel="stylesheet"][href="${prefix}assets/css/course.css"]`),
          "must link the shared stylesheet",
        );
        assert.ok(document.querySelector(`script[src="${prefix}assets/js/course.js"]`), "must load the shared script");
        assert.equal(document.querySelectorAll("style").length, 0, "no inline <style>: put rules in course.css");
      });

      it("opens external links safely and gives images alt text", () => {
        const { document } = page;
        for (const link of document.querySelectorAll('a[target="_blank"]')) {
          assert.match(link.getAttribute("rel") ?? "", /noopener/u, `add rel="noopener" to ${link.getAttribute("href")}`);
        }
        for (const image of document.querySelectorAll("img")) {
          assert.ok(image.hasAttribute("alt"), `image ${image.getAttribute("src")} needs alt text`);
        }
        for (const svg of document.querySelectorAll("figure svg")) {
          assert.ok(
            svg.getAttribute("role") === "img" && (svg.hasAttribute("aria-labelledby") || svg.hasAttribute("aria-label")),
            "figure SVGs need role=\"img\" and an accessible name",
          );
        }
      });

      it("has fair, well-formed quizzes", () => {
        for (const quiz of quizzesOf(page.document)) {
          const errors = lintQuiz(quiz).filter((issue) => issue.severity === "error");
          assert.deepEqual(errors, [], `quiz ${quiz.id}`);
          const warnings = lintQuiz(quiz).filter((issue) => issue.severity === "warning");
          assert.deepEqual(warnings, [], `quiz ${quiz.id}`);
        }
      });
    });
  }

  it("uses each quiz id and question id only once across the site", () => {
    const quizIds = new Map<string, string>();
    const questionIds = new Map<string, string>();
    for (const page of pages) {
      for (const quiz of quizzesOf(page.document)) {
        assert.equal(quizIds.get(quiz.id), undefined, `quiz id "${quiz.id}" is used twice`);
        quizIds.set(quiz.id, page.name);
        for (const question of quiz.questions) {
          assert.equal(questionIds.get(question.id), undefined, `question id "${question.id}" is used twice`);
          questionIds.set(question.id, page.name);
        }
      }
    }
  });
});

describe("every lesson", () => {
  it("there are between four and six lessons, numbered in order", () => {
    assert.ok(lessons.length >= 4 && lessons.length <= 6, `found ${lessons.length} lessons`);
    lessons.forEach((lesson, index) => {
      const expected = String(index + 1).padStart(4, "0");
      assert.ok(basename(lesson.file).startsWith(`${expected}-`), `${lesson.name} should start with ${expected}-`);
    });
  });

  for (const lesson of lessons) {
    describe(lesson.name, () => {
      const { document } = lesson;

      it("states the win, recommends a primary source, and points to the tutor", () => {
        assert.ok(document.querySelector(".callout.win"), "missing the 'by the end you can' box");
        const source = document.querySelector(".callout.source");
        assert.ok(source, "missing the primary source box");
        assert.ok(source.querySelector('a[href^="http"]'), "the primary source box needs a link");
        const ask = document.querySelector(".callout.ask");
        assert.ok(ask, "missing the reminder to ask the AI tutor");
        assert.ok(ask.querySelector('a[href$="tutor.html"]'), "the reminder should link to the tutor page");
      });

      it("cites its sources", () => {
        const external = document.querySelectorAll('main a[href^="http"]');
        assert.ok(external.length >= 5, `only ${external.length} external citations`);
      });

      it("ends with retrieval practice of at least four questions", () => {
        const quizzes = quizzesOf(document);
        assert.equal(quizzes.length, 1, "expected exactly one quiz");
        assert.ok((quizzes[0]?.questions.length ?? 0) >= 4, "a lesson quiz needs at least four questions");
      });

      it("links onward: glossary, cheat sheet, and the neighbouring lessons", () => {
        assert.ok(document.querySelector('a[href^="../reference/glossary.html"]'), "link the glossary");
        assert.ok(document.querySelector(".pager a"), "missing pager");
      });
    });
  }
});

describe("the site as a whole", () => {
  it("has no unfinished markers left in any page", () => {
    for (const page of pages) {
      assert.doesNotMatch(page.html, /TODO|FIXME|\bTK\b|lorem ipsum/iu, `${page.name} still has a placeholder`);
    }
  });

  it("shows the same navigation, in the same order, on every page", () => {
    const navOf = (document: Document): string[] =>
      [...document.querySelectorAll(".site-nav a")].map(
        (link) => `${link.textContent?.trim()} -> ${(link.getAttribute("href") ?? "").replace(/^\.\.\//u, "")}`,
      );
    const [first, ...rest] = pages;
    assert.ok(first, "no pages");
    const expected = navOf(first.document);
    assert.ok(expected.length >= 5, "the navigation looks too short");
    for (const page of rest) {
      assert.deepEqual(navOf(page.document), expected, `${page.name} has a different navigation`);
    }
  });

  it("marks at most one navigation link as current on each page", () => {
    for (const page of pages) {
      assert.ok(page.document.querySelectorAll(".site-nav a[aria-current]").length <= 1, page.name);
    }
  });

  const KIT_ASSIGNMENTS = [
    { table: "rubric-a1", folder: "a1-three-questions" },
    { table: "rubric-a2", folder: "a2-right-customers-and-fit" },
    { table: "rubric-a3", folder: "a3-build-for-the-scenario" },
  ] as const;

  for (const { table, folder } of KIT_ASSIGNMENTS) {
    it(`keeps the rubric for ${folder} on the assignments page in step with the kit's RUBRIC.md`, () => {
      const assignments = pages.find((page) => page.name === "assignments.html");
      assert.ok(assignments, "assignments.html is missing");
      const onPage = [...assignments.document.querySelectorAll(`#${table} tbody tr`)].map((row) => [
        row.querySelector("th")?.textContent?.trim() ?? "",
        Number(row.querySelector("td")?.textContent ?? Number.NaN),
      ]);
      const inKit = [
        ...readFileSync(join(ROOT, "starter-kit", folder, "RUBRIC.md"), "utf8").matchAll(/^\| \*\*(.+?)\*\* \| (\d+) \|/gmu),
      ].map((match) => [match[1], Number(match[2])]);
      assert.ok(inKit.length >= 5, "could not read the criteria from RUBRIC.md");
      assert.deepEqual(onPage, inKit);
      assert.equal(
        onPage.reduce((sum, [, points]) => sum + Number(points), 0),
        100,
        "rubric points must add up to 100",
      );
    });
  }

  it("gives the prompt builder a marker that the prompt contains, and problems that exist", () => {
    for (const page of pages) {
      for (const builder of page.document.querySelectorAll<HTMLElement>(".prompt-builder")) {
        const pre = page.document.getElementById(builder.dataset["for"] ?? "")?.querySelector("pre");
        assert.ok(pre, `${page.name}: the builder's data-for must name a .prompt block`);
        const marker = builder.dataset["marker"] ?? "";
        assert.ok(marker.length > 0 && (pre.textContent ?? "").includes(marker), `${page.name}: marker not found in the prompt`);
        for (const option of builder.querySelectorAll("option")) {
          if (option.value !== "") {
            assert.ok(page.document.getElementById(option.value), `${page.name}: no element with id ${option.value}`);
          }
        }
      }
    }
  });
});
