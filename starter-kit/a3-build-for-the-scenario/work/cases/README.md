# Scenario cases

*The shop and its data are invented for teaching.*

A case is one Sunday: what is different about the shop's data that week, and what the answer must then contain. Each case is one JSON file in this folder. `python run_scenarios.py` runs them all, in file-name order; `python run_scenarios.py 04` runs only the files whose name contains `04`.

For each case the checker copies `shop/` to a temporary folder, applies the case's patches to the copy, runs your tool on it twice (once for the text, once with `--json`), and applies the checks. Your `shop/` folder is never changed.

## The shape of a case

```json
{
  "title": "Missing stock data: no count for one product",
  "patches": [
    {"patch": "remove_stock_row", "product": "Lavender soap"}
  ],
  "ask": null,
  "working": [
    "Lavender soap has no stock row, so under SPEC 6.12 it is not ordered and is marked unsure.",
    "The rest is the plain Sunday without it: ..."
  ],
  "checks": [
    {"check": "reorder_excludes", "products": ["Lavender soap"], "evidence": "SPEC 6.12"},
    {"check": "unsure_includes", "products": ["Lavender soap"], "evidence": "SPEC 6.12; she counts by hand [P03.1]"}
  ]
}
```

| Field | What it is |
| --- | --- |
| `title` | One line: which Sunday this is. |
| `patches` | What is different this Sunday, applied in order to a copy of the shop. `[]` for the plain Sunday. |
| `ask` | The words someone typed, passed to the tool as `--ask`; `null` when nobody typed anything. |
| `working` | Your hand working, a line at a time. The checker does not read it; your marker does. |
| `checks` | What the answer must contain. Each check has an `evidence` field. |

Name products by `id` or by `name`, as `products.csv` has them. The checker accepts either, whichever your tool prints in its JSON.

## Patches

| Patch | What it does | Example |
| --- | --- | --- |
| `set_stock` | Sets the units on hand for one product, or for every product with `"product": "all"`. | `{"patch": "set_stock", "product": "OAT", "units": 40}` |
| `remove_stock_row` | Deletes a product's row from `stock.csv`: no count this week. | `{"patch": "remove_stock_row", "product": "LAV"}` |
| `set_money` | Sets fields in `money.json`. | `{"patch": "set_money", "in_account": 460}` |
| `add_bill` | Adds a bill due this week. | `{"patch": "add_bill", "what": "Van repair", "amount": 40}` |
| `drop_history` | Keeps only the last N weeks of a product's orders, as if it went on sale N weeks ago. | `{"patch": "drop_history", "product": "OAT", "keep_weeks": 2}` |
| `multiply_last_week` | Multiplies a product's sales on each of the last 7 days, rounding to whole units. The stock is not changed. | `{"patch": "multiply_last_week", "product": "CHA", "factor": 3}` |
| `set_product` | Changes one field of one product in `products.csv`. | `{"patch": "set_product", "product": "WIN", "field": "min_order_units", "value": 72}` |

## Checks

Each check is an object with a `check` field, the fields it needs, and an `evidence` field.

| Check | Passes when | Needs |
| --- | --- | --- |
| `reorder_includes`, `reorder_excludes`, `reorder_exactly` | These products are in the JSON `reorder` list; are not; or are exactly the list, in any order. | `"products": [...]` |
| `wait_includes`, `wait_excludes`, `wait_exactly` | The same, for the `wait` list. An empty list with `_exactly` means nothing waits. | `"products": [...]` |
| `unsure_includes`, `unsure_excludes`, `unsure_exactly` | The same, for the `unsure` list. | `"products": [...]` |
| `units` | The reorder list has exactly this many units of one product. | `"product"`, `"value"` |
| `total_cost` | `total_cost` is within the tolerance of the value (default 0.01). | `"value"`, optional `"tolerance"` |
| `money_available` | `money_available` is within the tolerance of the value. | `"value"`, optional `"tolerance"` |
| `affordable` | `affordable` is `true` or `false` as given. | `"value"` |
| `declined` | `declined` is as given; a missing `declined` counts as `false`. | `"value"` |
| `text_includes` | The text answer contains every word given, in any case. | `"words": [...]`; optional `"same_line": true`, `"within_lines": 4` |
| `text_excludes` | The text answer contains none of the words, in any case. Use it for the product's words she does not use. | `"words": [...]` |
| `max_lines` | The text answer has at most this many lines. | `"value"` |
| `max_line_length` | No line is longer than this many characters. | `"value"` |
| `first_line_decision` | The first line of the text contains at least one of the words: a simple stand-in for 'the first line states the decision'. Your review judges it properly. | `"any_of": [...]` |

`python run_scenarios.py --kinds` prints the same lists.

## Evidence

Every check says why it is there: an interview line (`[P06.2]`), a section of your specification (`SPEC 6.4`, meaning section 6, rule 4), or both. The checker warns when `evidence` is empty, and when it cites an interview line that does not exist.

## Good cases

- One idea per case. If a case fails, you should know at once which rule broke.
- Work the expected values out by hand from the shop's files and your `SPEC.md`, before the tool exists. Never copy them from the tool's output.
- Test the decision and the money, not only that the tool runs: which products, how many, what it costs, whether she can pay.
- When a review finds a break that no case catches, write the case that would have caught it.
- The three worked examples (`01`, `02`, `08`) use only checks that hold under any reasonable rules, so they do not test yours. Extend them.
