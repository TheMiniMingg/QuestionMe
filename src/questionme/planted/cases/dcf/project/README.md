# ZZ Instruments (ZZIN): DCF valuation

Valuation note as of 2026-11-30. Share price $72.00.

**Result: fair value $101.80 a share, 41% above the price. Buy.**

## Method

Five years of free cash flow (2026-2030), then a terminal value growing
forever, discounted at the weighted cost of capital. Cash flows are in
nominal dollars: revenue growth includes the company's usual 3% a year price
increases. Discounting uses the mid-year convention. Details in `dcf.py` and
`assumptions.toml`.

| Year | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| Revenue growth | 12% | 11% | 10% | 9% | 8% |
| Free cash flow ($m) | 336 | 373 | 410 | 447 | 483 |

## Discount rate

- Risk-free rate: 1.9%, the 10-year TIPS yield (the 10-year Treasury yields
  4.2%; I use TIPS as the cleaner measure of the risk-free rate).
- Equity risk premium 5.0%, beta 1.1: cost of equity 7.4%.
- ZZIN's only debt is a convertible note, so I use 7.4% as the cost of
  capital.

## Value

- Present value of 2026-2030 cash flows: $1,701m.
- Terminal value (4% growth): present value $10,714m.
- Enterprise value $12,415m; less net debt of $200m ($600m convertible note
  minus $400m cash) gives equity of $12,215m.
- Divided by 120.0m shares outstanding: **$101.80 a share**.

Share details are in `capital_structure.md`.
