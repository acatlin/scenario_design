# Assignment 2: which customers, and how well does it fit today?

*Plumtally, its customers and every number in this folder are invented for teaching.*

In assignment 1 you found segments by reading eight interviews. Eight people are not a sample. Here you have twelve weeks of usage data for all 640 paying accounts, about three hundred support tickets and four more interviews. You will test your segments against what people actually do, decide which customers to design for first, and measure how well today's product serves them.

**Customer fit has two sides, and you do both here with data.** *The right customers:* which segment should the product be designed for first? *Solution fit:* how well does today's product help that segment reach its goal?

**By the end you can**

- turn interview findings into a segment rule you can test, and test it on behaviour data;
- size segments by accounts, revenue, early cancellations and satisfaction, and compare your split with two that need no rules at all: plan, and shop size;
- choose which customers to design for first, with numbers and with Temkin's rule for the primary persona;
- measure how well today's product fits your key scenario: goal reached, effort and feeling;
- turn the gaps into a short, prioritised recommendation in which every number and every quotation can be traced.

**Time:** about 3 hours. **Work alone.**

**Hand in:** everything in `work/`: the four Markdown files, your code in `work/code/`, the files in `work/out/`, and `AI-LOG.md` from the kit's top folder with your rows for this assignment.

## Where you start

From your own assignment 1 work (your segments, primary persona and key scenario), or from the assignment 1 debrief if your instructor posts one. If you use the debrief, save it as `work/a1-debrief.md`. Either is fine. Your mark here is for how you test it.

## What is in this folder

| Where | What it holds |
| --- | --- |
| `interviews/` | Four more interviews, P09 to P12. Lines are numbered like those in `../world/interviews/`. |
| `data/accounts.csv` | One row per paying account: plan, price, shops, orders, category, cancellations. |
| `data/sessions.csv` | Every visit in twelve weeks, with the in-product survey where it was answered. |
| `data/tickets.csv` | Every support ticket in the same twelve weeks, as free text. |
| `data/DATA-DICTIONARY.md` | What each column means. Read it before step 1. |
| `work/` | Templates for your four write-ups. Your code goes in `work/code/`, its output in `work/out/`. |
| `verify.py` | Checks your work for consistency. It has no answer key. |
| `RUBRIC.md` | How the work is marked. |

## The six steps

### 1. Hypothesis before data (25 minutes)

Read P09 to P12 and the data dictionary. Re-read your assignment 1 segments. **Before you run any code on the data**, write Part A of `work/segment-rules.md`: for each segment, what its people do with the numbers, what that should look like in the usage data, and a rule in words that would mark an account as belonging to it. Cite the interview lines behind each rule. Say what would prove each rule wrong, and which accounts you expect your rules not to settle. Those can stay `unclear`.

Temkin's 2010 report on journey maps gives the order: state your assumptions first, then research to test them. Your rules are hypotheses. A rule written after you have seen the numbers is a description of them, and it cannot be wrong.

### 2. Test it (60 minutes)

Have Claude Code write code in `work/code/` that does three things.

1. Assigns every account to one of your segments or to `unclear`, following your rules exactly, and writes `work/out/segments.csv`.
2. Works out the four numbers defined below (accounts, share of monthly revenue, early cancellation a month, survey yes) for three ways of splitting the accounts: your segments; plan (Starter, Growth, Studio); and shop size, as three bands of equal size by orders a month (small, medium, large, defined below).
3. Writes them to `work/out/numbers.json`.

Then run the checker from the kit's top folder:

```
python a2-right-customers-and-fit/verify.py
```

It recomputes your numbers from the data and your `segments.csv`, and prints what surveyed visitors said they came for, three times: by your segments, by plan and by size band. Use that as an independent test: the survey answers played no part in any of the three splits. Then write Part B of `work/segment-rules.md`: the numbers for each segment, the test against stated intent, which of the three splits best separates what visitors said they came for and why, and anything you changed and why.

Before you trust the code, check it by hand. Pick five accounts from each segment, read their rows in `sessions.csv`, and confirm that the rule put them where your words say it should.

### 3. The right customers (25 minutes)

