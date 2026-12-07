#!/usr/bin/env python3
"""Evidence-trail checker for the scenario design kit.

    python scripts/check.py a1            check assignment 1's work files
    python scripts/check.py cite FILE...  check citations and quotations in any files

It checks form, not judgement: that every customer claim points at a real
interview line, that quoted words are in the notes word for word, and that
each work file has what the assignment asks for. It cannot tell whether your
persona is the right one. That is what the rubric and your instructor are for.

[OK] done   [MORE] not finished yet   [FAIL] wrong: fix it   [WARN] worth a look

Needs Python 3.10 or later and nothing else.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
A1 = KIT / "a1-three-questions" / "work"
INTERVIEW_DIRS = [KIT / "world" / "interviews", KIT / "a2-right-customers-and-fit" / "interviews"]
WORLD_TEXT = [KIT / "world" / "company.md", KIT / "world" / "brief.md"]

PLACEHOLDER = "____"
A1_PEOPLE = [f"P{n:02d}" for n in range(1, 9)]
KINDS = {"aspirational", "tactical", "implementation-specific"}
CITE = re.compile(r"\[(P\d{2}\.\d{1,2}(?:\s*[,;]\s*P\d{2}\.\d{1,2})*)\]")
ONE_ID = re.compile(r"P\d{2}\.\d{1,2}")
QUOTE = re.compile(r"[\"“]([^\"“”\n]{12,})[\"”]")
MIN_QUOTE_WORDS = 5


# ---------------------------------------------------------------- evidence

def load_interviews() -> tuple[dict[str, str], dict[str, str]]:
    """Return ({'P01.3': line text}, {'P01': 'Rosa'})."""
    lines: dict[str, str] = {}
    names: dict[str, str] = {}
    for folder in INTERVIEW_DIRS:
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("P[0-9][0-9]-*.md")):
            code = path.name[:3]
            text = path.read_text(encoding="utf-8")
            head = re.match(r"#\s*P\d{2}\s*[·\-]\s*([^·\-\n]+)", text)
            if head:
                names[code] = head.group(1).strip()
            for match in re.finditer(r"^(\d{1,2})\.\s+(.+)$", text, re.M):
                lines[f"{code}.{int(match.group(1))}"] = match.group(2).strip()
    return lines, names


def normalise(text: str) -> str:
    text = text.lower()
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("—", "-"), ("–", "-")):
        text = text.replace(a, b)
    return re.sub(r"[^a-z0-9$%']+", " ", text).strip()


def corpus(lines: dict[str, str]) -> str:
    parts = list(lines.values())
    for path in WORLD_TEXT:
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8"))
    return normalise(" \n ".join(parts))


def cited_ids(text: str) -> list[str]:
    found: list[str] = []
    for group in CITE.findall(text):
        found.extend(ONE_ID.findall(group))
    return found


# ---------------------------------------------------------------- markdown helpers

def strip_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def sections(text: str) -> dict[str, str]:
    """Split on '## ' headings. Key is the heading in lower case."""
    out: dict[str, str] = {}
    current = ""
    buffer: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            out[current] = "\n".join(buffer)
            current = line[3:].strip().lower()
            buffer = []
        else:
            buffer.append(line)
    out[current] = "\n".join(buffer)
    return out


def find_section(parts: dict[str, str], *needles: str) -> str | None:
    for heading, body in parts.items():
        if all(needle in heading for needle in needles):
            return body
    return None


def table_rows(text: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells if cell):
            continue
        rows.append(cells)
    return rows[1:] if rows else rows          # drop the header row


def filled(cell: str) -> bool:
    return cell.strip() != "" and PLACEHOLDER not in cell


def words(text: str) -> int:
    text = CITE.sub("", strip_comments(text))
    return len(re.findall(r"[A-Za-z0-9$%'’-]+", text))


# ---------------------------------------------------------------- reporting

class Report:
    def __init__(self) -> None:
        self.counts = {"OK": 0, "MORE": 0, "FAIL": 0, "WARN": 0}

    def head(self, title: str) -> None:
        print(f"\n{title}")

    def add(self, level: str, message: str) -> None:
        self.counts[level] += 1
        print(f"  [{level}]".ljust(9) + message)

    def ok(self, message: str) -> None:
        self.add("OK", message)

    def more(self, message: str) -> None:
        self.add("MORE", message)

    def fail(self, message: str) -> None:
        self.add("FAIL", message)

    def warn(self, message: str) -> None:
        self.add("WARN", message)


def check_trail(text: str, lines: dict[str, str], haystack: str, report: Report, at_least: int = 0,
                people: int = 0) -> list[str]:
    """Citations must exist; long quotations must be in the notes word for word."""
    text = strip_comments(text)
    ids = cited_ids(text)
    missing = sorted({i for i in ids if i not in lines})
    if missing:
        report.fail("cites lines that do not exist: " + ", ".join(missing))
    elif ids:
        report.ok(f"{len(ids)} citations, all found in the notes")
    if at_least and len(set(ids) - set(missing)) < at_least:
        report.more(f"cite at least {at_least} different interview lines (found {len(set(ids) - set(missing))})")
    distinct_people = {i[:3] for i in ids if i in lines}
    if people and len(distinct_people) < people:
        report.more(f"draw on at least {people} different people (found {len(distinct_people)})")
    bad = []
    for quoted in QUOTE.findall(text):
        if len(quoted.split()) >= MIN_QUOTE_WORDS and normalise(quoted) not in haystack:
            bad.append(quoted)
    for quoted in bad:
        report.fail(f'quotation not found word for word in the notes: "{quoted[:70]}"')
    return ids


def placeholders(text: str, report: Report) -> bool:
    count = strip_comments(text).count(PLACEHOLDER)
    if count:
        report.more(f"{count} blank(s) (____) still to fill")
    return count == 0


# ---------------------------------------------------------------- assignment 1

def a1_first_guess(text: str, report: Report, *_: object) -> None:
    if placeholders(text, report):
        report.ok("written before the interviews")


def a1_segments(text: str, report: Report, lines: dict[str, str], haystack: str, names: dict[str, str]) -> None:
    placeholders(text, report)
    parts = sections(strip_comments(text))
    ranges = [row for row in table_rows(find_section(parts, "ranges") or "") if len(row) >= 3 and filled(row[1]) and filled(row[2])]
    if len(ranges) >= 2:
        report.ok(f"{len(ranges)} ranges of behaviour")
    else:
        report.more("name at least two ranges of behaviour, each with two ends")

    placed = {row[0][:3]: row for row in table_rows(find_section(parts, "where each person") or "") if row and row[0][:3] in A1_PEOPLE}
    missing = [p for p in A1_PEOPLE if p not in placed or not all(filled(c) for c in placed[p][1:])]
    own_line = [p for p in A1_PEOPLE if p in placed and not any(i.startswith(p + ".") for i in cited_ids(" ".join(placed[p])))]
    if missing:
        report.more("not yet placed on every range: " + ", ".join(missing))
    elif own_line:
        report.fail("placed without a line of their own as evidence: " + ", ".join(own_line))
    else:
        report.ok("all eight people placed, each with a line of their own")

    seg_rows = [row for row in table_rows(find_section(parts, "segments") or "") if len(row) >= 4 and filled(row[0])]
    if len(seg_rows) < 2:
        report.more("describe at least two segments")
    else:
        membership: dict[str, int] = {p: 0 for p in A1_PEOPLE}
        for row in seg_rows:
            for person in set(re.findall(r"P\d{2}", row[1])):
                if person in membership:
                    membership[person] += 1
        nowhere = [p for p, n in membership.items() if n == 0]
        twice = [p for p, n in membership.items() if n > 1]
        uncited = [row[0] for row in seg_rows if not cited_ids(" ".join(row))]
        if nowhere:
            report.more("in no segment yet: " + ", ".join(nowhere))
        if twice:
            report.warn("in more than one segment: " + ", ".join(twice) + " (allowed, if you say why)")
        if uncited:
            report.more("segments with no evidence cited: " + ", ".join(uncited))
        if not nowhere and not uncited:
            report.ok(f"{len(seg_rows)} segments, every person in one, each with evidence")
        labels = " ".join(row[0].lower() for row in seg_rows)
        if re.search(r"\b(starter|growth|studio)\b", labels):
            report.warn("a segment is named after a plan: is behaviour doing the work, or the label?")
    check_trail(text, lines, haystack, report)


def a1_persona(text: str, report: Report, lines: dict[str, str], haystack: str, names: dict[str, str]) -> None:
    placeholders(text, report)
    clean = strip_comments(text)
    name = re.search(r"^Name:\s*(.+)$", clean, re.M)
    if name and filled(name.group(1)):
        given = name.group(1).strip().split()[0].strip(",.").lower()
        if given in {n.lower() for n in names.values()}:
            report.fail(f'"{name.group(1).strip()}" is an interviewee. A persona is a composite: give it a new name')
        else:
            report.ok("the persona has a name of its own")
    built = re.search(r"^Built from:\s*(.+)$", clean, re.M)
    people = set(re.findall(r"P\d{2}", built.group(1))) if built else set()
    if len(people) >= 3:
        report.ok(f"built from {len(people)} people")
    else:
        report.more("build the persona from at least three interviewees (Built from: P.., P.., P..)")
    parts = sections(clean)
    persona_rows = [row for row in table_rows(find_section(parts, "the persona") or "") if len(row) >= 2]
    written = [row for row in persona_rows if filled(row[1])]
    thin = [row[0] for row in written if not cited_ids(row[1])]
    if len(written) < 5:
        report.more(f"fill in the persona table ({len(written)} of {max(len(persona_rows), 6)} lines written)")
    elif thin:
        report.more("persona lines with no evidence cited: " + ", ".join(thin))
    else:
        report.ok("every line of the persona cites evidence")
    others = [row for row in table_rows(find_section(parts, "not the primary") or "") if len(row) >= 4 and filled(row[0])]
    if others and all(cited_ids(" ".join(row)) for row in others):
        report.ok(f"{len(others)} segment(s) set aside, with reasons and evidence")
    else:
        report.more("say who is not the primary persona, why, and what must not break for them, with evidence")
    check_trail(text, lines, haystack, report, people=3)


def a1_goals(text: str, report: Report, lines: dict[str, str], haystack: str, names: dict[str, str]) -> None:
    placeholders(text, report)
    clean = strip_comments(text)
    parts = sections(clean)
    goals: dict[str, str] = {}
    problems: list[str] = []
    for row in table_rows(find_section(parts, "what you heard") or ""):
        if len(row) < 5 or not re.fullmatch(r"G\d{1,2}", row[0]) or not filled(row[1]):
            continue
        kind = row[2].strip().lower().replace(" ", "-").replace("implementation-specific", "implementation-specific")
        if kind not in KINDS:
            problems.append(f"{row[0]}: kind must be aspirational, tactical or implementation-specific")
        elif not cited_ids(row[4]):
            problems.append(f"{row[0]}: no evidence cited")
        goals[row[0]] = kind
    if len(goals) < 9:
        report.more(f"list at least nine goals (found {len(goals)})")
    else:
        report.ok(f"{len(goals)} goals listed")
    for problem in problems:
        report.more(problem)
    missing_kinds = KINDS - set(goals.values())
    if goals and missing_kinds:
        report.more("no goal of this kind yet: " + ", ".join(sorted(missing_kinds)))
    elif goals and not problems:
        report.ok("all three kinds of goal are present")
    key = re.search(r"^Key goal:\s*(G\d{1,2})", clean, re.M)
    if not key:
        report.more("name the key goal (Key goal: G..)")
    elif key.group(1) not in goals:
        report.fail(f"the key goal {key.group(1)} is not in the table")
    elif goals[key.group(1)] != "tactical":
        report.fail(f"the key goal {key.group(1)} is {goals[key.group(1)]}. Design for a tactical goal: a result, "
                    "not a lasting wish and not a feature")
    else:
        report.ok(f"the key goal {key.group(1)} is tactical")
    pairs = {row[0][:2]: row for row in table_rows(find_section(parts, "business objectives") or "") if row and row[0][:2] in {"O1", "O2", "O3"}}
    unpaired = [o for o in ("O1", "O2", "O3") if o not in pairs or len(pairs[o]) < 3 or not filled(pairs[o][1]) or not cited_ids(pairs[o][2])]
    if unpaired:
        report.more("pair each objective with the customer goal that produces it, with evidence: " + ", ".join(unpaired))
    else:
        report.ok("each business objective is paired with a customer goal")
    check_trail(text, lines, haystack, report)


def a1_scenario(text: str, report: Report, lines: dict[str, str], haystack: str, names: dict[str, str]) -> None:
    placeholders(text, report)
    parts = sections(strip_comments(text))
    absent = [title for title in ("who", "goal", "context", "trigger", "today", "done")
              if not (find_section(parts, title) or "").replace(PLACEHOLDER, "").strip(" \n.0123456789")]
    if absent:
        report.more("sections still empty: " + ", ".join(absent))
    else:
        report.ok("who, goal, context, trigger, today's path and done are all there")
    today = find_section(parts, "today") or ""
    steps = [s for s in re.findall(r"^\s*\d+\.\s+(.+)$", today, re.M) if filled(s)]
    if len(steps) < 4:
        report.more(f"today's path needs at least four numbered steps (found {len(steps)})")
    elif "BREAK" not in today:
        report.more("mark with BREAK the step where today's path fails, and say why")
    else:
        report.ok(f"today's path has {len(steps)} steps and marks where it breaks")
    done = (find_section(parts, "done") or "").strip()
    if done and PLACEHOLDER not in done and words(done) > 60:
        report.warn(f"'Done' runs to {words(done)} words. Keep it to something you could check at a glance")
    check_trail(text, lines, haystack, report, at_least=3)


def a1_brief(text: str, report: Report, lines: dict[str, str], haystack: str, names: dict[str, str]) -> None:
    placeholders(text, report)
    clean = strip_comments(text)
    body = "\n".join(line for line in clean.splitlines() if not line.startswith("#") and not line.strip().startswith("*"))
    count = words(body)
    if count > 450:
        report.fail(f"{count} words. The brief is one page: at most 450")
    elif count >= 150:
        report.ok(f"{count} words: one page")
    else:
        report.more(f"{count} words so far")
    parts = sections(clean)
    unknown = find_section(parts, "do not know") or ""
    items = [item for item in re.findall(r"^\s*[-*]\s+(.+)$", unknown, re.M) if filled(item)]
    if len(items) >= 3:
        report.ok(f"{len(items)} things we do not know yet")
    else:
        report.more("list three things you do not know yet, each with a way to find out")
    why = find_section(parts, "business") or ""
    if re.search(r"\bO[123]\b", why):
        report.ok("ties the scenario to a business objective")
    else:
        report.more("say which business objective (O1, O2 or O3) this serves, and how")
    if not (find_section(parts, "first guess") or "").strip() or PLACEHOLDER in (find_section(parts, "first guess") or ""):
        report.more("say what changed from your first guess")
    check_trail(text, lines, haystack, report, at_least=5, people=3)


A1_FILES = [
    ("00-first-guess.md", a1_first_guess),
    ("01-segments.md", a1_segments),
    ("02-persona.md", a1_persona),
    ("03-goals.md", a1_goals),
    ("04-scenario.md", a1_scenario),
    ("05-scenario-brief.md", a1_brief),
]


def run_a1(folder: Path) -> int:
    lines, names = load_interviews()
    haystack = corpus(lines)
    report = Report()
    print("Assignment 1: three questions, answered from evidence")
    print(f"Checking {folder}")
    if not lines:
        print("  [FAIL]  no interview notes found: run this from inside the kit folder")
        return 1
    for name, check in A1_FILES:
        report.head(f"work/{name}")
        path = folder / name
        if not path.is_file():
            report.more("file not found")
            continue
        check(path.read_text(encoding="utf-8"), report, lines, haystack, names)
    return summary(report)


def run_cite(paths: list[str]) -> int:
    lines, _ = load_interviews()
    haystack = corpus(lines)
    report = Report()
    for name in paths:
        report.head(name)
        path = Path(name)
        if not path.is_file():
            report.fail("file not found")
            continue
        text = path.read_text(encoding="utf-8")
        if not check_trail(text, lines, haystack, report):
            report.warn("no interview lines cited")
    return summary(report)


def summary(report: Report) -> int:
    c = report.counts
    print(f"\nSummary: {c['FAIL']} failed, {c['MORE']} to finish, {c['WARN']} to look at, {c['OK']} ok")
    if c["FAIL"]:
        print("A failure is never fixed by inventing evidence. Find the line, or make a smaller claim.")
    return 1 if c["FAIL"] else 0


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) >= 2 and argv[1] == "a1":
        return run_a1(Path(argv[2]) if len(argv) > 2 else A1)
    if len(argv) >= 3 and argv[1] == "cite":
        return run_cite(argv[2:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
