# Screen data builder

Builds `screen.parquet`, the table behind my stock screen: latest price joined
with quarterly fundamentals. Fundamentals come from two vendors: vendor A
covers large caps, vendor B covers the rest.

Data as of 2026-11-14. `data/vendor_a_sample.csv` and `data/vendor_b_sample.csv`
are excerpts of the two vendor files (`data/vendor_a.csv`, `data/vendor_b.csv`).

The screen ranks companies on quarter-over-quarter revenue growth and on
revenue per dollar of market value, comparing companies within the same
fiscal quarter (e.g. everyone's 2025Q3).
