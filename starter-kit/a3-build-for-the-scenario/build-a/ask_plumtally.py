#!/usr/bin/env python3
# Built by Claude Code from world/brief.md alone; see README.md. The shop and its data are invented for teaching.
"""Ask Plumtally: a command-line prototype of the in-dashboard analyst in world/brief.md.

Type a question about a shop's data; get a text table and a text bar chart. No language model: a handful of
question patterns (regular expressions, below) map to queries over the files in --shop. Follow-ups reuse the
last question's products, period and measure; 'export' saves the last answer. Python 3.10+, standard library.
  python ask_plumtally.py --shop shop                            # a conversation; 'help' lists questions
  python ask_plumtally.py --shop shop "best sellers last month"  # one question, then exit
"""
import argparse, csv, datetime as dt, json, os, re, sys, textwrap

DAY = dt.timedelta(days=1)
MONTHS = "january february march april may june july august september october november december".split()
DAYS = "Mon Tue Wed Thu Fri Sat Sun".split()
NUMBERS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
GENERIC = {"soap", "soaps", "bar", "bars", "and", "the", "with", "for"}  # words in product names that pick out none
MEASURE = {"units": "units sold", "revenue": "revenue", "margin": "margin"}
MONTH_RX = r"\b(in |during )?(" + "|".join(MONTHS + [m[:3] for m in MONTHS if m != "may"] + ["sept"]) + r")\b"
INTENTS = [  # (kind of answer, pattern): the first pattern that matches the question decides
    ("help", r"^(help|\?|examples?|what can (you|i) (do|ask))\b"),
    ("reset", r"^(reset|start over|start again|new (topic|conversation))\b"),
    ("export", r"\b(export|save|download|csv|spreadsheet)\b"),
    ("trend", r"\b(trends?|trending|over time|by (the )?(day|week|month)|(dai|week|month)ly|per (day|week|month)"
              r"|each week|growing|declin\w*|going (up|down)|seasonal\w*|(best|worst) weeks?"
              r"|how (are|is) .{1,30}? (going|doing))\b"),
    ("rank", r"\b(best|worst|top|bottom|most|least|slowest|fastest|popular|favou?rite|rank\w*|which products?"
             r"|biggest|lowest|highest|fewest|(not|isn't|aren't) selling)\b"),
    ("totals", r"\b(how (much|many)|total|sales|sold|sell|selling|revenue|made|make|earn\w*|takings|units"
               r"|compare|vs|versus)\b"),
]
CANNOT = [  # (topic, pattern, reply): said plainly instead of guessing; checked before INTENTS
    ("customers", r"\b(customers?|buyers?|shoppers?|clients?|who (bought|buys)|repeat|returning|loyal\w*"
                  r"|demographics?|postcodes?|addresses|where .{1,30} (from|live|based))\b",
     "This shop's data has no customer details: orders.csv has only the date, product and units sold each day, "
     "with no names, IDs or addresses. So I cannot say who bought, how many customers there are or who comes back."),
    ("individual orders", r"\b(how many orders|number of orders|orders? (count|values?)|average order|aov|basket"
                          r"|per order|refunds?|returns|discounts?|coupons?)\b",
     "orders.csv holds units sold per product per day, not individual orders: no order numbers, prices paid, "
     "discounts or refunds. So I cannot count orders or work out order values; try 'how many units did I sell?'"),
    ("stock", r"\b(stock|inventory|on hand|left|run(s|ning)? (out|low)|sell(s|ing)? out|re-?order|restock\w*|low on)\b",
     "Stock is not in this prototype yet. The data has today's count for each product (stock.csv), so 'what is "
     "running low?' could be answered; it has no stock history or past restocks, so 'when did I restock?' could not."),
    ("sales outside the online shop", r"\b(craft fairs?|fairs?|markets?|stalls?|in person|offline|wholesale)\b",
     "Only online-shop sales are in the data: sales made elsewhere, such as at a craft fair, are not recorded."),
]
FOLLOW = r"^(and|what about|how about|same|also|only|just|instead|for)\b|\b(it|its|them|those|these)\b"
ALL_PRODUCTS = r"\b(all (the |my )?products|every product|all of them|everything|whole shop|overall)\b"
UNKNOWN = ("Sorry, I can't match that to a question I know. This prototype understands a fixed set of question "
           "patterns, not any question: type 'help' to see them.")
