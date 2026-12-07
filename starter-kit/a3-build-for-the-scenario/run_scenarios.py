#!/usr/bin/env python3
"""Scenario checks for assignment 3: run your tool against every case and report.

    python run_scenarios.py              run every case in work/cases/
    python run_scenarios.py 03           run only the cases whose file name contains 03
    python run_scenarios.py --show       also print the tool's answer screen for each case
    python run_scenarios.py --kinds      list the patches and checks a case can use
    python run_scenarios.py --work DIR   use another work folder (one that holds tool.json and cases/)

For each case file it copies the shop folder to a temporary folder, applies the
case's patches to the copy, runs your tool twice as work/tool.json says (once for
the text answer, once with --json), applies the case's checks, prints the result,
and writes work/out/results.json. The shop folder itself is never changed.

[OK] passed   [FAIL] failed   [MORE] not finished yet   [WARN] worth a look

Exit code: 0 when nothing has failed (every check passed, or the work is not finished yet:
no tool built, no cases); 1 when a check fails, the tool crashes or a case file is malformed;
2 when it cannot run at all (no work/tool.json, or no shop data).
Needs Python 3.10 or later and nothing else. The kit's data is invented for teaching.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTERVIEW_DIRS = [HERE.parent / "world" / "interviews", HERE.parent / "a2-right-customers-and-fit" / "interviews"]
MIN_CASES = 8
TIMEOUT = 30

PATCHES = {
    "set_stock": 'set the units on hand: {"patch": "set_stock", "product": "LAV", "units": 40}; "product": "all" sets every product',
    "remove_stock_row": 'delete a product\'s row from stock.csv: {"patch": "remove_stock_row", "product": "LAV"}',
    "set_money": 'set fields in money.json: {"patch": "set_money", "in_account": 460}',
    "add_bill": 'add a bill due this week: {"patch": "add_bill", "what": "Van repair", "amount": 40}',
    "drop_history": 'keep only the last N weeks of a product\'s orders: {"patch": "drop_history", "product": "OAT", "keep_weeks": 2}',
    "multiply_last_week": 'multiply a product\'s sales in the last 7 days: {"patch": "multiply_last_week", "product": "CHA", "factor": 3}',
    "set_product": 'change one field in products.csv: {"patch": "set_product", "product": "WIN", "field": "min_order_units", "value": 72}',
}

CHECKS = {
    "reorder_includes": 'these products are in the reorder list: "products": [...]',
    "reorder_excludes": 'these products are not in the reorder list: "products": [...]',
    "reorder_exactly": 'the reorder list is exactly these products, in any order: "products": [...]',
    "wait_includes": 'these products are listed as waiting: "products": [...]',
    "wait_excludes": 'these products are not listed as waiting: "products": [...]',
    "wait_exactly": 'the waiting list is exactly these products ([] for none): "products": [...]',
    "unsure_includes": 'these products are marked unsure: "products": [...]',
    "unsure_excludes": 'these products are not marked unsure: "products": [...]',
    "unsure_exactly": 'the unsure list is exactly these products ([] for none): "products": [...]',
    "units": 'the reorder list has this many units of one product: "product": "LAV", "value": 156',
    "total_cost": 'total_cost is within a tolerance of a value: "value": 668.40, "tolerance": 0.01',
    "money_available": 'money_available is within a tolerance of a value: "value": 705.00, "tolerance": 0.01',
    "affordable": 'affordable is true or false: "value": true',
    "declined": 'the tool turned the request away (true) or answered it (false): "value": true',
    "text_includes": 'the text answer contains every word given (any case): "words": [...]; add "same_line": true '
                     'to need them on one line, "within_lines": 4 to need them in the first 4 lines',
    "text_excludes": 'the text answer contains none of these words (any case): "words": [...]; "within_lines" works here too',
    "max_lines": 'the text answer has at most this many lines: "value": 16',
    "max_line_length": 'no line of the text answer is longer than this: "value": 40',
    "first_line_decision": 'the first line contains at least one of these words: "any_of": ["order", "nothing"]',
}
JSON_CHECKS = {k for k in CHECKS if not k.startswith(("text_", "max_", "first_"))}


# ---------------------------------------------------------------- small helpers

class Report:
    def __init__(self) -> None:
        self.counts = {"OK": 0, "FAIL": 0, "MORE": 0, "WARN": 0}
        self.warnings: list[str] = []

    def line(self, level: str, message: str, indent: int = 2) -> None:
        self.counts[level] += 1
        if level == "WARN":
            self.warnings.append(message)
        print(" " * indent + f"[{level}]".ljust(7) + message)


def fold(text: object) -> str:
    return str(text).strip().casefold()


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def write_csv(path: Path, header: list[str], rows: list[dict[str, str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def known_lines() -> set[str] | None:
    """Interview line ids such as P03.2, or None if the notes are not next to this kit."""
    found: set[str] = set()
    for folder in INTERVIEW_DIRS:
        for path in sorted(folder.glob("P[0-9][0-9]-*.md")) if folder.is_dir() else []:
            for match in re.finditer(r"^(\d{1,2})\.\s", path.read_text(encoding="utf-8"), re.M):
                found.add(f"{path.name[:3]}.{int(match.group(1))}")
    return found or None


# ---------------------------------------------------------------- the shop copy and the patches

class CaseError(Exception):
    """A problem with a case file rather than with the tool."""


class Shop:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        _, self.products = read_csv(folder / "products.csv")

    def find(self, ref: object) -> dict[str, str] | None:
        for row in self.products:
            if fold(ref) in (fold(row.get("id", "")), fold(row.get("name", ""))):
                return row
        return None

    def need(self, ref: object, where: str) -> dict[str, str]:
        row = self.find(ref)
        if row is None:
            raise CaseError(f"{where}: product {ref!r} is not in products.csv (use its id or its name)")
        return row

    def label(self, row: dict[str, str]) -> str:
        return row.get("name") or row.get("id") or "?"


def last_order_day(rows: list[dict[str, str]]) -> date:
    return max(date.fromisoformat(r["date"]) for r in rows)


def apply_patch(shop: Shop, patch: dict, number: int) -> None:
    kind = patch.get("patch")
    where = f"patch {number} ({kind})"
    if kind not in PATCHES:
        raise CaseError(f"patch {number}: unknown patch {kind!r}. Run with --kinds to see the list")
    folder = shop.folder
    if kind in ("set_stock", "remove_stock_row"):
        header, rows = read_csv(folder / "stock.csv")
        if kind == "set_stock":
            if "units" not in patch:
                raise CaseError(f"{where}: needs \"units\"")
            targets = shop.products if fold(patch.get("product")) == "all" else [shop.need(patch.get("product"), where)]
            for product in targets:
                hits = [r for r in rows if r.get("product_id") == product["id"]]
                for r in hits:
                    r["on_hand"] = str(patch["units"])
                if not hits:
                    rows.append({"product_id": product["id"], "on_hand": str(patch["units"])})
        else:
            product = shop.need(patch.get("product"), where)
            kept = [r for r in rows if r.get("product_id") != product["id"]]
            if len(kept) == len(rows):
                raise CaseError(f"{where}: stock.csv has no row for {shop.label(product)}")
            rows = kept
        write_csv(folder / "stock.csv", header, rows)
    elif kind in ("set_money", "add_bill"):
        money = json.loads((folder / "money.json").read_text(encoding="utf-8-sig"))
        if kind == "set_money":
            fields = {k: v for k, v in patch.items() if k != "patch"}
            unknown = [k for k in fields if k not in money]
            if unknown or not fields:
                raise CaseError(f"{where}: money.json has no field {', '.join(unknown) or '(none given)'}; "
                                f"it has {', '.join(money)}")
            money.update(fields)
        else:
            if not isinstance(patch.get("amount"), (int, float)):
                raise CaseError(f"{where}: needs a number for \"amount\"")
            bill = {"what": patch.get("what", "Extra bill"), "amount": patch["amount"],
                    "due": patch.get("due", money.get("as_of", ""))}
            money.setdefault("bills_due_this_week", []).append(bill)
        (folder / "money.json").write_text(json.dumps(money, indent=2) + "\n", encoding="utf-8")
    elif kind in ("drop_history", "multiply_last_week"):
        product = shop.need(patch.get("product"), where)
        header, rows = read_csv(folder / "orders.csv")
        end = last_order_day(rows)
        if kind == "drop_history":
            weeks = patch.get("keep_weeks")
            if not isinstance(weeks, int) or weeks < 0:
                raise CaseError(f"{where}: needs a whole number for \"keep_weeks\"")
            first = end - timedelta(days=7 * weeks - 1)
            rows = [r for r in rows if r["product_id"] != product["id"] or date.fromisoformat(r["date"]) >= first]
        else:
            factor = patch.get("factor")
            if not isinstance(factor, (int, float)) or factor < 0:
                raise CaseError(f"{where}: needs a number for \"factor\"")
            first = end - timedelta(days=6)
            for r in rows:
                if r["product_id"] == product["id"] and date.fromisoformat(r["date"]) >= first:
                    r["units"] = str(int(int(r["units"]) * factor + 0.5))
        write_csv(folder / "orders.csv", header, rows)
    elif kind == "set_product":
        product = shop.need(patch.get("product"), where)
        header, rows = read_csv(folder / "products.csv")
        field = patch.get("field")
        if field not in header or "value" not in patch:
            raise CaseError(f"{where}: needs \"field\" (one of {', '.join(header)}) and \"value\"")
        for r in rows:
            if r["id"] == product["id"]:
                r[field] = str(patch["value"])
        write_csv(folder / "products.csv", header, rows)
        shop.products = rows


# ---------------------------------------------------------------- running the tool

class Run:
    def __init__(self, stdout: str = "", stderr: str = "", code: int | None = None, problem: str = "") -> None:
        self.stdout, self.stderr, self.code, self.problem = stdout, stderr, code, problem


def run_tool(command: list[str], work: Path, shop: Path, ask: str | None, as_json: bool, timeout: int) -> Run:
    args = command + ["--shop", str(shop)] + (["--json"] if as_json else []) + (["--ask", ask] if ask else [])
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        done = subprocess.run(args, cwd=work, capture_output=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return Run(problem=f"the tool did not finish within {timeout} second{'' if timeout == 1 else 's'}")
    except OSError as error:
        return Run(problem=f"the tool could not be started: {error}")
    out = done.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    err = done.stderr.decode("utf-8", errors="replace").replace("\r\n", "\n")
    run = Run(out, err, done.returncode)
    if done.returncode != 0:
        lines = [line.strip() for line in err.splitlines() if line.strip()]
        last = lines[-1] if lines else "nothing on the error stream"
        frame = next((re.match(r'File "(.+?)", line (\d+)', line) for line in reversed(lines)
                      if line.startswith("File ")), None)
        where = f" (at {Path(frame.group(1)).name}, line {frame.group(2)})" if frame else ""
        run.problem = f"the tool stopped with an error (exit code {done.returncode}): {last}{where}"
    return run


# ---------------------------------------------------------------- the checks

def names_in(items: object) -> list[list[str]] | None:
    """Each item of a JSON list as the strings that could name a product."""
    if not isinstance(items, list):
        return None
    out = []
    for item in items:
        if isinstance(item, dict):
            out.append([str(item[k]) for k in ("product", "id", "name") if item.get(k) is not None])
        else:
            out.append([str(item)])
    return out


def matches(shop: Shop, product: dict[str, str], item: list[str]) -> bool:
    wanted = {fold(product.get("id", "")), fold(product.get("name", ""))}
    return any(fold(name) in wanted for name in item)


def check_one(check: dict, shop: Shop, text: Run, data: dict, json_problem: str) -> tuple[bool, str]:
    kind = check.get("check")
    if kind not in CHECKS:
        raise CaseError(f"unknown check {kind!r}. Run with --kinds to see the list")
    if kind in JSON_CHECKS and json_problem:
        return False, "not checked: the JSON run failed (see above)"
    if kind not in JSON_CHECKS and text.problem:
        return False, "not checked: the text run failed (see above)"
    lines = text.stdout.rstrip().split("\n") if text.stdout.strip() else []

    if kind.split("_")[0] in ("reorder", "wait", "unsure") and kind.endswith(("_includes", "_excludes", "_exactly")):
        field, how = kind.rsplit("_", 1)
        refs = check.get("products")
        if not isinstance(refs, list):
            raise CaseError(f"{kind} needs a \"products\" list")
        products = [shop.need(ref, kind) for ref in refs]
        items = names_in(data.get(field))
        if items is None:
            return False, f"the JSON has no {field!r} list"
        present = [p for p in products if any(matches(shop, p, item) for item in items)]
        absent = [p for p in products if p not in present]
        listed = ", ".join(" / ".join(item) for item in items) or "nothing"
        if how == "includes":
            if absent:
                return False, f"not in {field}: {', '.join(map(shop.label, absent))} ({field} has: {listed})"
            return True, f"in {field}: {', '.join(map(shop.label, products)) or 'nothing asked'}"
        if how == "excludes":
            if present:
                return False, f"should not be in {field}: {', '.join(map(shop.label, present))}"
            return True, f"not in {field}: {', '.join(map(shop.label, products))}"
        extra = [" / ".join(item) for item in items if not any(matches(shop, p, item) for p in products)]
        if absent or extra:
            problems = ([f"missing {', '.join(map(shop.label, absent))}"] if absent else []) + \
                       ([f"not expected {', '.join(extra)}"] if extra else [])
            return False, f"{field} is not exactly as expected: " + "; ".join(problems)
        return True, f"{field} is exactly: {', '.join(map(shop.label, products)) or 'nothing'}"

    if kind == "units":
        product = shop.need(check.get("product"), kind)
        if not isinstance(check.get("value"), (int, float)):
            raise CaseError("units needs a number for \"value\"")
        items = data.get("reorder") if isinstance(data.get("reorder"), list) else None
        if items is None:
            return False, "the JSON has no 'reorder' list"
        for item in items:
            if isinstance(item, dict) and matches(shop, product, names_in([item])[0]):
                got = item.get("units")
                ok = isinstance(got, (int, float)) and got == check.get("value")
                return ok, f"{shop.label(product)}: {got} units" + ("" if ok else f"; expected {check.get('value')}")
        return False, f"{shop.label(product)} is not in the reorder list"

    if kind in ("total_cost", "money_available"):
        got, want, tol = data.get(kind), check.get("value"), check.get("tolerance", 0.01)
        if not isinstance(want, (int, float)):
            raise CaseError(f"{kind} needs a number for \"value\"")
        if not isinstance(got, (int, float)) or isinstance(got, bool):
            return False, f"the JSON's {kind} is {got!r}, not a number"
        ok = abs(got - want) <= tol
        return ok, f"{kind} {got:.2f}" + ("" if ok else f"; expected {want:.2f} (give or take {tol})")

    if kind in ("affordable", "declined"):
        want = check.get("value")
        got = data.get(kind, False if kind == "declined" else None)
        if not isinstance(want, bool):
            raise CaseError(f"{kind} needs true or false for \"value\"")
        if not isinstance(got, bool):
            return False, f"the JSON's {kind} is {got!r}, not true or false"
        return got == want, f"{kind} is {str(got).lower()}" + ("" if got == want else f"; expected {str(want).lower()}")

    if kind in ("text_includes", "text_excludes"):
        words = check.get("words")
        if not isinstance(words, list) or not words:
            raise CaseError(f"{kind} needs a \"words\" list")
        top = check.get("within_lines")
        if top is not None and (not isinstance(top, int) or top < 1):
            raise CaseError(f"{kind}: \"within_lines\" should be a whole number of 1 or more")
        low = [fold(line) for line in (lines[:top] if top else lines)]
        place = f" in the first {top} lines" if top else ""
        if kind == "text_excludes":
            hits = [f"{w!r} (line {n})" for w in words for n, line in enumerate(low, 1) if fold(w) in line]
            return (not hits), ("found " + ", ".join(hits)) if hits else f"none of {len(words)} words found{place}"
        if check.get("same_line"):
            for n, line in enumerate(low, 1):
                if all(fold(w) in line for w in words):
                    return True, f"line {n} has all of: {', '.join(words)}"
            return False, f"no single line{place} has all of: {', '.join(words)}"
        missing = [w for w in words if not any(fold(w) in line for line in low)]
        return (not missing), (f"missing{place}: " + ", ".join(repr(w) for w in missing)) if missing else f"all found{place}"

    if kind in ("max_lines", "max_line_length"):
        limit = check.get("value")
        if not isinstance(limit, int):
            raise CaseError(f"{kind} needs a whole number for \"value\"")
        if kind == "max_lines":
            return len(lines) <= limit, f"{len(lines)} lines (at most {limit})"
        longest = max(range(len(lines)), key=lambda i: len(lines[i].rstrip()), default=None)
        size = 0 if longest is None else len(lines[longest].rstrip())
        where = "" if longest is None else f", line {longest + 1}"
        return size <= limit, f"longest line {size} characters{where} (at most {limit})"

    if kind == "first_line_decision":
        words = check.get("any_of")
        if not isinstance(words, list) or not words:
            raise CaseError("first_line_decision needs an \"any_of\" list")
        first = next((line for line in lines if line.strip()), "")
        ok = any(fold(w) in fold(first) for w in words)
        return ok, f"first line: {first.strip()!r}" + ("" if ok else f"; it has none of {', '.join(words)}")

    raise CaseError(f"check {kind!r} is listed but not handled")  # not reached


# ---------------------------------------------------------------- one case

def run_case(path: Path, base_shop: Path, command: list[str], work: Path, report: Report,
             lines_known: set[str] | None, show: bool, timeout: int) -> dict:
    result: dict = {"file": path.name, "id": path.stem, "checks": [], "warnings": []}
    print(f"\n{path.stem}")
    try:
        case = json.loads(path.read_text(encoding="utf-8-sig"))   # -sig: some Windows editors add a BOM
        if not isinstance(case, dict):
            raise ValueError("the file should hold one JSON object")
    except (ValueError, OSError) as error:
        report.line("FAIL", f"cannot read {path.name}: {error}")
        result["error"] = str(error)
        return result
    result.update(id=case.get("id", path.stem), title=case.get("title", ""), ask=case.get("ask"))
    if case.get("title"):
        print(f"  {case['title']}")
    checks = case.get("checks")
    if not isinstance(checks, list) or not checks:
        report.line("FAIL", "the case has no checks: add a \"checks\" list")
        result["error"] = "no checks"
        return result

    temp = Path(tempfile.mkdtemp(prefix="a3-case-"))
    try:
        shop_copy = temp / "shop"
        shutil.copytree(base_shop, shop_copy)
        shop = Shop(shop_copy)
        try:
            for number, patch in enumerate(case.get("patches") or [], 1):
                if not isinstance(patch, dict):
                    raise CaseError(f"patch {number} should be an object such as {{\"patch\": \"set_stock\", ...}}")
                apply_patch(shop, patch, number)
        except (CaseError, KeyError, ValueError, OSError) as error:
            report.line("FAIL", f"could not apply the patches: {error}")
            result["error"] = str(error)
            return result
        ask = case.get("ask") or None
        text = run_tool(command, work, shop_copy, ask, False, timeout)
        as_json = run_tool(command, work, shop_copy, ask, True, timeout)
    finally:
        shutil.rmtree(temp, ignore_errors=True)

    data: object = {}
    json_problem = as_json.problem
    if not json_problem:
        try:
            data = json.loads(as_json.stdout)
            if not isinstance(data, dict):
                json_problem = "the --json output is JSON, but not one object"
        except ValueError:
            start = as_json.stdout.strip()[:120].replace("\n", " ")
            json_problem = f"the --json output is not one JSON object. It starts: {start!r}"
    data = data if isinstance(data, dict) else {}
    result.update(text=text.stdout, json=data or None, exit_codes={"text": text.code, "json": as_json.code},
                  stderr={"text": text.stderr[-2000:], "json": as_json.stderr[-2000:]})
    if text.problem:
        report.line("FAIL", "text run: " + text.problem)
    if json_problem:
        report.line("FAIL", "JSON run: " + json_problem)

    for number, check in enumerate(checks, 1):
        kind = check.get("check", "?") if isinstance(check, dict) else "?"
        evidence = str(check.get("evidence", "")).strip() if isinstance(check, dict) else ""
        try:
            if not isinstance(check, dict):
                raise CaseError("each check should be an object such as {\"check\": \"max_lines\", ...}")
            passed, detail = check_one(check, shop, text, data, json_problem)
        except CaseError as error:
            passed, detail = False, f"case problem: {error}"
        report.line("OK" if passed else "FAIL", f"{kind:20} {detail}")
        result["checks"].append({"check": kind, "passed": passed, "detail": detail, "evidence": evidence})
        if not evidence:
            message = f"{path.stem}, check {number} ({kind}) has no evidence: name the interview line or SPEC section"
            report.line("WARN", message, indent=4)
            result["warnings"].append(message)
        elif lines_known is not None:
            unknown = sorted(set(re.findall(r"P\d{2}\.\d{1,2}", evidence)) - lines_known)
            if unknown:
                message = f"{path.stem}, check {number} ({kind}) cites {', '.join(unknown)}, not found in the notes"
                report.line("WARN", message, indent=4)
                result["warnings"].append(message)
    if show:
        print("  The answer screen:")
        for line in (text.stdout.rstrip().split("\n") if text.stdout.strip() else ["(empty)"]):
            print("    | " + line)
    return result


# ---------------------------------------------------------------- main

def load_command(work: Path) -> tuple[list[str] | None, str]:
    config = work / "tool.json"
    if not config.is_file():
        return None, f"{config} is missing. It says how to run your tool, for example: " \
                     '{"command": ["python", "tool/sunday.py"]}'
    try:
        command = json.loads(config.read_text(encoding="utf-8-sig")).get("command")
    except (ValueError, AttributeError) as error:
        return None, f"{config} is not valid JSON: {error}"
    if isinstance(command, str):
        command = command.split()
    if not isinstance(command, list) or not command or not all(isinstance(c, str) for c in command):
        return None, f'{config} needs "command": a list such as ["python", "tool/sunday.py"]'
    if command[0] in ("python", "python3", "py"):
        command = [sys.executable] + command[1:]
    return command, ""


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Run the scenario cases against your tool.")
    parser.add_argument("only", nargs="?", default="", help="run only the cases whose file name contains this")
    parser.add_argument("--work", type=Path, default=HERE / "work", help="the work folder (default: work/)")
    parser.add_argument("--shop", type=Path, default=HERE / "shop", help="the shop folder (default: shop/)")
    parser.add_argument("--show", action="store_true", help="print the tool's answer screen for each case")
    parser.add_argument("--kinds", action="store_true", help="list the patches and checks a case can use")
    parser.add_argument("--timeout", type=int, default=TIMEOUT, help="seconds allowed for each run of the tool")
    args = parser.parse_args(argv)

    if args.kinds:
        print("Patches (applied to a copy of the shop):")
        for name, text in PATCHES.items():
            print(f"  {name:20} {text}")
        print("\nChecks (each one also needs \"evidence\": the interview line or SPEC section it comes from):")
        for name, text in CHECKS.items():
            print(f"  {name:20} {text}")
        print("\nProducts can be named by id or by name. A case may also give \"ask\": the words someone typed.")
        return 0

    work, base_shop = args.work.resolve(), args.shop.resolve()
    report = Report()
    print("Assignment 3: scenario checks")
    command, problem = load_command(work)
    if command is None:
        report.line("FAIL", problem)
        return 2
    for part in command[1:]:
        if part.endswith(".py") and not (work / part).is_file() and not Path(part).is_file():
            missing = work / part
            try:
                missing = missing.relative_to(HERE)
            except ValueError:
                pass
            report.line("MORE", f"{missing.as_posix()} does not exist yet. Build it in step 4 (see README.md), "
                                "then run this again.")
            return 0          # unfinished, not failed: the same as the other checkers in the kit
    if not (base_shop / "products.csv").is_file():
        report.line("FAIL", f"no shop data in {base_shop}: run this from the kit, or pass --shop")
        return 2
    cases = sorted(p for p in (work / "cases").glob("*.json") if args.only in p.name)
    shown = " ".join(["python" if c == sys.executable else c for c in command])
    print(f"Tool: {shown}   (from {work / 'tool.json'})")
    print(f"Cases: {work / 'cases'}   Shop: {base_shop}")
    if not cases:
        report.line("MORE", "no case files found" + (f" matching {args.only!r}" if args.only else "") +
                    ": see work/cases/README.md")
        return 0

    lines_known = known_lines()
    results = [run_case(p, base_shop, command, work, report, lines_known, args.show, args.timeout) for p in cases]

    print("\nCase                                Checks  Passed  Failed")
    print("----------------------------------  ------  ------  ------")
    totals = [0, 0]
    for r in results:
        passed = sum(c["passed"] for c in r["checks"])
        failed = len(r["checks"]) - passed + (1 if r.get("error") else 0)
        totals = [totals[0] + passed, totals[1] + failed]
        print(f"{r['id'][:34]:34}  {len(r['checks']):6}  {passed:6}  {failed:6}")
    print(f"{'Total':34}  {totals[0] + totals[1]:6}  {totals[0]:6}  {totals[1]:6}")
    if not args.only and len(cases) < MIN_CASES:
        report.line("MORE", f"write at least {MIN_CASES} cases (found {len(cases)})", indent=0)

    out = work / "out"
    out.mkdir(exist_ok=True)
    summary = {"cases": len(results), "checks": totals[0] + totals[1], "passed": totals[0], "failed": totals[1],
               "warnings": report.counts["WARN"]}
    record = {"run_at": datetime.now().isoformat(timespec="seconds"), "tool": shown,
              "python": sys.version.split()[0], "shop": str(base_shop), "summary": summary,
              "cases": results, "warnings": report.warnings}
    (out / "results.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    c = report.counts
    print(f"\nSummary: {totals[1]} failed, {totals[0]} passed, {c['MORE']} to finish, {c['WARN']} to look at")
    print(f"Results written to {out / 'results.json'}")
    if totals[1]:
        print("Fix the tool, or fix the case if your hand working was wrong. Never copy the tool's output into a case.")
    return 1 if totals[1] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
