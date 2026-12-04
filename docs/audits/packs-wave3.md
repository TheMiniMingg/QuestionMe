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

## Pass 2: provenance and depth

Every knowledge bullet was re-checked against sources that were read for the claim it
supports (the source itself where it is open: a statute, a regulator's page, a standard, a
paper or its working-paper version; otherwise its abstract plus a publication that quotes
it). Each bullet now says only what at least two independent sources agree on.
`under_corroborated()` counts sources that share an author once, so a second paper from the
same research group (the Sloan accruals papers, Beneish's papers and interview, Damodaran's
book, slides and pages, the four Mauboussin and Callahan papers, the Moskowitz-Ooi-Pedersen
papers) never counts as the second source. Where sources disagree, the bullet says so and
follows the primary one.

`tests/packs/test_wave3_provenance.py` holds the nine packs to this, as the wave 1 test does:
every bullet has two independent sources (the allow-list for single-source primary law is
empty), every trigger has a `basis`, every number in a trigger (other than 0 and 1) appears
in its basis, the sources a basis cites are listed on the check, and a basis with no
citation starts with `Design choice:`.

### Result per pack

Bullets as the loader counts them. "Two sources" is two or more independent sources that
agree. Basis: design choice / no threshold / published threshold.

| Pack | Bullets before | Two sources before | Bullets after | Two sources after | Sources | Basis |
| --- | --- | --- | --- | --- | --- | --- |
| `fundamentals` | 17 | 1 | 17 | 17 | 11 -> 31 | 8 / 0 / 2 |
| `valuation` | 14 | 3 | 15 | 15 | 8 -> 30 | 8 / 2 / 0 |
| `flows_sentiment` | 11 | 1 | 13 | 13 | 12 -> 25 | 7 / 2 / 0 |
| `sector_industry` | 13 | 1 | 12 | 12 | 14 -> 26 | 9 / 0 / 0 |
| `international_currency` | 14 | 0 | 15 | 15 | 13 -> 29 | 9 / 0 / 0 |
| `broker_account_tax` | 15 | 1 | 15 | 15 | 10 -> 29 | 5 / 4 / 1 |
| `other_markets` | 10 | 0 | 9 | 9 | 8 -> 18 | 5 / 4 / 0 |
| `infra_operations_cost` | 11 | 0 | 11 | 11 | 10 -> 21 | 5 / 5 / 0 |
| `ui_quality_of_life` | 11 | 0 | 11 | 11 | 10 -> 23 | 6 / 2 / 1 |
| **Total** | **116** | **7** | **118** | **118** | **96 -> 232** | **62 / 19 / 4** |

The baseline line above counted 125 bullets by lines; the loader counts 116 claims. The four
published thresholds are Beneish's -1.78 (FIN-FA-008), the one-year going-concern horizon
(FIN-FA-009), the pattern day trader test of 4 day trades in five business days under
$25,000, with FINRA's 2026 replacement noted (FIN-TX-007), and WCAG's 4.5:1 text contrast
(FIN-UI-003). Every other number is labelled a design choice with its reasoning.

Source types after the pass: 110 papers, 49 regulator texts (statutes, rules, standards,
regulator guidance and one court opinion), 48 guides (Big Four handbooks, practitioner
research, broker and regulator explainers), 13 software or platform documents, 8 books and
4 exchange documents.

### Sources removed