HELP = """Questions I understand. Add a product (lavender, gift box, OAT...) and a period to any of them.
  Sales totals  how much did I sell last week? | lavender sales in November | compare lavender and oat
  Best / worst  best sellers last month | top 3 by revenue | what isn't selling? | most profitable products
  Over time     weekly sales | oat by week | how are gift boxes doing? | what was my best week?
  Said plainly  customers, order counts and values, refunds, stock, sales outside the online shop
Periods     today, this week, last week (the last full Monday-to-Sunday week), last N days/weeks/months,
            this month, last month, a month name, all time. No period means all the data.
Measures    units (the default); revenue, money or $; margin or profit
Follow-ups  what about oat? | and in October? | as revenue | by week | top 5 | all products | start over
Export      'export' saves the last table as CSV; 'export as text' saves table, chart and notes. 'quit' leaves."""


class Money(float):
    """A dollar amount: shown as $1,234.50, exported to CSV as a plain number."""


def show(v, metric=None):
    """A table cell or an amount as text; metric='units' adds the word 'units'."""
    text = ("-" if v is None else f"${v:,.2f}" if isinstance(v, Money) else f"{v:,.1f}" if isinstance(v, float)
            else f"{v:,}" if isinstance(v, int) else str(v))
    return f"{text} units" if metric == "units" else text

def day(d, weekday=False, year=False):  # '6 Dec', 'Sun 6 Dec', '6 Dec 2026'
    text = f"{d.day} {MONTHS[d.month - 1][:3].title()}" + (f" {d.year}" if year else "")
    return f"{DAYS[d.weekday()]} {text}" if weekday else text

def span(a, b, lead=False):  # '1 Nov to 30 Nov 2026'; lead=True: 'from 1 Nov to 30 Nov 2026' or 'on Sun 6 Dec 2026'
    if a == b:
        return ("on " if lead else "") + day(a, True, True)
    return ("from " if lead else "") + f"{day(a, year=a.year != b.year)} to {day(b, year=True)}"

def basis(metric):  # notes on how money figures are worked out
    notes = ["Revenue is units sold x today's list price: the data has no discounts, refunds or past prices.",
             "Margin is price minus restock cost (materials and packaging); it leaves out fees, postage and time."]
    return [] if metric == "units" else notes if metric == "margin" else notes[:1]

def table(headers, rows):
    cells = [[show(c) for c in r] for r in rows]
    width = [max([len(h)] + [len(r[i]) for r in cells]) for i, h in enumerate(headers)]
    right = [all(isinstance(r[i], (int, float)) or r[i] in (None, "") for r in rows) for i in range(len(headers))]
    line = lambda vals: "  ".join(v.rjust(w) if r else v.ljust(w) for v, w, r in zip(vals, width, right)).rstrip()
    return [line(headers), line(["-" * w for w in width])] + [line(r) for r in cells]

def bars(title, items, width=36):
    """A text bar chart: items are (label, value, text printed after the bar)."""
    top, lw = max([v for _, v, _ in items] + [0]), max(len(label) for label, _, _ in items)
    return [title] + [f"  {label.ljust(lw)} |{'#' * (max(1, round(v / top * width)) if v > 0 else 0)} {text}"
                      for label, v, text in items]

def render(a):
    wrap = lambda s, indent="": textwrap.fill(s, 92, subsequent_indent=indent, break_on_hyphens=False)
    out = [wrap(f"Understood: {a['understood']}", "  "), ""] + ([wrap(a["summary"]), ""] if a.get("summary") else [])
    out += (table(a["headers"], a["rows"]) + [""]) if a.get("headers") else []
    out += (bars(*a["chart"]) + [""]) if a.get("chart") and a["chart"][1] else []
    return "\n".join(out + [wrap(f"Note: {n}", "      ") for n in a.get("notes", [])]).rstrip()

