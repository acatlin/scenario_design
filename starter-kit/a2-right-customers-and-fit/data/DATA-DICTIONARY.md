# Data dictionary

*Plumtally, its customers and every number in these files are invented for teaching.*

Three files covering the same twelve weeks. One **account** is one paying login: what the company calls a shop. A Studio login can cover several shops.

- All 640 accounts were paying at the start of week 1.
- Weeks run **Sunday to Saturday**, so a Sunday evening and the Monday morning after it fall in the same week.
- Times are the shop's local time.
- The people interviewed are customers too, but their notes are not linked to these files. They were promised that. Do not try to find them.

## accounts.csv

One row per account, 640 rows.

| Column | What it is | Values |
| --- | --- | --- |
| `account_id` | The account | `A0001` to `A0640` |
| `plan` | The plan at the start of week 1 | `Starter`, `Growth`, `Studio` |
| `monthly_price` | What the account pays a month, in dollars | `12`, `29`, `79` |
| `shops_connected` | How many shops are connected to this login | 1 to 15 |
| `median_orders_month` | Median orders a month over the last six months, added up across all shops on the login | whole number |
| `category` | What the shop sells. `several shops` for a login that covers shops of different kinds | text |
| `life_month_at_start` | Which month of the account's life weeks 1 to 4 fell in. `1` means its first month as a paying customer | 1 to 36 |
| `cancelled` | Did the account cancel during the twelve weeks? | `yes`, `no` |
| `cancelled_week` | The week in which it cancelled | 1 to 12, blank if it did not |
| `cancelled_life_month` | The month of the account's life in which it cancelled | blank if it did not |

The twelve weeks cover three months of each account's life: weeks 1 to 4 are month `life_month_at_start`, weeks 5 to 8 are the month after, and weeks 9 to 12 the one after that. An account that cancelled has no visits after the day it cancelled.

## sessions.csv

One row per visit, about ten thousand rows, in time order.

| Column | What it is | Values |
| --- | --- | --- |
| `session_id` | The visit | `S00001` upwards |
| `account_id` | The account | as in `accounts.csv` |
| `week` | Week of the visit | 1 to 12 |
| `weekday` | Day of the visit | `Sun`, `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat` |
| `hour` | Hour the visit started | 0 to 23 |
| `device` | What it was on | `phone`, `tablet`, `desktop` |
| `started_from` | How the visit began. `email`: from the weekly email. `direct`: anything else (a bookmark, the home screen, typing the address) | `email`, `direct` |
| `screens` | Screens viewed. A visit that started from the email counts the email as one screen | whole number |
| `minutes` | Length of the visit | one decimal place |
| `reached_dashboard` | Did the visit reach the dashboard? Direct visits land on it, so this is always 1 for them. For a visit from the email, 1 means the owner tapped "View dashboard" | `1`, `0` |
| `reached_inventory` | Did the visit open the inventory trend chart? | `1`, `0` |
| `exported` | Did the visit download a CSV export? | `1`, `0` |
| `survey_got_it` | Answer to "Did you get what you came for?" | `yes`, `no`, blank if not answered |
| `survey_came_for` | Answer to "What did you come for?" | see below, blank if not answered |

The four answers to "What did you come for?", as the customer saw them:

| Value | The answer on screen |
| --- | --- |
| `decide_reorder` | Decide what to reorder or make |
| `check_sales` | Check sales |
| `numbers_for_someone` | Get numbers for someone else |
| `just_looking` | Just looking |

**How a visit from the email is recorded.** The weekly email goes out on Sunday at 6 pm. Opening it starts a visit (the email tool reports the open). Tapping "View dashboard" carries the same visit on into the dashboard. A visit with `started_from` = `email` and `reached_dashboard` = `0` is someone who read the email and stopped there.

**How the survey works.** At the end of about one visit in five, two one-tap questions appear: at the foot of the weekly email, or in a small panel in the dashboard. Most people who answer, answer both questions; a few answer only one. Someone who has stopped opening the email and the dashboard is never asked.

## tickets.csv

One row per support ticket, about three hundred rows, in time order.

| Column | What it is | Values |
| --- | --- | --- |
| `ticket_id` | The ticket | `T0001` upwards |
| `account_id` | The account that wrote it | as in `accounts.csv` |
| `week` | Week it arrived | 1 to 12 |
| `text` | What the customer wrote, as they wrote it | free text |

There is no topic column. Reading the tickets is part of the work. Some tickets are about more than one thing, and a few are hard to place.

## Before you trust a number

- The survey covers about one visit in five, and only visits that happened.
- `median_orders_month` is a total across all the shops on a login.
- Revenue in this assignment means `monthly_price`: what each account was paying at the start of week 1.