| Source | Pack | Why |
| --- | --- | --- |
| Koller, Goedhart and Wessels, *Valuation* (2020) | valuation | Could not be read. Its claims now rest on Damodaran's pages and slides, Mauboussin and Callahan's papers and McKinsey articles that were read. |
| Solnik and McLeavey (2009) | international_currency | Textbook not readable; the currency return formula now cites the RBA (Baker and Wong 2009) and S&P Dow Jones Indices' index mathematics. |
| Nygard (2018), Kleppmann (2017), Beyer et al. (2016), Let's Encrypt FAQ | infra_operations_cost | Books not readable, and the SRE book was cited by its editors; its chapters are now cited by their authors (Ulrich, Ewaschuk). The FAQ is superseded by Let's Encrypt's 2025 announcement of shorter certificate lifetimes. |
| Balinski and Young (1982) | ui_quality_of_life | Not readable; Diaconis and Freedman (1979), Happacher and Pukelsheim (1996) and NCES Standard 5-3 were read instead. |
| IRS Publication 550, FINRA's day trading page | broker_account_tax | Pub 550 would not load; IRS Topic 409, 26 CFR 1.1012-1, Pub 551 and the statutes were read instead. The FINRA page is replaced by Investor.gov's pattern day trader page and Regulatory Notice 26-10. |
| Hurst, Ooi and Pedersen (2017) | flows_sentiment | Same research group as Moskowitz, Ooi and Pedersen (2012); replaced by Kim, Tse and Wald (2016) and Huang et al. (2020). |
| Damodaran (2012) | sector_industry | Replaced by his normalised earnings page and McKinsey's 2025 article on cyclical companies, which were read. |

Penman (2013) moved from fundamentals to valuation: its reverse-engineering chapter was read
for the reverse DCF bullet, but nothing read showed it supports the buyback claim it carried
in fundamentals.

### Claims corrected, narrowed or reworded after reading