In `work/target-choice.md`, choose which segment to design for first. Weigh three things: value to the business (revenue, cancellations, the objectives O1 to O3 in `../world/company.md`), unmet need (the survey, the interviews, the tickets), and Temkin's rule for the primary persona: the mainstream segment that is hardest to serve. Say who comes second, who is not served first, and what must not break for each of them. Put the name of your chosen segment in `numbers.json` as `target_segment`.

### 4. Solution fit today (40 minutes)

Take your key scenario from assignment 1 (or the debrief's) and measure how well today's product fits it for your target segment. The data can follow one path: from the weekly email, to the dashboard, to the inventory chart, to an export. Measure that path for your target segment's visits that started from the weekly email. If your scenario starts somewhere else, say in the scorecard what that means for the evidence.

- **Goal reached:** the survey answers on those visits.
- **Effort:** the share of those visits reaching each step, and the screens and minutes spent by the visits that reached the inventory chart.
- **Feeling:** read every ticket from your target segment's accounts and tag it in `work/out/ticket-tags.csv`, using tags you define. Count them. Quote three tickets word for word, with their ids.

Add these numbers to `numbers.json` (definitions below) and write `work/fit-scorecard.md`.

### 5. Prioritise and recommend (25 minutes)

In `work/recommendation.md`, place the steps of the scenario on a grid of importance to the customer against how well each works today. The steps that matter most and work worst are the gaps. Pick the two to fix first by value to the customer and value to the company. Then write the recommendation to Sam and Lena: one page, at most 550 words. Every number cites `[N:key]`; every quotation is word for word and cites its line or ticket.

### 6. Check, log, submit (10 minutes)

```
/challenge
python a2-right-customers-and-fit/verify.py
```

Run both from the kit's top folder. Answer the challenges that hold. Fix every `[FAIL]` and finish every `[MORE]`. `[WARN]` lines are worth a look but do not have to be fixed. Then fill in the last column of your assignment 2 rows in `AI-LOG.md` yourself. Start the first column of each row with `A2`, for example `A2, step 2`.

## The files your code writes

All three go in `work/out/`.

**`segments.csv`**: one row for each of the 640 accounts, no more and no less.

```
account_id,segment
A0001,your_segment_name
A0002,unclear
```

Segment names are yours: start with a lowercase letter, then lowercase letters, digits, `_` or `-`, no spaces (they appear inside citations). `unclear` is allowed and means what it says.

**`ticket-tags.csv`**: one row for each tag on each ticket. A ticket can carry more than one tag. Tags are yours, written like segment names. Tag every ticket from your target segment's accounts; you may tag the others too.

```
ticket_id,tag
T0001,your_tag
T0001,another_tag
```

**`numbers.json`**: the numbers you write about, so that each one can be traced. Rates and shares are fractions between 0 and 1 (write `0.381`, not `38.1`), to at least three decimal places. Where a number cannot be computed (nothing to count), write `null`. You may add any other keys you want to cite.

```json
{
  "target_segment": "your_segment_name",
  "segments": {
    "your_segment_name": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0},
    "unclear": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0}
  },
  "plans": {
    "Starter": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0},
    "Growth": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0},
    "Studio": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0}
  },
  "size_bands": {
    "small": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0},
    "medium": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0},
    "large": {"accounts": 0, "revenue_share": 0.0, "early_cancel_rate": 0.0, "survey_yes_rate": 0.0}
  },
  "scenario": {
    "visits": 0, "reached_dashboard_rate": 0.0, "reached_inventory_rate": 0.0, "export_rate": 0.0,
    "inventory_median_screens": 0, "inventory_median_minutes": 0.0, "goal_yes_rate": 0.0
  },
  "tickets": {"target_total": 0, "tags": {"your_tag": 0}}
}
```

`segments` needs one entry for every name in your `segments.csv`, including `unclear` if you used it; `plans` one for each plan; `size_bands` one for each band. The required keys mean exactly this:

| Key | Definition |
| --- | --- |
| `size_bands` | Sort all 640 accounts by `median_orders_month`, smallest first, breaking ties by `account_id`. The first 213 are `small`, the next 213 `medium` and the last 214 `large`. No thresholds to choose. |
| `accounts` | Accounts in the group. |
| `revenue_share` | The group's total `monthly_price`, divided by the total `monthly_price` of all 640 accounts. |
| `early_cancel_rate` | Cancellations per account-month in months 2 to 4 of an account's life, during the twelve weeks. Each account is seen in three months of its life: `life_month_at_start` and the two after it. Count one account-month for each of those months that is month 2, 3 or 4 and that the account began as a paying customer (it had not cancelled in an earlier month). Count one cancellation if `cancelled_life_month` is 2, 3 or 4. Divide cancellations by account-months. |
| `survey_yes_rate` | Of the group's visits with a `survey_got_it` answer, the share that said `yes`. |
| `scenario.visits` | Visits by accounts in your target segment with `started_from` = `email`. These are the scenario visits. |
| `scenario.reached_dashboard_rate` | Share of the scenario visits with `reached_dashboard` = 1. |
| `scenario.reached_inventory_rate` | Share of the scenario visits with `reached_inventory` = 1. |
| `scenario.export_rate` | Share of the scenario visits with `exported` = 1. |
| `scenario.inventory_median_screens` | Median `screens` of the scenario visits that reached the inventory chart. |
| `scenario.inventory_median_minutes` | Median `minutes` of the same visits. |
| `scenario.goal_yes_rate` | Of the scenario visits with a `survey_got_it` answer, the share that said `yes`. |
| `tickets.target_total` | Tickets whose account is in your target segment. |
| `tickets.tags` | For each tag you used: how many of your target segment's tickets carry it, from `ticket-tags.csv`. |

`verify.py` recomputes all of these and allows a difference of 0.005 on a rate and 0.05 on a median. Counts must match exactly.

## Citations

Use the same forms in every assignment:

| You cite | Like this | `verify.py` checks |
| --- | --- | --- |
| An interview line | `[P03.2]` or `[P03.2, P10.4]` | the person and the numbered line exist |
| A support ticket | `[T0123]` or `[T0123, T0201]` | the ticket exists |
| A number you computed | `[N:segments.your_name.revenue_share]` | the key is in `numbers.json` |

A quotation of five words or more must appear word for word in the interviews or the tickets. Put a citation next to it. Leave out words with `...`, never change them.

## Rules

- **The AI never plays a customer.** It does not write, guess or improve what a customer said, and it does not make up a number. Every number comes from code you can rerun; every quotation comes from a line or a ticket.
- **Hypothesis first.** Part A of `segment-rules.md` is written before any code touches the data, and you keep it as written. Changes go in Part B, with the reason.
- **You do the judging.** Your rules, your choice of target, your tags, your verdicts and your recommendation are yours. Claude Code writes and runs code, tabulates, finds lines and argues against you.
- **Do not edit the data files.** If something in them looks wrong, say so in your write-up.

## Working with Claude Code here

Let it be the programmer. You are the analyst who decides and checks.

| You | Claude Code |
| --- | --- |
| Write the rules in words, before any code | Turns your rules into code exactly as written, and asks when your words leave a choice open |
| Check five accounts per segment by hand | Lists their visits so that you can |
| Decide what the numbers mean | Computes them, prints the tables, reruns when you change something |
| Define the tags and check every one | Drafts a tag for each ticket from your list and marks the ones it is unsure of |
| Write the choice, the scorecard and the recommendation | Argues against them (`/challenge`) and checks the trail (`verify.py`) |

Prompts that work:

- "Read `data/DATA-DICTIONARY.md` and Part A of `work/segment-rules.md`. Write `work/code/segment.py` to apply my rules exactly as written and write `work/out/segments.csv`. If a rule can be coded in more than one way, stop and ask me which."
- "For each segment in `work/out/segments.csv`, each plan and each size band, compute the four numbers defined in the README and write `work/out/numbers.json`. Print a table. Do not round the numbers you write."
- "Show me the visits of five random accounts from each segment, one account at a time."
- "Here are my tags and what each means. Draft one or more tags for every ticket from my target segment's accounts in `work/out/ticket-tags.csv`, and list the ones you were unsure of."

Prompts that break the rules: "Write a quotation one of these customers might say", "Make up a realistic number for the conversion rate", "Pretend to be a customer and tell me what you want", "Change `numbers.json` so that the checker passes."

## What good work looks like

See `RUBRIC.md`. The short version: a reader can see what you expected before you looked, how the data tested it, why you chose the customers you chose, how well today's product serves them, and what to fix first, and can check every number and every quotation in a minute.