def read_csv(folder, name, convert):
    """Rows of folder/name passed through convert(); stops with a clear message on a missing file or a bad row."""
    path = os.path.join(folder, name)
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader, rows = csv.DictReader(f), []
            for row in reader:
                try:
                    rows.append(convert({k: (v or "").strip() for k, v in row.items() if k}))
                except (KeyError, ValueError) as e:
                    sys.exit(f"{path}, line {reader.line_num}: {'no column ' if isinstance(e, KeyError) else ''}{e}")
            return rows
    except OSError as e:
        sys.exit(f"Cannot read {path}: {e.strerror or e}")


class Shop:
    """The shop's files, loaded once, and the one query every answer is built from (aggregate)."""

    def __init__(self, folder):
        if not os.path.isdir(folder):
            sys.exit(f"Shop folder not found: {folder}")
        self.products = dict(read_csv(folder, "products.csv", lambda r: (r["id"], {"name": r["name"] or r["id"],
            "price": Money(r["price"]), "cost": Money(r["restock_cost"])})))
        self.stock = dict(read_csv(folder, "stock.csv", lambda r: (r["product_id"], int(r["on_hand"]))))
        orders = read_csv(folder, "orders.csv",
                          lambda r: (r["product_id"], dt.date.fromisoformat(r["date"]), int(r["units"])))
        unknown = sorted({p for p, _, _ in orders} - set(self.products))
        if unknown:
            print(f"Warning: orders.csv has products missing from products.csv: {', '.join(unknown)}", file=sys.stderr)
        self.sales = {}  # (product id, date) -> units sold that day; a row means the product was on sale that day
        for p, d, u in orders:
            if p in self.products:
                self.sales[p, d] = self.sales.get((p, d), 0) + u
        if not self.sales:
            sys.exit("orders.csv has no sales for the products in products.csv.")
        self.start, self.end = min(d for _, d in self.sales), max(d for _, d in self.sales)
        try:  # 'today' is the date of the figures (as_of in money.json), else the last day of sales
            with open(os.path.join(folder, "money.json"), encoding="utf-8") as f:
                self.today = dt.date.fromisoformat(json.load(f)["as_of"])
        except (OSError, ValueError, KeyError, TypeError):
            self.today = self.end
        self.words = {}  # words from product names (lavender, gift, dish...) -> product ids
        for p, prod in self.products.items():
            for w in set(re.findall(r"[a-z]{3,}", prod["name"].lower())) - GENERIC:
                self.words.setdefault(w, []).append(p)

    def aggregate(self, a, b, pids, key):
        """Units, revenue, margin and days on sale, from day a to day b, for pids, grouped by key(product, day)."""
        out = {}
        for (p, d), u in self.sales.items():
            if a <= d <= b and p in pids:
                g = out.setdefault(key(p, d), {"units": 0, "revenue": Money(0), "margin": Money(0), "days": set()})
                price, cost = self.products[p]["price"], self.products[p]["cost"]
                g.update(units=g["units"] + u, revenue=Money(g["revenue"] + u * price),
                         margin=Money(g["margin"] + u * (price - cost)))
                g["days"].add(d)
        return out

    def names(self, pids):
        return ", ".join(self.products[p]["name"] for p in pids) if pids else "all products"

    def find_products(self, text):
        """Products named in a question: IDs in capitals (LAV), full names, words from names, and plurals."""
        low = " ".join(re.findall(r"[a-z0-9]+", text.lower()))
        found = [p for p in self.products if re.search(rf"\b{re.escape(p)}\b", text)]
        for p, prod in self.products.items():
            full = " ".join(re.findall(r"[a-z0-9]+", prod["name"].lower()))
            if re.search(rf"\b{re.escape(full)}\b", low):
                found, low = found + [p], low.replace(full, " ")
        for w in low.split():  # 'lavender', and plurals such as 'roses', 'dishes', 'boxes'
            forms = [w] + ([w[:-1]] if w.endswith("s") else []) + ([w[:-2]] if w.endswith("es") else [])
            found += next((self.words[f] for f in forms if f in self.words), [])
        return list(dict.fromkeys(found))


