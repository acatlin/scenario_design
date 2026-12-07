#!/usr/bin/env python3
"""Checker for assignment 2: which customers, and how well does it fit today?

    python a2-right-customers-and-fit/verify.py               check your work/ folder
    python a2-right-customers-and-fit/verify.py WORK_FOLDER   check another work folder
    python a2-right-customers-and-fit/verify.py --log FILE    read another AI log

It checks consistency, not judgement:
  * work/out/segments.csv gives every account exactly one segment;
  * the numbers in work/out/numbers.json are what the data give with your segments;
  * work/out/ticket-tags.csv names real tickets and covers your target segment's tickets;
  * every [P03.2], [T0123] and [N:key] cited in your write-ups exists, and every
    quotation of five words or more is word for word in the interviews or tickets.
It also prints the numbers and what surveyed visitors said they came for three ways:
by your segments, by plan and by size band (three equal groups by orders a month).

It has no answer key and cannot tell whether your segments or your choice are right.
That is what the rubric and your instructor are for.

[OK] done   [MORE] not finished yet   [FAIL] wrong: fix it   [WARN] worth a look

Needs Python 3.10 or later and nothing else.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
DATA = HERE / "data"
WORK = HERE / "work"
LOG = KIT / "AI-LOG.md"
INTERVIEW_DIRS = [KIT / "world" / "interviews", HERE / "interviews"]
KIT_TEXTS = [KIT / "world" / "company.md", KIT / "world" / "brief.md", KIT / "README.md", HERE / "README.md",
             DATA / "DATA-DICTIONARY.md", KIT / "a1-three-questions" / "README.md"]

PLACEHOLDER = "____"
TEMPLATE_BLANKS = {"segment-rules.md": 26, "target-choice.md": 9, "fit-scorecard.md": 8, "recommendation.md": 6}
PLANS = ("Starter", "Growth", "Studio")
SIZE_BANDS = ("small", "medium", "large")
INTENTS = ("decide_reorder", "check_sales", "numbers_for_someone", "just_looking")
GROUP_KEYS = ("accounts", "revenue_share", "early_cancel_rate", "survey_yes_rate")
RATE_TOL = 0.005
MEDIAN_TOL = 0.05
MAX_WORDS = 550
NAME = re.compile(r"[a-z][a-z0-9_-]{0,39}")

P_CITE = re.compile(r"\[(P\d{2}\.\d{1,2}(?:\s*[,;]\s*P\d{2}\.\d{1,2})*)\]")
T_CITE = re.compile(r"\[(T\d{4}(?:\s*[,;]\s*T\d{4})*)\]")
N_CITE = re.compile(r"\[N:([^\]\s]+)\]")
LOOSE = re.compile(r"\[(?:P\d|T\d|N\s*[:=]|N\])[^\]]*\]")
MIN_QUOTE_WORDS = 5
MISSING = object()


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

    def note(self, message: str = "") -> None:
        print("    " + message if message else "")


# ---------------------------------------------------------------- reading

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(handle)]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def strip_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def normalise(text: str) -> str:
    text = text.lower()
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2014", "-"), ("\u2013", "-")):
        text = text.replace(a, b)
    return re.sub(r"[^a-z0-9$%']+", " ", text).strip()


def load_interviews() -> dict[str, str]:
    lines: dict[str, str] = {}
    for folder in INTERVIEW_DIRS:
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("P[0-9][0-9]-*.md")):
            code = path.name[:3]
            for match in re.finditer(r"^(\d{1,2})\.\s+(.+)$", read_text(path), re.M):
                lines[f"{code}.{int(match.group(1))}"] = match.group(2).strip()
    return lines


def lookup(numbers: dict, key: str):
    """A key in numbers.json: a flat key, or a dotted path into nested objects."""
    if key in numbers:
        return numbers[key]
    node = numbers
    for part in key.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return MISSING
    return node


def words(text: str) -> int:
    text = strip_comments(text)
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    text = re.sub(r"\[[^\]]*\]", "", text)
    return len(re.findall(r"[A-Za-z0-9$%'\u2019-]+", text))


# ---------------------------------------------------------------- the numbers, from the data

def early_cancel_rate(accounts: list[dict[str, str]]):
    cancels = at_risk = 0
    for a in accounts:
        start = int(a["life_month_at_start"])
        last = int(a["cancelled_life_month"]) if a["cancelled_life_month"] else None
        for month in range(start, start + 3):
            if 2 <= month <= 4 and (last is None or month <= last):
                at_risk += 1
        if last is not None and 2 <= last <= 4:
            cancels += 1
    return cancels / at_risk if at_risk else None


def yes_rate(visits: list[dict[str, str]]):
    answered = [v for v in visits if v["survey_got_it"] in ("yes", "no")]
    return (sum(v["survey_got_it"] == "yes" for v in answered) / len(answered)) if answered else None


def group_numbers(ids: list[str], data: dict) -> dict:
    rows = [data["accounts"][i] for i in ids]
    visits = [v for i in ids for v in data["visits_by"].get(i, [])]
    return {
        "accounts": len(ids),
        "revenue_share": sum(float(a["monthly_price"]) for a in rows) / data["revenue"],
        "early_cancel_rate": early_cancel_rate(rows),
        "survey_yes_rate": yes_rate(visits),
        "_answers": sum(1 for v in visits if v["survey_got_it"] in ("yes", "no")),
    }


def scenario_numbers(ids: list[str], data: dict) -> dict:
    visits = [v for i in ids for v in data["visits_by"].get(i, []) if v["started_from"] == "email"]
    inventory = [v for v in visits if v["reached_inventory"] == "1"]

    def share(column: str):
        return (sum(v[column] == "1" for v in visits) / len(visits)) if visits else None

    return {
        "visits": len(visits),
        "reached_dashboard_rate": share("reached_dashboard"),
        "reached_inventory_rate": share("reached_inventory"),
        "export_rate": share("exported"),
        "inventory_median_screens": statistics.median(int(v["screens"]) for v in inventory) if inventory else None,
        "inventory_median_minutes": statistics.median(float(v["minutes"]) for v in inventory) if inventory else None,
        "goal_yes_rate": yes_rate(visits),
    }


def pct(value) -> str:
    return "  n/a" if value is None else f"{100 * value:5.1f}%"


def show(value, kind: str) -> str:
    if value is None:
        return "null"
    if kind == "count":
        return str(int(value)) if float(value).is_integer() else str(value)
    if kind == "rate":
        return f"{value:.3f}"
    return f"{value:g}"


# ---------------------------------------------------------------- comparing numbers.json with the data

def compare(report: Report, numbers: dict, expected: list[tuple[str, object, str]]) -> None:
    matched, missing, wrong = 0, [], []
    for key, truth, kind in expected:
        yours = lookup(numbers, key)
        if yours is MISSING:
            missing.append(key)
            continue
        if truth is None:
            if yours is None:
                matched += 1
            else:
                wrong.append(f"{key}: you have {yours!r}, but the data give nothing to compute here: write null")
            continue
        if yours is None or isinstance(yours, bool) or not isinstance(yours, (int, float)):
            wrong.append(f"{key}: you have {yours!r}, the data give {show(truth, kind)}")
            continue
        tolerance = 0 if kind == "count" else (RATE_TOL if kind == "rate" else MEDIAN_TOL)
        if abs(yours - truth) <= tolerance + 1e-9:
            matched += 1
        elif kind == "rate" and yours > 1 and abs(yours / 100 - truth) <= RATE_TOL:
            wrong.append(f"{key}: {yours} looks like a percentage. Write rates as fractions ({truth:.3f}, not {100 * truth:.1f})")
        else:
            wrong.append(f"{key}: you have {show(yours, kind)}, the data give {show(truth, kind)}")
    if matched:
        report.ok(f"{matched} number(s) match the data")
    for message in wrong[:15]:
        report.fail(message)
    if len(wrong) > 15:
        report.fail(f"... and {len(wrong) - 15} more numbers that do not match")
    if missing:
        listed = ", ".join(missing[:6]) + (f" and {len(missing) - 6} more" if len(missing) > 6 else "")
        report.more(f"{len(missing)} required number(s) missing from numbers.json: {listed}")


# ---------------------------------------------------------------- markdown

def check_trail(text: str, report: Report, ctx: dict, lines: int = 0, tickets: int = 0, numbers: int = 0) -> dict:
    clean = strip_comments(text)
    p_ids = [i for group in P_CITE.findall(clean) for i in re.findall(r"P\d{2}\.\d{1,2}", group)]
    p_ids = [f"{i[:3]}.{int(i[4:])}" for i in p_ids]
    t_ids = [i for group in T_CITE.findall(clean) for i in re.findall(r"T\d{4}", group)]
    n_keys = N_CITE.findall(clean)
    bad_p = sorted({i for i in p_ids if i not in ctx["lines"]})
    bad_t = sorted({i for i in t_ids if i not in ctx["tickets"]})
    if bad_p:
        report.fail("cites interview lines that do not exist: " + ", ".join(bad_p))
    if bad_t:
        report.fail("cites tickets that do not exist: " + ", ".join(bad_t))
    bad_n: list[str] = []
    if n_keys:
        if ctx["numbers"] is None:
            report.more("cites [N:...] numbers, but numbers.json is not there yet to check them")
        else:
            bad_n = sorted({k for k in n_keys if lookup(ctx["numbers"], k) is MISSING})
            groups = sorted({k for k in n_keys if isinstance(lookup(ctx["numbers"], k), (dict, list))})
            if bad_n:
                report.fail("cites numbers that are not in numbers.json: " + ", ".join(f"[N:{k}]" for k in bad_n))
            if groups:
                report.warn("cites a group of numbers rather than one number: " + ", ".join(f"[N:{k}]" for k in groups))
    good = [m for m in LOOSE.findall(clean) if not (P_CITE.fullmatch(m) or T_CITE.fullmatch(m) or N_CITE.fullmatch(m))]
    if good:
        report.warn("looks like a citation but is not in the form [P03.2], [T0123] or [N:key]: " + ", ".join(sorted(set(good))[:5]))
    bad_quotes = []
    for quoted in quotations(clean):
        if len(quoted.split()) < MIN_QUOTE_WORDS:
            continue
        pieces = [p for p in re.split(r"\.\.\.|\u2026", quoted) if len(p.split()) >= 3] or [quoted]
        if any(normalise(piece) not in ctx["haystack"] for piece in pieces):
            bad_quotes.append(quoted)
    for quoted in bad_quotes:
        report.fail(f'quotation not found word for word in the interviews or tickets: "{quoted[:70]}"')
    found_p = {i for i in p_ids if i in ctx["lines"]}
    found_t = {i for i in t_ids if i in ctx["tickets"]}
    found_n = {k for k in n_keys if k not in bad_n}
    if (p_ids or t_ids or n_keys) and not (bad_p or bad_t or bad_n):
        report.ok(f"{len(found_p)} interview line(s), {len(found_t)} ticket(s) and {len(set(n_keys))} number(s) cited; all found")
    if lines and len(found_p) < lines:
        report.more(f"cite at least {lines} different interview lines (found {len(found_p)})")
    if tickets and len(found_t) < tickets:
        report.more(f"quote at least {tickets} tickets, with their ids (found {len(found_t)})")
    if numbers and len(found_n) < numbers:
        report.more(f"cite at least {numbers} different numbers from numbers.json as [N:key] (found {len(found_n)})")
    return {"p": found_p, "t": found_t, "n": found_n}


def quotations(text: str) -> list[str]:
    """Quoted passages, pairing quotation marks left to right within each line."""
    found: list[str] = []
    for line in text.splitlines():
        line = re.sub(r"`[^`]*`", "", line)
        found += re.findall("\u201c([^\u201c\u201d]+)\u201d", line)
        marks = [m.start() for m in re.finditer('"', line)]
        found += [line[a + 1:b] for a, b in zip(marks[0::2], marks[1::2])]
    return found


def uncited_numbers(text: str) -> list[int]:
    """Line numbers where a number appears with no [N:...] citation on the same line."""
    flagged = []
    for number, line in enumerate(strip_comments(text).splitlines(), 1):
        if line.lstrip().startswith("#") or "[N:" in line or re.fullmatch(r"[\s|:-]*", line):
            continue
        body = re.sub(r"\[[^\]]*\]", "", line)
        body = re.sub(r"^\s*(?:\d+\.|[-*])\s+", "", body)
        tokens = re.findall(r"(?<![A-Za-z0-9_.])\$?\d[\d,]*(?:\.\d+)?%?", body)
        tokens = [t for t in tokens if t.endswith("%") or "." in t or "$" in t or len(t.replace(",", "")) >= 2]
        tokens = [t for t in tokens if not re.fullmatch(r"(19|20)\d\d", t)]
        if tokens:
            flagged.append(number)
    return flagged


def open_markdown(name: str, report: Report, ctx: dict) -> str | None:
    path = ctx["work"] / name
    if not path.is_file():
        report.more("file not found: copy the template back from the kit")
        return None
    text = read_text(path)
    blanks = strip_comments(text).count(PLACEHOLDER)
    if blanks >= TEMPLATE_BLANKS[name]:
        report.more("not started: still the template")
        return None
    if blanks:
        report.more(f"{blanks} blank(s) (____) still to fill")
    return text


# ---------------------------------------------------------------- the steps

def step1(report: Report, ctx: dict) -> None:
    report.head("Step 1  work/segment-rules.md")
    text = open_markdown("segment-rules.md", report, ctx)
    if text is None:
        return
    check_trail(text, report, ctx, lines=6)
    names = [n.strip().strip("`*").lower() for n in re.findall(r"^###\s*Segment\s*\d+\s*:\s*(.+)$", strip_comments(text), re.M)]
    names = [n for n in names if n and PLACEHOLDER not in n]
    if ctx["segment_names"] and names:
        unknown = [n for n in names if n not in ctx["segment_names"]]
        if unknown:
            report.warn("segment named in Part A but not used in segments.csv: " + ", ".join(unknown) + " (fine if Part B says why)")


def step2(report: Report, ctx: dict) -> None:
    report.head("Step 2  work/out/segments.csv")
    path = ctx["work"] / "out" / "segments.csv"
    data = ctx["data"]
    if not path.is_file():
        report.more("not started: your code writes this file (README, step 2)")
    else:
        try:
            rows = read_csv(path)
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            report.fail(f"cannot read it: {error}")
            rows = None
        if rows is not None:
            check_segments(rows, report, ctx)

    report.head("Step 2  work/out/numbers.json")
    path = ctx["work"] / "out" / "numbers.json"
    if not path.is_file():
        report.more("not started: your code writes this file (README, step 2)")
    elif ctx["numbers"] is None:
        report.fail(f"not valid JSON: {ctx['numbers_error']}")
    elif not isinstance(ctx["numbers"], dict):
        report.fail("numbers.json must hold one JSON object: { ... }")
    elif ctx["segments"] is None:
        report.more("cannot be checked until segments.csv covers every account")
    else:
        expected = []
        for name, ids in sorted(ctx["groups"].items()):
            numbers = group_numbers(ids, data)
            expected += [(f"segments.{name}.{key}", numbers[key], "count" if key == "accounts" else "rate") for key in GROUP_KEYS]
        for plan in PLANS:
            ids = [i for i, a in data["accounts"].items() if a["plan"] == plan]
            numbers = group_numbers(ids, data)
            expected += [(f"plans.{plan}.{key}", numbers[key], "count" if key == "accounts" else "rate") for key in GROUP_KEYS]
        for band in SIZE_BANDS:
            ids = [i for i, b in data["band_of"].items() if b == band]
            numbers = group_numbers(ids, data)
            expected += [(f"size_bands.{band}.{key}", numbers[key], "count" if key == "accounts" else "rate") for key in GROUP_KEYS]
        compare(report, ctx["numbers"], expected)


def check_segments(rows: list[dict[str, str]], report: Report, ctx: dict) -> None:
    data = ctx["data"]
    if not rows or "account_id" not in rows[0] or "segment" not in rows[0]:
        report.fail("the header must be: account_id,segment")
        return
    seen: Counter = Counter(r["account_id"] for r in rows)
    unknown = sorted(i for i in seen if i not in data["accounts"])
    twice = sorted(i for i, n in seen.items() if n > 1)
    absent = sorted(i for i in data["accounts"] if i not in seen)
    blank = sorted(r["account_id"] for r in rows if not r["segment"])
    badname = sorted({r["segment"] for r in rows if r["segment"] and not NAME.fullmatch(r["segment"])})
    problems = False
    if unknown:
        report.fail(f"{len(unknown)} account id(s) not in accounts.csv: " + ", ".join(unknown[:5]))
        problems = True
    if twice:
        report.fail(f"{len(twice)} account(s) appear more than once: " + ", ".join(twice[:5]))
        problems = True
    if absent:
        report.fail(f"{len(absent)} account(s) have no row (use 'unclear' if your rules do not settle them): " + ", ".join(absent[:5]))
        problems = True
    if blank:
        report.fail(f"{len(blank)} row(s) with no segment: " + ", ".join(blank[:5]))
        problems = True
    if badname:
        report.fail("segment names must be lowercase letters, digits, _ or -, with no spaces: " + ", ".join(repr(n) for n in badname[:5]))
        problems = True
    if problems:
        return
    groups: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        groups[r["segment"]].append(r["account_id"])
    ctx["segments"] = {r["account_id"]: r["segment"] for r in rows}
    ctx["groups"] = dict(groups)
    ctx["segment_names"] = set(groups)
    sizes = ", ".join(f"{name} {len(ids)}" for name, ids in sorted(groups.items(), key=lambda kv: -len(kv[1])))
    report.ok(f"{len(rows)} accounts, each once: {sizes}")
    named = [n for n in groups if n != "unclear"]
    if len(named) < 2:
        report.warn("fewer than two segments besides 'unclear'")
    if any(n.lower() in {p.lower() for p in PLANS} for n in named):
        report.warn("a segment is named after a plan: is behaviour doing the work, or the label?")
    unclear = len(groups.get("unclear", []))
    if unclear > 0.15 * len(rows):
        report.warn(f"{unclear} accounts ({100 * unclear / len(rows):.0f}%) are unclear: say in Part B what they are")
    print_tables(ctx)


def print_tables(ctx: dict) -> None:
    data, groups = ctx["data"], ctx["groups"]
    plan_groups = {p: [i for i, a in data["accounts"].items() if a["plan"] == p] for p in PLANS}
    band_groups = {b: [i for i, x in data["band_of"].items() if x == b] for b in SIZE_BANDS}
    order = sorted(groups, key=lambda n: (n == "unclear", -len(groups[n])))
    splits = ([(n, groups[n]) for n in order] + [("plan " + p, plan_groups[p]) for p in PLANS]
              + [("size " + b, band_groups[b]) for b in SIZE_BANDS])
    print("\n    The numbers, recomputed from the data: your segments, then plan, then size band")
    print("    " + f"{'group':<22}{'accounts':>9}{'revenue':>9}{'early cancel':>14}{'survey yes':>12}{'answers':>9}")
    for label, ids in splits:
        g = group_numbers(ids, data)
        print("    " + f"{label[:21]:<22}{g['accounts']:>9}{pct(g['revenue_share']):>9}{pct(g['early_cancel_rate']):>14}"
              f"{pct(g['survey_yes_rate']):>12}{g['_answers']:>9}")
    print("\n    What surveyed visitors said they came for (share of each group's answers)")
    print("    " + f"{'group':<22}{'answers':>8}" + "".join(f"{i:>21}" for i in INTENTS))
    stated = [v for v in data["visits"] if v["survey_came_for"] in INTENTS]
    for label, ids in splits:
        members = set(ids)
        mine = [v["survey_came_for"] for v in stated if v["account_id"] in members]
        counts = Counter(mine)
        print("    " + f"{label[:21]:<22}{len(mine):>8}" + "".join(f"{pct(counts[i] / len(mine) if mine else None):>21}" for i in INTENTS))
    decide = [v for v in stated if v["survey_came_for"] == "decide_reorder"]
    if decide:
        segment_of, plan_of = ctx["segments"], {i: a["plan"] for i, a in data["accounts"].items()}
        by_group = Counter(segment_of[v["account_id"]] for v in decide)
        by_plan = Counter(plan_of[v["account_id"]] for v in decide)
        by_band = Counter(data["band_of"][v["account_id"]] for v in decide)
        print(f"\n    Where the {len(decide)} 'decide_reorder' answers come from:")
        print("    by your segments: " + ", ".join(f"{n} {100 * by_group[n] / len(decide):.0f}%" for n in order))
        print("    by plan:          " + ", ".join(f"{p} {100 * by_plan[p] / len(decide):.0f}%" for p in PLANS))
        print("    by size band:     " + ", ".join(f"{b} {100 * by_band[b] / len(decide):.0f}%" for b in SIZE_BANDS))
    print()


def step3(report: Report, ctx: dict) -> None:
    report.head("Step 3  work/target-choice.md")
    numbers = ctx["numbers"] if isinstance(ctx["numbers"], dict) else None
    target = numbers.get("target_segment") if numbers else None
    ctx["target"] = None
    if numbers is not None and ctx["segments"] is not None:
        if target is None:
            report.more("name your target segment in numbers.json as \"target_segment\"")
        elif not isinstance(target, str) or target not in ctx["groups"] or target == "unclear":
            report.fail(f"target_segment {target!r} is not one of the segments in segments.csv")
        else:
            ctx["target"] = target
    text = open_markdown("target-choice.md", report, ctx)
    if text is None:
        return
    check_trail(text, report, ctx, lines=3, numbers=4)
    chosen = re.search(r"^Design first for:\s*(.+)$", strip_comments(text), re.M)
    if ctx["target"] and chosen and PLACEHOLDER not in chosen.group(1) and ctx["target"] not in chosen.group(1).lower().replace(" ", "_"):
        report.warn(f"'Design first for' does not name {ctx['target']!r}, the target_segment in numbers.json")


def step4(report: Report, ctx: dict) -> None:
    report.head("Step 4  work/out/ticket-tags.csv")
    data, target = ctx["data"], ctx.get("target")
    target_ids = set(ctx["groups"][target]) if target else set()
    target_tickets = sorted(t for t, row in data["tickets"].items() if row["account_id"] in target_ids)
    tags_by_ticket: dict[str, set[str]] = defaultdict(set)
    tags_ok = False
    path = ctx["work"] / "out" / "ticket-tags.csv"
    if not path.is_file():
        report.more("not started: tag your target segment's tickets (README, step 4)")
    else:
        try:
            rows = read_csv(path)
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            report.fail(f"cannot read it: {error}")
            rows = []
        if rows and ("ticket_id" not in rows[0] or "tag" not in rows[0]):
            report.fail("the header must be: ticket_id,tag")
        elif rows:
            unknown = sorted({r["ticket_id"] for r in rows if r["ticket_id"] not in data["tickets"]})
            badtag = sorted({r["tag"] for r in rows if not NAME.fullmatch(r["tag"])})
            if unknown:
                report.fail(f"{len(unknown)} ticket id(s) not in tickets.csv: " + ", ".join(unknown[:5]))
            if badtag:
                report.fail("tags must be lowercase letters, digits, _ or -, with no spaces: " + ", ".join(repr(t) for t in badtag[:5]))
            for r in rows:
                tags_by_ticket[r["ticket_id"]].add(r["tag"])
            if not unknown and not badtag:
                tags_ok = True
                distinct = sorted({t for tags in tags_by_ticket.values() for t in tags})
                report.ok(f"{len(rows)} tag(s) on {len(tags_by_ticket)} ticket(s), {len(distinct)} different tags")
            if target:
                untagged = [t for t in target_tickets if t not in tags_by_ticket]
                if untagged:
                    report.more(f"{len(untagged)} of your target segment's {len(target_tickets)} tickets have no tag yet: " + ", ".join(untagged[:5]))
                elif tags_ok:
                    report.ok(f"all {len(target_tickets)} tickets from your target segment are tagged")
        else:
            report.more("the file is empty")

    report.head("Step 4  numbers.json: the scenario and the tickets")
    if not isinstance(ctx["numbers"], dict) or ctx["segments"] is None:
        report.more("cannot be checked until segments.csv and numbers.json are in place")
    elif not target:
        report.more("cannot be checked until numbers.json names a target_segment")
    else:
        s = scenario_numbers(sorted(target_ids), data)
        kinds = {"visits": "count", "inventory_median_screens": "median", "inventory_median_minutes": "median"}
        expected = [(f"scenario.{key}", value, kinds.get(key, "rate")) for key, value in s.items()]
        expected.append(("tickets.target_total", len(target_tickets), "count"))
        if tags_ok:
            counts = Counter(tag for t in target_tickets for tag in tags_by_ticket.get(t, ()))
            yours = lookup(ctx["numbers"], "tickets.tags")
            listed = set(yours) if isinstance(yours, dict) else set()
            for tag in sorted(set(counts) | listed):
                expected.append((f"tickets.tags.{tag}", counts.get(tag, 0), "count"))
        compare(report, ctx["numbers"], expected)
        print(f"\n    Your target segment, {target}: {len(target_ids)} accounts, {s['visits']} visits from the weekly email, "
              f"{len(target_tickets)} tickets")
        print("    email " + "100%" + " -> dashboard " + pct(s["reached_dashboard_rate"]).strip() + " -> inventory chart "
              + pct(s["reached_inventory_rate"]).strip() + " -> export " + pct(s["export_rate"]).strip() + "\n")

    report.head("Step 4  work/fit-scorecard.md")
    text = open_markdown("fit-scorecard.md", report, ctx)
    if text is not None:
        check_trail(text, report, ctx, tickets=3, numbers=5)


def step5(report: Report, ctx: dict) -> None:
    report.head("Step 5  work/recommendation.md")
    text = open_markdown("recommendation.md", report, ctx)
    if text is None:
        return
    count = words(text)
    if count > MAX_WORDS:
        report.fail(f"{count} words. One page: at most {MAX_WORDS}, not counting headings and comments")
    else:
        report.ok(f"{count} words: one page")
    check_trail(text, report, ctx, numbers=4)
    flagged = uncited_numbers(text)
    if flagged:
        report.warn("a number with no [N:...] citation on the same line: line(s) " + ", ".join(map(str, flagged[:12]))
                    + ". Cite it, or say where it comes from")


def step6(report: Report, ctx: dict) -> None:
    report.head(f"Step 6  {ctx['log'].name}")
    if not ctx["log"].is_file():
        report.more(f"not found: {ctx['log']}")
        return
    rows = []
    for line in strip_comments(read_text(ctx["log"])).splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    mine = [r for r in rows[1:] if r and r[0].upper().startswith("A2")]
    if not mine:
        report.more("no rows for assignment 2 yet: start the first column of each row with A2")
        return
    empty = [r[0] for r in mine if len(r) < 4 or not r[-1] or PLACEHOLDER in r[-1]]
    if empty:
        report.more(f"fill in the last column yourself for {len(empty)} row(s): " + "; ".join(empty[:4]))
    else:
        report.ok(f"{len(mine)} row(s) for assignment 2, the last column filled in")


# ---------------------------------------------------------------- main

def load_data() -> dict | None:
    try:
        accounts = {r["account_id"]: r for r in read_csv(DATA / "accounts.csv")}
        visits = read_csv(DATA / "sessions.csv")
        tickets = {r["ticket_id"]: r for r in read_csv(DATA / "tickets.csv")}
    except (OSError, KeyError):
        return None
    visits_by: dict[str, list[dict[str, str]]] = defaultdict(list)
    for v in visits:
        visits_by[v["account_id"]].append(v)
    # Size bands, as the README defines them: by orders a month, ties by account id, three equal groups.
    ranked = sorted(accounts.values(), key=lambda a: (float(a["median_orders_month"]), a["account_id"]))
    third = len(ranked) // 3
    band_of = {a["account_id"]: SIZE_BANDS[0] if i < third else (SIZE_BANDS[1] if i < 2 * third else SIZE_BANDS[2])
               for i, a in enumerate(ranked)}
    return {"accounts": accounts, "visits": visits, "visits_by": visits_by, "tickets": tickets, "band_of": band_of,
            "revenue": sum(float(a["monthly_price"]) for a in accounts.values())}


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Check assignment 2 for consistency.")
    parser.add_argument("work", nargs="?", default=str(WORK), help="the work folder to check (default: this assignment's work/)")
    parser.add_argument("--log", default=str(LOG), help="the AI log to read (default: AI-LOG.md in the kit's top folder)")
    args = parser.parse_args(argv)
    work = Path(args.work).resolve()

    print("Assignment 2: which customers, and how well does it fit today?")
    print(f"Checking {work}")
    data = load_data()
    lines = load_interviews()
    if data is None or not lines:
        print("  [FAIL]  the data or the interviews were not found: keep verify.py inside the kit's a2 folder")
        return 1
    print(f"Data: {len(data['accounts'])} accounts, {len(data['visits'])} visits, {len(data['tickets'])} tickets. "
          "No answer key is used: this checks consistency, not judgement.")

    texts = [row["text"] for row in data["tickets"].values()] + list(lines.values())
    for path in KIT_TEXTS + sorted((KIT / "a1-three-questions" / "work").glob("*.md")) + [work / "a1-debrief.md"]:
        if path.is_file():
            texts.append(strip_comments(read_text(path)))
    ctx = {
        "work": work, "log": Path(args.log).resolve(), "data": data, "lines": lines, "tickets": data["tickets"],
        "haystack": normalise(" \n ".join(texts)), "segments": None, "groups": {}, "segment_names": set(),
        "numbers": None, "numbers_error": "", "target": None,
    }
    numbers_path = work / "out" / "numbers.json"
    if numbers_path.is_file():
        try:
            ctx["numbers"] = json.loads(read_text(numbers_path))
        except (ValueError, OSError) as error:
            ctx["numbers_error"] = str(error)

    # Read the segment names quietly first, so that step 1 can compare them with Part A.
    path = work / "out" / "segments.csv"
    if path.is_file():
        try:
            rows = read_csv(path)
            if rows and "account_id" in rows[0] and "segment" in rows[0]:
                ctx["segment_names"] = {r["segment"] for r in rows if r["segment"]}
        except (OSError, UnicodeDecodeError, csv.Error):
            pass

    report = Report()
    step1(report, ctx)
    step2(report, ctx)
    step3(report, ctx)
    step4(report, ctx)
    step5(report, ctx)
    step6(report, ctx)

    c = report.counts
    print(f"\nSummary: {c['FAIL']} failed, {c['MORE']} to finish, {c['WARN']} to look at, {c['OK']} ok")
    if c["FAIL"]:
        print("A failure is never fixed by inventing evidence or editing a number by hand.")
        print("Fix the code or the citation, rerun it, or make a smaller claim.")
    return 1 if c["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
