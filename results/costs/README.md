# Cost of the four searches

[![Русский](../../docs/ru.svg)](README.ru.md)

The [stage totals](stages.csv) come from API receipts. Step 0 covers H0 validation. Steps 1–6 follow the selection tables for [SWE](../swe_bench/iterations.csv) and [Terminal](../terminal_bench/iterations.csv). Totals cover search and validation, excluding failed calls, final tests and machine rental.

Run `python3 verify_results.py` to check the stages against candidate selection and sum input, cache write, cache read and output tokens. We used the API rates in effect at the time, including cache pricing, and rounded after summing. The table excludes subscription fees and personal balance charges.

The [four searches](summary.json) used 360,261,486 tokens and cost $63.01. H2 used 2.8% fewer tokens than H1 but cost 5.3% more. Rates vary by model and token category. The aggregates let you verify totals. Checking individual charges requires the original receipts.