def number(word):
    return int(word) if word.isdigit() else NUMBERS.get(word)

def parse_period(t, shop):
    """The period a question names, as (first day, last day, label), or None if it names none."""
    today = shop.today
    sun = today - (today.weekday() + 1) % 7 * DAY  # end of the last full Monday-to-Sunday week
    weeks = lambda n, label: (sun - (7 * n - 1) * DAY, sun, label)
    m = re.search(r"\b(?:last|past|previous) (\w+) (day|week|month)s\b", t)
    if m and number(m[1]):
        n = number(m[1])
        if m[2] == "day":
            return today - (n - 1) * DAY, today, f"the last {n} days"
        w = n if m[2] == "week" else 4 * n
        return weeks(w, f"the last {n} {m[2]}s" + (f", as {w} weeks" if m[2] == "month" else ""))
    month_end = today.replace(day=1) - DAY
    for rx, period in [(r"\btoday\b", (today, today, "today")),
                       (r"\bthis week\b", (today - today.weekday() * DAY, today, "this week")),
                       (r"\b(last|past) week\b", weeks(1, "the last full week, Monday to Sunday")),
                       (r"\bthis month\b", (today.replace(day=1), today, "this month so far")),
                       (r"\b(last|past) month\b", (month_end.replace(day=1), month_end, "last month")),
                       (r"\b(all time|ever|all data|so far|to date|overall)\b", (shop.start, shop.end, "all data"))]:
        if re.search(rx, t):
            return period
    m = re.search(MONTH_RX, t)
    if m and (m[2] != "may" or m[1]):  # 'may' counts only as 'in may'
        mon = next(i + 1 for i, name in enumerate(MONTHS) if name.startswith(m[2][:3]))
        first = dt.date(today.year - (mon > today.month), mon, 1)
        return first, (first + 31 * DAY).replace(day=1) - DAY, ""
    return None

def metric_of(t):
    if re.search(r"\b(margins?|profit\w*)\b", t):
        return "margin"
    if re.search(r"\$|\b(revenue|money|dollars?|takings|turnover|income|earn\w*|made|make|worth)\b", t):
        return "revenue"
    return "units" if re.search(r"\b(units?|how many|quantity)\b", t) else None

def limit_of(t):  # 'top 3', 'five best'
    found = re.finditer(r"\b(?:top|bottom|best|worst) (\w+)|(\w+) (?:best|worst|top|bottom)\b", t)
    return next((number(m[1] or m[2]) for m in found if number(m[1] or m[2])), None)

def asc_of(t):  # True: lowest first; False: highest first; None: not said
    if re.search(r"\b(worst|least|slowest|lowest|bottom|fewest|poorly|(not|isn't|aren't) selling)\b", t):
        return True
    return False if re.search(r"\b(best|top|most|highest|fastest|biggest|popular)\b", t) else None


