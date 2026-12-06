# The shop: Lyefield Soap

*The shop, its suppliers and every number here are invented for teaching.*

One small online shop that sells handmade soap. The owner makes the soap in batches and buys in a few things (dishes, tins, gift boxes). She is a Plumtally customer. These four files are her shop's data as it stands on **Sunday 6 December 2026**, the evening the weekly email arrives. They are small on purpose: you can check every number by hand.

## `products.csv`: what she sells (12 rows)

| Column | What it means |
| --- | --- |
| `id` | A short code for the product, for example `LAV`. |
| `name` | The product's name, as she calls it. |
| `price` | What a customer pays for one, in dollars. |
| `restock_cost` | What one more unit costs her to make or buy: materials and packaging, in dollars. This is the number to use for what an order will cost. It is not the price. |
| `supplier` | Who she orders from. |
| `lead_time_days` | Days from placing the order on a Monday until the new units are ready to sell (delivery, and making the batch). |
| `min_order_units` | The smallest restock she can order: the supplier's minimum, or the smallest batch worth making, in units of this product. |
| `pack_size` | Restocks come in whole packs of this many units (a soap mould makes 12 bars; dishes come in boxes of 10). |

## `stock.csv`: what is on the shelf (one row per product)

| Column | What it means |
| --- | --- |
| `product_id` | The product's `id`. |
| `on_hand` | Units on the shelf on Sunday 6 December, after the day's orders. |

## `orders.csv`: what sold, day by day

Twelve weeks, from Monday 14 September to Sunday 6 December 2026. Weeks run Monday to Sunday, so the last full week ends on the Sunday of the email.

| Column | What it means |
| --- | --- |
| `date` | The day, written year-month-day. |
| `product_id` | The product's `id`. |
| `units` | Units sold that day. |

A product has a row for every day it was on sale, including days when none sold (`units` is 0). A product that went on sale recently has no rows before its first day on sale. There are no customer names or addresses in this file.

## `money.json`: the business account

| Field | What it means |
| --- | --- |
| `as_of` | The date of these figures: the Sunday. |
| `in_account` | Money in the business account, in dollars. |
| `bills_due_this_week` | Bills that must be paid between Monday and Sunday of the coming week: what each is for, the amount and the day it is due. |

## What is not here

Sales made outside the online shop, any history of stock levels or past restocks, and anything about the customers who bought. If you need one of these to answer a question, write down that you do not have it rather than guessing.

## Where it came from

The files were made by a small script with a fixed seed, so every student has the same data. Do not edit them: the scenario checks copy this folder and change the copy.
