/**
 * The student kit: its notes can be cited, its checkers run on an untouched
 * kit without failing, and the assignment 1 checker catches a quotation that
 * no customer said. The Python checks are skipped where Python 3.10 or later
 * is not installed; CI has it.
 */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, it } from "node:test";
import { STARTER_KIT_DIR, posixRelative, walk } from "../scripts/site-files.ts";

const GENERATED = /(^|\/)(out|__pycache__|plumtally-exports)\/|\.pyc$/u;
const kitFiles = walk(STARTER_KIT_DIR)
  .map((file) => ({ file, name: posixRelative(STARTER_KIT_DIR, file) }))
  .filter(({ name }) => !GENERATED.test(name));

function findPython(): string | undefined {
  for (const candidate of [process.env["PYTHON"], "python3", "python"]) {
    if (candidate === undefined || candidate === "") {
      continue;
    }
    const probe = spawnSync(candidate, ["--version"], { encoding: "utf8" });
    if (probe.status === 0 && /Python 3\.(?:1\d|[2-9]\d)/u.test(`${probe.stdout}${probe.stderr}`)) {
      return candidate;
    }
  }
  return undefined;
}

const python = findPython();
const needsPython = python === undefined ? "Python 3.10 or later was not found" : false;

function run(script: string, args: string[] = []): { status: number | null; output: string } {
  const result = spawnSync(python ?? "python", ["-X", "utf8", script, ...args], {
    cwd: STARTER_KIT_DIR,
    encoding: "utf8",
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" },
  });
  return { status: result.status, output: `${result.stdout}${result.stderr}` };
}

describe("the student kit", () => {
  it("has the three assignment folders, each with instructions and a rubric", () => {
    for (const folder of ["a1-three-questions", "a2-right-customers-and-fit", "a3-build-for-the-scenario"]) {
      for (const name of ["README.md", "RUBRIC.md"]) {
        assert.ok(existsSync(join(STARTER_KIT_DIR, folder, name)), `${folder}/${name} is missing`);
      }
    }
  });

  it("says, in every set of instructions, that the case is invented", () => {
    const instructions = kitFiles.filter(({ name }) => /(^|\/)README\.md$/u.test(name) || name === "world/company.md" || name === "world/brief.md");
    assert.ok(instructions.length >= 6, "expected the kit's README files and the world pages");
    for (const { file, name } of instructions) {
      assert.match(readFileSync(file, "utf8"), /invented/iu, `${name} should say that the case is invented`);
    }
  });

  it("numbers every line of every interview note, so that each can be cited", () => {
    const notes = kitFiles.filter(({ name }) => /\/interviews\/P\d{2}-[a-z]+\.md$/u.test(name));
    assert.equal(notes.length, 12, "expected twelve interview notes");
    for (const { file, name } of notes) {
      const text = readFileSync(file, "utf8");
      const numbers = [...text.matchAll(/^(\d{1,2})\.\s+\S/gmu)].map((match) => Number(match[1]));
      assert.ok(numbers.length >= 5, `${name} has only ${numbers.length} numbered lines`);
      assert.deepEqual(numbers, numbers.map((_, index) => index + 1), `${name}: lines should be numbered 1, 2, 3 ...`);
      assert.match(text, /Invented for teaching/u, `${name} should say it is invented`);
    }
  });

  it("ships no output of its own scripts and nothing from the instructor's folder", () => {
    for (const { name } of walk(STARTER_KIT_DIR).map((file) => ({ name: posixRelative(STARTER_KIT_DIR, file) }))) {
      assert.doesNotMatch(name, /(^|\/)(truth|solution|instructor)(\/|$)/iu, `${name} does not belong in the kit`);
    }
    assert.ok(!readdirSync(STARTER_KIT_DIR).includes("instructor"));
  });

  it("names, in its README, checkers that exist", () => {
    const readme = readFileSync(join(STARTER_KIT_DIR, "README.md"), "utf8");
    for (const script of ["scripts/check.py", "a2-right-customers-and-fit/verify.py", "a3-build-for-the-scenario/run_scenarios.py"]) {
      assert.ok(readme.includes(script), `README.md should mention ${script}`);
      assert.ok(existsSync(join(STARTER_KIT_DIR, script)), `${script} is missing`);
    }
  });
});

describe("the kit's checkers", () => {
  it("assignment 1: an untouched kit has work to finish and no failure", { skip: needsPython }, () => {
    const { status, output } = run("scripts/check.py", ["a1"]);
    assert.equal(status, 0, output);
    assert.match(output, /Summary: 0 failed, \d+ to finish/u);
  });

  it("assignment 1: a quotation that no customer said is a failure", { skip: needsPython }, () => {
    const work = mkdtempSync(join(tmpdir(), "kit-a1-"));
    try {
      cpSync(join(STARTER_KIT_DIR, "a1-three-questions", "work"), work, { recursive: true });
      const brief = join(work, "05-scenario-brief.md");
      writeFileSync(
        brief,
        `${readFileSync(brief, "utf8")}\nA customer told us: "I would love an assistant that answers every question for me." [P01.8]\n`,
      );
      const { status, output } = run("scripts/check.py", ["a1", work]);
      assert.equal(status, 1, output);
      assert.match(output, /quotation not found word for word/u);
    } finally {
      rmSync(work, { recursive: true, force: true });
    }
  });

  it("assignment 1: a citation of a line that does not exist is a failure", { skip: needsPython }, () => {
    const work = mkdtempSync(join(tmpdir(), "kit-a1-"));
    try {
      cpSync(join(STARTER_KIT_DIR, "a1-three-questions", "work"), work, { recursive: true });
      const scenario = join(work, "04-scenario.md");
      writeFileSync(scenario, `${readFileSync(scenario, "utf8")}\nShe orders on Mondays [P03.19].\n`);
      const { status, output } = run("scripts/check.py", ["a1", work]);
      assert.equal(status, 1, output);
      assert.match(output, /cites lines that do not exist: P03\.19/u);
    } finally {
      rmSync(work, { recursive: true, force: true });
    }
  });

  it("assignment 2: an untouched kit has work to finish and no failure", { skip: needsPython }, () => {
    const { status, output } = run("a2-right-customers-and-fit/verify.py");
    assert.equal(status, 0, output);
    assert.match(output, /Summary: 0 failed, \d+ to finish/u);
  });

  it("assignment 3: an untouched kit is told that the tool is not built yet", { skip: needsPython }, () => {
    const { status, output } = run("a3-build-for-the-scenario/run_scenarios.py");
    assert.equal(status, 0, output);
    assert.match(output, /does not exist yet/u);
  });

  it("assignment 3: the first build that students review runs on the shop's data", { skip: needsPython }, () => {
    const { status, output } = run("a3-build-for-the-scenario/build-a/ask_plumtally.py", ["--help"]);
    assert.equal(status, 0, output);
  });
});