class Session:
    """One conversation: keeps the last question's settings for follow-ups and the last answer for export."""

    def __init__(self, shop, export_dir):
        self.shop, self.export_dir, self.ctx, self.last = shop, export_dir, {}, None

    def ask(self, text):
        t = " ".join(text.lower().replace(chr(8217), "'").split())  # chr(8217): a curly apostrophe
        intent = next((kind for kind, rx in INTENTS if re.search(rx, t)), None)
        if intent in ("help", "reset", "export"):
            self.ctx = {} if intent == "reset" else self.ctx
            return HELP if intent == "help" else self.export(t) if intent == "export" else "OK, starting afresh."
        for topic, rx, reply in CANNOT:
            if re.search(rx, t):
                return render({"understood": f"a question about {topic}, which I cannot answer here", "summary": reply})
        shop, prev = self.shop, self.ctx
        q = {"pids": shop.find_products(text), "period": parse_period(t, shop), "metric": metric_of(t),
             "limit": limit_of(t), "asc": asc_of(t)}
        everyone = bool(re.search(ALL_PRODUCTS, t)) and not q["pids"]
        intent = "rank" if not intent and (q["limit"] or q["asc"] is not None) else intent
        if not intent and not everyone and all(v in (None, []) for v in q.values()):
            return UNKNOWN
        # A follow-up builds on the last question: it names no kind of answer, is very short, says 'and', 'it'...,
        # or asks the same kind of question again without naming products or a period ('top 3 by revenue').
        follow = bool(prev) and (not intent or len(t.split()) <= 3 or bool(re.search(FOLLOW, t))
                                 or (intent == prev["intent"] and not q["pids"] and not q["period"]))
        asks_total = re.search(r"\b(how (much|many)|total|sales|sold)\b", t)
        if follow and (not intent or intent == "totals" and not asks_total):
            intent = prev["intent"]  # 'what about revenue?' keeps the last kind of answer; 'sales in May?' asks totals
        s, kept = {"intent": intent or "totals"}, []
        for key, default in (("pids", []), ("period", None), ("metric", "units"), ("limit", None), ("asc", False)):
            if q[key] not in (None, []):
                s[key] = q[key]
            elif follow and prev.get(key) not in (None, []) and not (key in ("pids", "limit") and everyone):
                s[key], kept = prev[key], kept + ([key] if key in ("pids", "period") else [])
            else:
                s[key] = default
        self.ctx = dict(s)
        if s["intent"] == "rank" and len(s["pids"]) == 1:
            s["intent"] = "totals"  # a ranking of one product is just its total
        s["period"], note = self.clip(s["period"] or (shop.start, shop.end, "all data"))
        if not s["period"]:
            return note
        answer = self.by_product(s, totals=False) if s["intent"] == "rank" else getattr(self, s["intent"])(s)
        answer["notes"] = ([note] if note else []) + answer.get("notes", [])
        if kept:
            kept_text = " and ".join("products" if k == "pids" else k for k in kept)
            answer["understood"] += f" (follow-up: kept the {kept_text} from before)"
        answer["question"] = text.strip()
        self.last = answer if answer.get("headers") else self.last
        return render(answer)

    def clip(self, period):
        (a, b), label, lo, hi = sorted(period[:2]), period[2], self.shop.start, self.shop.end
        if b < lo or a > hi:
            return None, f"There is no sales data for {span(a, b)}: the data covers {span(lo, hi)}."
        if a < lo or b > hi:
            a, b = max(a, lo), min(b, hi)
            return (a, b, label), f"The data covers {span(lo, hi)}, so this uses {span(a, b)}."
        return (a, b, label), None

    def when(self, s):  # the period, for the 'Understood' line
        return span(s["period"][0], s["period"][1]) + (f" ({s['period'][2]})" if s["period"][2] else "")

    def total_line(self, s):
        """'From X to Y, the shop sold N units: $R at list prices. That is up P% on the N days before (...).'"""
        shop, (a, b, _), metric, pids = self.shop, s["period"], s["metric"], s["pids"] or list(self.shop.products)
        n, empty = (b - a).days + 1, {"units": 0, "revenue": Money(0), "margin": Money(0)}
        now = shop.aggregate(a, b, pids, lambda p, d: 0).get(0, empty)
        before = shop.aggregate(a - n * DAY, a - DAY, pids, lambda p, d: 0).get(0, empty)
        before = before if a - n * DAY >= shop.start else empty  # compare only with a whole period of data
        lead, who = span(a, b, True), shop.names(s["pids"]) if s["pids"] else "the shop"
        line = f"{lead[0].upper()}{lead[1:]}, {who} sold {now['units']:,} units: {show(now['revenue'])} at list prices."
        if before[metric]:
            pct = (now[metric] - before[metric]) / before[metric] * 100
            move = "level" if abs(pct) < 0.5 else f"{'up' if pct > 0 else 'down'} {abs(pct):.0f}%"
            line += (f" That is {move} on the {'day' if n == 1 else f'{n} days'} before "
                     f"({span(a - n * DAY, a - DAY)}: {show(before[metric], metric)}).")
        return line

    def totals(self, s):
        if len(s["pids"]) != 1:
            return self.by_product(s, totals=True)
        answer = self.trend(s)  # one product: its total, then week by week
        answer.update(understood="total " + answer["understood"], summary=f"{self.total_line(s)} {answer['summary']}")
        return answer

    def by_product(self, s, totals):  # answers both 'how much did I sell?' (totals) and 'best sellers' (a ranking)
        shop, (a, b, _), metric, pool = self.shop, s["period"], s["metric"], s["pids"] or list(self.shop.products)
        n, asc, name = (b - a).days + 1, s["asc"] and not totals, lambda p: shop.products[p]["name"]
        groups = shop.aggregate(a, b, pool, lambda p, d: p)
        recent = shop.aggregate(b - 27 * DAY, b, pool, lambda p, d: p)  # the last 4 weeks of the period
        notes = [f"{name(p)} was not on sale in this period." for p in pool if p not in groups]
        notes += [f"{name(p)} was on sale on only {len(g['days'])} of these {n} days, so compare it by Per week."
                  for p, g in groups.items() if len(g["days"]) < n]
        for p in [p for p in groups if p in recent and not recent[p]["units"]]:  # on sale lately, no sales in 4 weeks
            last = max((d for (q, d), u in shop.sales.items() if q == p and u > 0), default=None)
            notes.append(f"{name(p)} has not sold since {day(last) if last else 'the data starts'}, "
                         f"with {show(shop.stock.get(p))} on the shelf.")
        limit = s["limit"] if s["limit"] and not totals else None
        order = f"{'lowest' if asc else 'highest'} first" + (f", top {limit}" if limit else "")
        what = "total units and revenue by product" if totals else f"products ranked by {MEASURE[metric]}, {order}"
        what += f" | {shop.names(s['pids'])} | {self.when(s)}"
        if not groups:
            return {"understood": what, "summary": "Nothing was on sale in this period.", "notes": notes}
        ids = sorted(groups, key=lambda p: groups[p][metric], reverse=not asc)
        top, whole = groups[ids[0]], sum(g[metric] for g in groups.values()) or 1
        summary = self.total_line(s) if totals else (
            f"{'Lowest' if asc else 'Highest'} {MEASURE[metric]} {span(a, b, True)}: {name(ids[0])}, "
            f"with {show(top[metric], metric)} ({100 * top[metric] / whole:.0f}% of the total).")
        ids = ids[:limit] if limit else ids
        weekly = lambda units, days: round(units * 7 / days, 1) if n >= 7 else None  # blank for periods under a week
        cells = [[i + 1, name(p), g["units"], weekly(g["units"], len(g["days"])), g["revenue"], g["margin"]]
                 for i, (p, g) in enumerate((p, groups[p]) for p in ids)]
        if totals:
            total = lambda k: sum(g[k] for g in groups.values())
            cells.append(["", "Total", total("units"), weekly(total("units"), n), Money(total("revenue")),
                          Money(total("margin"))])
        chart = [(name(p), float(groups[p][metric]), show(groups[p][metric])) for p in ids]
        return {"understood": what, "summary": summary, "rows": cells, "notes": notes + basis(metric),
                "headers": ["#", "Product", "Units", "Per week", "Revenue", "Margin"],
                "chart": (f"{MEASURE[metric].capitalize()} by product", chart)}

    def trend(self, s):
        shop, (a, b, _), metric = self.shop, s["period"], s["metric"]
        groups = shop.aggregate(a, b, s["pids"] or list(shop.products), lambda p, d: d - d.weekday() * DAY)  # by Monday
        what = f"{MEASURE[metric]} by week | {shop.names(s['pids'])} | {self.when(s)}"
        if not groups:
            return {"understood": what, "summary": "Nothing was on sale in this period."}
        rows, chart = [], []
        for monday, g in sorted(groups.items()):
            label = day(monday) + ("*" if len(g["days"]) < 7 else "")
            rows.append([label, g["units"], g["revenue"]] + ([g["margin"]] if metric == "margin" else []))
            chart.append((label, float(g[metric]), show(g[metric])))
        full, unit = [c for c in chart if not c[0].endswith("*")] or chart, " units" if metric == "units" else ""
        hi, lo = max(full, key=lambda c: c[1]), min(full, key=lambda c: c[1])
        notes = basis(metric) + (["The figures are for these products added together."] if len(s["pids"]) > 1 else [])
        first = min(min(g["days"]) for g in groups.values())
        if first > a:
            notes.append(f"The sales rows for {shop.names(s['pids'])} start on {day(first, year=True)}.")
        if len(full) < len(chart):
            notes.append("* Only part of this week is in the period or on sale, so it does not compare with the rest.")
        summary = (f"Best week: starting {hi[0]} ({hi[2]}{unit}). Weakest: starting {lo[0]} ({lo[2]}{unit})."
                   if len(chart) > 1 else f"Week starting {hi[0]}: {hi[2]}{unit}.")
        return {"understood": what, "rows": rows, "notes": notes, "summary": summary,
                "headers": ["Week starting", "Units", "Revenue"] + (["Margin"] if metric == "margin" else []),
                "chart": (f"{MEASURE[metric].capitalize()} by week (the date is the Monday)", chart)}

    def export(self, t):
        a, kind = self.last, "txt" if re.search(r"\b(te?xt|txt|report|chart)\b", t) else "csv"
        if not a:
            return "Nothing to export yet: ask a question that gives a table first."
        stem = re.sub(r"[^a-z0-9]+", "-", a["understood"].split(" (")[0].lower()).strip("-")[:60].strip("-") or "answer"
        path = os.path.join(self.export_dir, f"{stem}.{kind}")
        try:
            os.makedirs(self.export_dir, exist_ok=True)
            with open(path, "w", newline="", encoding="utf-8") as f:
                if kind == "txt":
                    f.write(f"Ask Plumtally, data as of {day(self.shop.today, True, True)}\nQuestion: {a['question']}\n\n"
                            f"{render(a)}\n")
                else:
                    plain = lambda c: f"{c:.2f}" if isinstance(c, Money) else "" if c is None else c
                    csv.writer(f).writerows([a["headers"]] + [[plain(c) for c in r] for r in a["rows"]])
        except OSError as e:
            return f"Could not export: {e}"
        return f"Saved the answer to \"{a['question']}\" as {kind.upper()}: {os.path.abspath(path)}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Ask Plumtally prototype: questions about a shop's data, answered in text.")
    ap.add_argument("--shop", required=True, help="folder holding products.csv, stock.csv, orders.csv and money.json")
    ap.add_argument("--export-dir", default="plumtally-exports", help="where 'export' saves (default: %(default)s)")
    ap.add_argument("question", nargs="*", help="a question to answer, then exit; leave out to start a conversation")
    args = ap.parse_args(argv)
    getattr(sys.stdout, "reconfigure", lambda **_: None)(errors="replace")  # never crash on an unprintable character
    session = Session(Shop(args.shop), args.export_dir)
    if args.question:
        print(session.ask(" ".join(args.question)))
        return 0
    shop = session.shop
    print(f"Ask Plumtally (prototype). Shop data in '{args.shop}': {len(shop.products)} products, online sales "
          f"{span(shop.start, shop.end)}.\nAsk about sales and products; 'help' lists the questions I understand.")
    while True:
        try:
            text = input("\nask> ")
        except (EOFError, KeyboardInterrupt):
            break
        if not sys.stdin.isatty():
            print(text)  # echo piped questions so a transcript reads like the conversation
        if re.fullmatch(r"\s*(quit|exit|bye|q)\s*", text, re.I):
            break
        if text.strip():
            print(session.ask(text))
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
