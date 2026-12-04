# Wave 3 pack audit (2026-12-04)

MiniMe asked for four audits of every knowledge pack ("Make sure everything in the packs is
accurate, advanced, and everything is verified properly. The scary part is QuestionMe not
understanding what it's suppose to be questioning"), then added two rules: every claim must
be backed by at least two independent sources that agree, and the audit should check
"everything and anything". This log covers the nine wave 3 packs:

| Pack | Domain | Prefix |
| --- | --- | --- |
| `fundamentals` | 12 | FIN-FA |
| `valuation` | 13 | FIN-VA |
| `flows_sentiment` | 14 | FIN-FS |
| `sector_industry` | 16 | FIN-SI |
| `international_currency` | 18 | FIN-IC |
| `broker_account_tax` | 19 | FIN-TX |
| `other_markets` | 20 | FIN-OM |
| `infra_operations_cost` | 24 | FIN-IO |
| `ui_quality_of_life` | 26 | FIN-UI |

Each pass takes a different angle and re-checks the fixes of the passes before it:

1. Accuracy of what the packs compute and claim, and whether each check gets its numbers
   from its own calculation.
2. Provenance and depth: every knowledge claim backed by two independent sources that were
   read, every trigger threshold given a basis (a cited source, or labelled a design
   choice), and the important traps a domain expert would expect added where missing.
3. Understanding: whether each trigger fires on the situation its title describes (no false
   positives on normal cases, no misses), whether the questions ask what the user can act
   on, and whether the exams test comprehension rather than keywords.
4. Consistency with the calculation registry and the other packs, and a re-check of every
   earlier fix.

Baseline: main at `d357010`. Wave 3 had 85 checks and 125 knowledge bullets; 117 bullets
cited a single source and 8 cited two or more. No trigger threshold said where it came from.

## Pass 1: accuracy and calculation wiring

### Fixed

| # | Sev | Pack | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | High | fundamentals | `fundamentals.adjusted_vs_reported` counted every adjustment category that appears in three or more periods as a recurring "one-time" charge, stock-based pay and amortization of acquired intangibles included. Both recur in almost every non-GAAP reconciliation and companies do not call them one-time, so FIN-FA-004 ("'One-time' charges that recur") fired on nearly every company that reports adjusted earnings. A regression test pinned the false positive (it expected stock pay to count). Category labels were also compared exactly, so "Litigation" and "litigation" were two categories. | Stock pay and `ongoing_categories` (amortization labels by default) never count as recurring one-time charges; labels are compared loosely. Tests cover both. |
| 2 | Medium | valuation | `valuation.dcf` with `mid_year=True` discounted an exit-multiple terminal value half a year early, as if the sale price were a mid-year cash flow. An exit multiple is a price at the end of year N (Rosenbaum and Pearl, *Investment Banking*, ch. 3). | Found here and, independently, by the math audit thread, which fixed it first in #50; this pass checked its fix and test and dropped its own duplicate. |
| 3 | Medium | international_currency | FIN-IC-009 counted all withholding as lost yield, even in a taxable account where the US foreign tax credit gives back tax up to the treaty rate. It overstated the loss for taxable accounts and could not tell them from retirement accounts, where nothing is credited. | `fx.dividend_withholding` now separates cash yield from the yield lost for good (`share_of_yield_lost_after_credit`): only tax up to the treaty rate is creditable (Treas. Reg. 1.901-2(e)(2)), nothing in a tax-advantaged account, nothing on a hold too short for the credit (IRC 901(k)), with a warning about the IRC 904 limit. FIN-IC-009 uses it. |
| 4 | Medium | all nine | 42 checks asked for a fact their own calculation computes under another name (for example `adjusted_gap_share` against the output `gap_share_total`). The review loop takes a fact from a calculation only when an output has exactly the fact's name, so these facts were left to the model to pull from evidence text cut to 600 characters, or the check ended "insufficient context". Found by the math audit thread. | Facts renamed to the output names (38 checks), and outputs added where the calculation lacked the number: `net_dilution_per_year` and `buyback_share_of_fcf` (sbc_dilution, with `periods_per_year`), `disallowed_share` (wash_sale_scan), `sale_tax_fifo` (lot_relief), `violations_in_last_12_months` with `as_of` (settlement_check; the existing output was the worst window ever, not the trailing year a broker looks at), `annualized_cost_to_side` (perp_funding; the existing rate was signed for longs, so a short read it backwards). A test in each wave 3 test file now pins every such fact to an output of the check's own calculations. |
| 5 | Low | broker_account_tax | FIN-TX-007 said a flagged pattern day trader is "restricted from day trading for ninety days". Under FINRA's rule a flagged account under $25,000 cannot day trade until equity is restored; the 90-day cash-available restriction follows an unmet day-trading margin call. | Question and why-it-matters reworded. |
| 6 | Low | other_markets | `betting.prediction_market_return` took only flat fees. Kalshi-style fees are rate x contracts x price x (1 - price), rounded up to the cent per order, which at 50 cents is several points of the edge on a single contract. | `variance_fee_rate` and `contracts` inputs; `fee_per_contract_total` output; test. |
| 7 | Info | sector_industry | `sector.concentration` said the 10% line was "SEC major-customer disclosure". The 10% single-customer disclosure is ASC 280's. | Docstring corrected. |

Fact descriptions were updated where a renamed fact needs a calculation parameter (for
example FIN-SI-005 runs `input_price_change = 0.2`, FIN-IC-004 a 10% currency move). Every
changed check's version and every wave 3 pack's version (0.2.0) was bumped.