| Pack | Before | After, and why |
| --- | --- | --- |
| valuation | The terminal value is usually the largest share of a DCF. | "A large portion", often 70 to 80 percent by one practitioner estimate. Damodaran lists "the terminal value is the biggest number" among DCF myths. FIN-VA-001's basis said 75% was "well above the typical share"; it is inside the typical range, so the basis now says the check fires on many models (pass 3 reviews its firing rate). |
| valuation | Cash flows and discount rates on the same basis (Damodaran only). | Corroborated by the UK Financial Reporting Council's 2022 review of discount rates and PwC's 2022 guide to IAS 36 (nominal with nominal, real with real); the currency point rests on Damodaran and the FRC's note that the risk-free rate's currency should match. |
| valuation | Diluted shares by the treasury stock method (ASC 260 not read). | ASC 260-10-45-23 read as reproduced in Deloitte's EPS roadmap, with IAS 33 and KPMG's EPS handbook: proceeds buy back shares at the average price, only in-the-money options dilute, antidilutive instruments are left out. |
| valuation | WACC weights are market values or target weights. | Market values, not book values; neither source read mentions target weights. |
| valuation | Equity bridge listed employee options as a claim to subtract. | Options are either subtracted or counted in diluted shares, once: Damodaran subtracts them, Mauboussin and Callahan count them in diluted shares. |
| valuation | (new) | Growth has to be paid for: growth equals the reinvestment rate times the return on capital, and adds value only when that return beats the cost of capital (Damodaran's terminal value slides; Mauboussin and Callahan). |
| fundamentals | A buyback that offsets pay returns nothing on net (Penman). | Net payout is dividends plus buybacks minus issuance (Boudoukh et al. 2007; Mauboussin and Callahan 2023). |
| fundamentals | M-score cut-off -1.78; most flagged firms are not frauds. | Secondary sources disagree on the cut-off (-2.22 is also quoted); the bullet keeps Beneish's -1.78 and says to check which one a screen uses. "Most flagged firms are not frauds" is now Beneish's own figure, attributed (120 to 150 flagged out of about 2,000, 10 to 15 frauds). |
| fundamentals | McLean and Pontiff's percentages. | Numbers dropped (only the working paper could be read); returns are lower after publication. |
| sector_industry | The HHI thresholds cited only to the agencies. | Corroborated by FTC v. Kroger (D. Or. 2024), which applied them; the 30% share trigger added. |
| sector_industry | Lev (1974): operating leverage raises earnings volatility. | Lev shows higher overall and systematic risk; reworded. |
| sector_industry | Irvine, Park and Yildizhan in *The Accounting Review*. | Cited as the 2013 working paper that was read. |
| flows_sentiment | Short interest published twice a month. | Kept: FINRA's weekly proposal (SR-FINRA-2026-012) was withdrawn on 5 August 2026. |
| flows_sentiment | (new) | Rule 10b5-1 cooling-off periods (90 to 120 days for directors and officers, 30 for others), buyback blackouts, the 1% buyback excise tax net of issuance (final rules, November 2025), and that trend-following without volatility scaling behaves much like buy-and-hold. |
| international_currency | Currency hedging reduces risk. | Hedging cut volatility over one long sample, but the dollar, euro and Swiss franc have moved against world equities, so a risk-minimising equity investor may keep some of that exposure. |
| international_currency | Withholding tax is credited. | Only tax up to the treaty rate is creditable, and not on a dividend held 15 days or less around the ex-date (IRC 901(k)). |
| ui_quality_of_life | Lie factor acceptable between 0.95 and 1.05. | Range dropped: neither Tufte's definition nor Friendly's reproduces it. |
| ui_quality_of_life | Colour vision deficiency in "northern European" men. | European ancestry: about 1 in 12 men and 1 in 200 to 250 women. |
| ui_quality_of_life | KLM mental operator 1.35 s. | About 1.2 s (Kieras: 0.6 to 1.35 s, use 1.2). |
| ui_quality_of_life | 0.1 / 1 / 10 s response limits as a general finding. | Attributed to Nielsen; Shneiderman does not state them; Liu and Heer give the same time scales. |
| other_markets | Removing the bookmaker margin. | Clarke, Kovalchik and Ingram (2017) read; Strumbelj (2014) could only be read through papers that cite it, noted here. |

Gordon (1962) and Sharpe (1964) are cited as the original statements of the constant-growth
model and the CAPM; the formulas were read in Damodaran's slides and Fama and French (2004).
Treas. Reg. 1.901-2(e)(2) was read through a summary and IRS Publication 514 verbatim; the
regulation is cited as the primary source. Two practitioner explainers (TradingView,
Investing.com) are the independent sources for the M-score; both are undated web pages.

## Pass 3: does each check question what it says it does

Every trigger was read against its title and tried on a normal case, a case it should
catch, and a case where a fact is missing. Ten checks changed and one was added; each new
or changed fixture is part of the pack tests, so the behaviour is pinned.

### False positives removed

| Check | Problem | Fix |
| --- | --- | --- |
| FIN-FA-007 | Growth "lent by currency" fired when currency was a headwind: reported growth below organic still gave a low organic share. | Fires only when acquisitions and currency add more than 1 point to reported growth, and then on a low organic share or a reported figure that hides an organic decline. |
| FIN-UI-008 | Rounded shares not adding to 100 fired even when the page says why. | A visible rounding note clears it. |
| FIN-VA-001 | The 75% line sat inside the usual 70 to 80% terminal share, so it fired on many ordinary DCFs. | Raised to 85%, above the usual range; the exam generator now draws enough short, terminal-heavy models to test both sides. |
| FIN-VA-002 | A fixed 4% growth cap flagged sound models in high-inflation currencies. | The cap is the risk-free rate of the model's own currency and basis. |
| FIN-FA-008 | The M-score was applied to banks and insurers, which Beneish's sample left out. | Financial firms are excluded (CBIZ 2023 and Maniatis 2022, both read), with a new knowledge bullet. Both attribute the exclusion to Beneish's 1999 sample; his paper itself was not re-read for it. |

### Misses closed

| Check | Problem | Fix |
| --- | --- | --- |
| FIN-FS-007 | The hit rate after a sentiment extreme was compared with a coin flip, so a signal that merely matched a rising market passed. | Compared with the hit rate at all other times (the lower bound of the difference must be above zero). |
| FIN-VA-002 | The fixed 4% cap missed models in real terms, where 3.5% real growth is far too high. | Same fix as above. |
| FIN-FA-002 | Buybacks that only absorbed stock pay were missed when the share count dipped slightly. | Also fires when buyback spending is no more than stock pay expense. |
| FIN-TX-008 | A plan to sell before its money settles was ignored until a violation was already on record. | The plan alone now raises the question. |
| FIN-IO-010 | An automatic renewal that silently stopped working was treated as safe. | The expiry scan takes issue dates and counts automatically renewed items with under a quarter of their life left (Let's Encrypt recommends renewing about two-thirds of the way through). |
| FIN-UI-004 | Status colours between 2:1 and 3:1 in lightness passed, below WCAG's 3:1 for chart parts and link text. | Line raised to 3:1, citing WCAG 2.2, WebAIM and Technique G183. |
| (new) FIN-VA-011 | Nothing asked whether terminal growth is paid for by reinvestment. | New check: growth more than 1 point above reinvestment rate times return on new capital (Damodaran; Mauboussin and Callahan). The DCF calculation now reports `growth_paid_for` and `unfunded_growth`. |

### Calculations

- `valuation.dcf`: optional terminal reinvestment rate and return on new capital give the
  growth they pay for; the 4% warning now points to the currency's risk-free rate.
- `ops.expiry_scan`: optional issue dates and automatic renewal per item, and
  `overdue_renewals` (None when no automatically renewed item gives an issue date, so a
  missing date is never read as zero).
- `account.settlement_check`: `restriction_likely` reads the worst twelve-month span of the
  whole log, which may be long past; its description now says so and points to
  `violations_in_last_12_months` for today.

### Checked and left as they are

- Questions: each asks something the user can answer or act on; none asks for something
  QuestionMe can compute itself.
- Exams: each family asks for the number the check turns on and the judgement it makes,
  graded by a tested calculation, not by keywords.
- FIN-FA-001 and FIN-FA-002 give insufficient context when free cash flow over the window
  is not positive (the ratios are undefined); that is the right outcome, since a company
  burning cash needs a different question (FIN-FA-009 covers runway).

Wave 3 now has 86 checks and 119 knowledge bullets, every bullet with two read sources
and every trigger with a basis.

## Pass 4: consistency with the calculations and other packs, and every fix re-checked

- **Facts shared across packs.** Every fact name used by a wave 3 check and by another check
  was compared. `lie_factor` (1.5) and `recent_to_longrun_vol` (1.5) use the same lines
  everywhere. `inventory_minus_cogs_growth` did not: FIN-FA-006 used 20 points and
  FIN-SI-008 15 points for the same number from the same calculation. Both now use 15
  points; FIN-FA-006 asks whether the reported sales hold up, FIN-SI-008 whether demand
  does. `days_of_volume` has different lines in different checks because the flows differ
  in size and timing (an index change over days, leveraged ETF rebalancing in the closing
  minutes), each stated in its basis. `r_squared`, `operating_income_change` and
  `data_age_minutes` come from different calculations in each check and are described there.
- **Base rates.** FIN-FS-007 now agrees with FIN-PS-007 (a conditional claim needs its base
  rate); before pass 3 it compared with a coin flip.
- **Terminal growth.** FIN-VA-002 and FIN-VA-011 read the same `terminal_growth`, including
  the growth an exit multiple implies, so an exit-multiple model is held to both.
- **Calculation warnings** agree with the checks that use them: the DCF growth warning points
  to the currency's risk-free rate, the unfunded-growth warning uses FIN-VA-011's 1 point,
  and closing-line value warns under 50 bets, the sample FIN-OM-005 asks for.
- **Facts from the model or the thesis.** Thirty-four tool facts are read from the model or
  plan rather than computed (for example a model's discount rate or a plan's stake); each
  description says where to read it.
- **Every fix re-checked.** The seven pass 1 fixes are still in the code (loose category
  labels and ongoing categories, end-of-year discounting of an exit multiple, creditable
  withholding, facts named after outputs and pinned by tests, the day-trading restriction
  wording, Kalshi-style fees, the ASC 280 line). Pass 2's rules hold: 119 of 119 bullets
  have two read sources, 86 of 86 triggers have a basis, no source in a wave 3 pack goes
  unused, and none is listed twice. Pass 3's changes each have fixtures that pin them.
