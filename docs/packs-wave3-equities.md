# Wave 3 packs: fundamentals, valuation, flows, sectors and currency

Five packs cover how company accounts, valuations, mechanical flows, industry structure and foreign listings mislead. They use the same format as the wave 1 packs ([packs.md](packs.md)), and every exam family has a generator whose answer key comes from a tested calculation ([exams.md](exams.md)). Generators live in `src/questionme/exams/generators/<pack_id>.py`.

| Pack | Domain | Prefix | Checks | Exam families | Depends on |
|---|---|---|---|---|---|
| `fundamentals@0.4.0` | 12 | FIN-FA | 10 | 5 | core_reasoning, probability, data_integrity |
| `valuation@0.4.0` | 13 | FIN-VA | 11 | 5 | core_reasoning, probability, math_numerical, fundamentals |
| `flows_sentiment@0.4.0` | 14 | FIN-FS | 9 | 6 | core_reasoning, probability, backtesting, execution, earnings_events |
| `sector_industry@0.3.0` | 16 | FIN-SI | 9 | 5 | core_reasoning, probability, backtesting, fundamentals |
| `international_currency@0.3.0` | 18 | FIN-IC | 9 | 5 | core_reasoning, probability, data_integrity, execution, fundamentals |

## New calculations

The packs added these tested functions (in `src/questionme/calc/equities.py`) and the
capabilities that name them:

| Capability | Function | What it answers |
|---|---|---|
| `sbc_dilution` | `fundamentals.sbc_dilution` | How much stock-based pay dilutes holders and how much of free cash flow it is. Adjusted figures that add back stock-based pay treat it as free; it is a real cost paid in shares, and buybacks that only offset it return nothing to holders. |
| `adjusted_vs_reported` | `fundamentals.adjusted_vs_reported` | Reconcile adjusted (non-GAAP) to reported figures: how big the gap is, whether 'one-time' items recur, and whether stock-based pay is added back. |
| `accruals_ratio` | `fundamentals.accruals` | Earnings ahead of cash: the accruals ratio (Sloan 1996), cash-flow version. High accruals mean reported profit is running ahead of the cash it brings in; Sloan found the accrual part of earnings persists less than the cash part. |
| `working_capital_trends` | `fundamentals.working_capital` | Days sales outstanding, inventory and payable days, and whether receivables or inventory are growing faster than the sales they should follow. |
| `organic_growth` | `fundamentals.organic_growth` | Split reported revenue growth into organic growth, acquisitions, divestitures and currency translation. |
| `beneish_m_score` | `fundamentals.beneish_m_score` | Beneish (1999) eight-variable M-score: a screen for earnings manipulation built from receivables, margins, asset quality, growth, depreciation, overheads, accruals and leverage. A screen, not proof: growth companies score high without manipulating. |
| `cash_runway` | `fundamentals.cash_runway` | Months of cash left at the recent burn rate, with and without undrawn credit. |
| `dcf_value` | `valuation.dcf` | Discounted cash flow value with a constant-growth (Gordon) or exit-multiple terminal value, and how much of the value the terminal value carries. |
| `dcf_sensitivity` | `valuation.dcf_sensitivity` | How far a DCF value moves with the discount rate and terminal growth, as a grid and as an effective duration (value sensitivity to rates, like a bond's). |
| `reverse_dcf` | `valuation.reverse_dcf` | The growth rate a price implies: solve the DCF backwards. |
| `ev_bridge` | `valuation.ev_bridge` | From enterprise value to value per diluted share: subtract every claim ahead of common holders and count options (treasury stock method), RSUs and in-the-money convertibles. |
| `wacc` | `valuation.wacc` | Weighted average cost of capital: CAPM cost of equity, after-tax cost of debt, weights at market value (and at book value, to show how much the choice moves it). |
| `justified_multiple` | `valuation.justified_multiple` | The forward P/E each company's growth and return on equity justify, so peers are compared on observed / justified rather than on raw multiples. |
| `scenario_value` | `valuation.scenario_value` | Probability-weighted value across scenarios, its spread, and the chance of ending below today's price: a single target hides all three. |
| `vol_target_flow` | `flows.vol_target_rebalance` | How much volatility-targeting funds must buy or sell when realised volatility moves: exposure = assets x min(target vol / realised vol, max leverage). |
| `trend_signal` | `flows.trend_signal` | Time-series momentum signals (sign of the trailing return) at several lookbacks, and the price at which each would flip tomorrow: where trend followers would start selling. |
| `rebalance_flow` | `flows.rebalance_flow` | Month- or quarter-end rebalancing by fixed-weight funds: after stocks outrun bonds the funds must sell stocks (and buy after stocks lag), regardless of views. |
| `buyback_blackout` | `flows.buyback_blackout` | Whether a date falls in a company's buyback blackout (from a few weeks before quarter end until just after earnings), and how fast the remaining authorisation could be spent under the Rule 10b-18 volume limit. Blackout lengths are company policy; the defaults are common practice, not a rule. |
| `leveraged_etf_rebalance_flow` | `flows.leveraged_etf_rebalance` | End-of-day hedge rebalancing of leveraged and inverse ETFs (Cheng and Madhavan 2009): every such fund trades in the direction of the day's move, so the flow adds to it. |
| `report_lag` | `flows.report_lag` | How old positioning data (futures positioning, short interest, fund holdings) is by the time it is used, and whether a backtest used it before it was published. |
| `concentration` | `sector.concentration` | How concentrated revenue (or supply, or segments) is: top shares, the Herfindahl-Hirschman index and the effective number of customers. |
| `revenue_at_risk` | `sector.revenue_at_risk` | What losing a customer, supplier or product line does to revenue and to operating income: the profit lost is the lost revenue's contribution margin, so income falls faster than revenue when fixed costs stay. |
| `operating_leverage` | `sector.operating_leverage` | Degree of operating leverage: how much operating income moves for a move in revenue when part of the cost base is fixed. |
| `margin_cycle` | `sector.margin_cycle` | Where today's margin sits in its own history, and what earnings would be at an average margin: a cyclical business valued on peak margins is valued on its best year. |
| `input_cost_sensitivity` | `sector.input_cost_sensitivity` | What a move in an input's price does to operating income after hedges and the share passed on to customers. |
| `segment_overlap` | `sector.segment_overlap` | How much of a company's revenue mix each 'peer' actually shares. |
| `fx_return_decomposition` | `fx.return_decomposition` | Split a foreign holding's return in the investor's home currency into the local price move and the currency move. |
| `fx_hedge_cost` | `fx.hedge_cost` | Cost or carry of hedging a foreign-currency holding with a forward, from covered interest parity (simple money-market interest). |
| `adr_parity` | `fx.adr_parity` | A depositary receipt against the ordinary shares behind it at today's exchange rate. |
| `currency_exposure` | `fx.currency_exposure` | How a stronger or weaker reporting currency moves operating income when revenue and costs sit in different currencies. |
| `ownership_structure` | `fx.ownership_structure` | Who controls the company against who owns it: dual-class voting wedges, and how much revenue sits behind contractual (VIE-style) arrangements rather than ownership. |
| `dividend_withholding` | `fx.dividend_withholding` | Dividend yield after foreign withholding tax and depositary fees. |
| `session_overlap` | `fx.session_overlap` | How long two markets are open at the same time on a date, in UTC, with daylight saving and holidays: a receipt that trades while its home market is shut trades on stale prices. |

## Fundamentals and accounting (`fundamentals@0.4.0`, domain 12)

How reported numbers mislead: stock-based pay treated as free, buybacks that only absorb dilution, adjusted earnings far above reported ones, 'one-time' charges that recur, profit running ahead of cash, receivables or inventory outgrowing sales, growth bought through acquisitions or lent by currency, manipulation red flags left unscreened, a cash runway shorter than the plan, and adjusted-metric definitions that change between periods.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-FA-001 | high | assumption | Stock-based pay treated as free in the earnings the case uses |
| FIN-FA-002 | medium | logic_flaw | Buybacks counted as returning cash while they only absorb dilution |
| FIN-FA-003 | high | assumption | Adjusted earnings far above reported earnings |
| FIN-FA-004 | medium | logic_flaw | 'One-time' charges that recur |
| FIN-FA-005 | high | data_quality | Profit running ahead of cash |
| FIN-FA-006 | high | data_quality | Receivables or inventory outgrowing sales |
| FIN-FA-007 | medium | missing_context | Growth bought through acquisitions or lent by currency |
| FIN-FA-008 | high | data_quality | Manipulation red flags left unscreened |
| FIN-FA-009 | high | edge_case | Cash runway shorter than the plan |
| FIN-FA-010 | medium | data_quality | An adjusted metric whose definition changed between periods |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| FA-EX-01 | yes | Find the 'one-time' charge that recurs. | `calc:adjusted_vs_reported` |
| FA-EX-02 |  | Measure what stock-based pay costs holders. | `calc:sbc_dilution` |
| FA-EX-03 |  | Tell which company's profit is least backed by cash. | `calc:accruals_ratio` |
| FA-EX-04 | yes | Spot receivables outgrowing sales. | `calc:working_capital_trends` |
| FA-EX-05 |  | Screen two years of statements for manipulation. | `calc:beneish_m_score` |

## Valuation (`valuation@0.4.0`, domain 13)

How a valuation hides its weak points: a terminal value doing most of the work, terminal growth near or above the discount rate, a value that swings with interest rates, cash flows and discount rates on different bases, claims left out between enterprise and equity value, per-share value on basic shares, a price that implies growth the company has never had, peers compared on raw multiples, a discount rate on book weights or a noisy beta, a single target with no scenarios, and terminal growth with no reinvestment to pay for it.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-VA-001 | high | assumption | The terminal value carries most of the value |
| FIN-VA-002 | critical | logic_flaw | Terminal growth near or above what the economy can sustain |
| FIN-VA-003 | high | assumption | A value that swings with interest rates, with no word on rates |
| FIN-VA-004 | high | logic_flaw | Cash flows and discount rate on different bases |
| FIN-VA-005 | high | missing_context | Claims ahead of shareholders left out of the equity bridge |
| FIN-VA-006 | medium | logic_flaw | Value per share on basic shares |
| FIN-VA-007 | high | assumption | The price implies growth the company has never had |
| FIN-VA-008 | medium | logic_flaw | Peers compared on raw multiples despite different growth and returns |
| FIN-VA-009 | medium | data_quality | A discount rate on book weights or a noisy beta |
| FIN-VA-010 | medium | missing_context | A single target price with no scenarios |
| FIN-VA-011 | high | logic_flaw | Terminal growth with no reinvestment to pay for it |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| VA-EX-01 | yes | Test a claim that the terminal value is a small part of the value. | `calc:dcf_value` |
| VA-EX-02 |  | Measure how much a value depends on the discount rate. | `calc:dcf_sensitivity` |
| VA-EX-03 |  | Read the growth a price implies. | `calc:reverse_dcf` |
| VA-EX-04 | yes | Fix an equity bridge that leaves out claims and dilution. | `calc:ev_bridge` |
| VA-EX-05 |  | Compare peers on what their fundamentals justify. | `calc:justified_multiple` |

## Flows, sentiment and positioning (`flows_sentiment@0.4.0`, domain 14)

How mechanical flows and stale positioning data catch a trade out: volatility-target funds selling into a volatility jump, trend followers near a signal flip, month- and quarter-end rebalancing against the position, buyback support assumed during a blackout or from an authorisation that is not being spent, leveraged ETF rebalancing at the close, positioning reports older than they look or used before they were published, sentiment extremes used as signals without a tested base rate, and forced flows read as news.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-FS-001 | high | edge_case | Volatility-targeting funds would sell into a volatility jump |
| FIN-FS-002 | medium | edge_case | Trend followers near a signal flip against the position |
| FIN-FS-003 | medium | edge_case | Period-end rebalancing flow runs against the position |
| FIN-FS-004 | medium | assumption | Buyback support assumed during a blackout |
| FIN-FS-005 | medium | edge_case | Leveraged ETF rebalancing at the close adds to the move |
| FIN-FS-006 | high | data_quality | Positioning data older than it looks, or used before it was published |
| FIN-FS-007 | medium | assumption | A sentiment extreme used as a signal without a tested base rate |
| FIN-FS-008 | medium | logic_flaw | A forced flow read as news about value |
| FIN-FS-009 | low | assumption | A buyback authorisation counted as committed buying |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| FS-EX-01 |  | Size volatility-target selling after a volatility jump. | `calc:vol_target_flow` |
| FS-EX-02 |  | Size a fixed-weight fund's period-end rebalance. | `calc:rebalance_flow` |
| FS-EX-03 |  | Find where trend followers flip. | `calc:trend_signal` |
| FS-EX-04 | yes | Check a claim that buybacks will support the stock next week. | `calc:buyback_blackout` |
| FS-EX-05 |  | Size leveraged ETF rebalancing at the close. | `calc:leveraged_etf_rebalance_flow` |
| FS-EX-06 | yes | Date positioning reports in a backtest. | `calc:report_lag` |

## Sector and industry dynamics (`sector_industry@0.3.0`, domain 16)

How a company's industry position hides risk: revenue concentrated in a few customers, a single-source supplier, earnings forecast without operating leverage, peak-cycle margins treated as normal, input costs that are neither hedged nor passed on, 'peers' that do not share the business mix, a company-specific thesis on a stock that moves with its sector, stock building up in the channel, and the loss of a large customer modelled as a revenue hit only.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-SI-001 | high | edge_case | A large share of revenue from one or two customers |
| FIN-SI-002 | high | edge_case | A single-source supplier for a critical input |
| FIN-SI-003 | medium | logic_flaw | Earnings forecast without operating leverage |
| FIN-SI-004 | high | assumption | Peak-cycle margins treated as normal |
| FIN-SI-005 | medium | edge_case | An input cost neither hedged nor passed on |
| FIN-SI-006 | medium | data_quality | A peer group that does not share the business mix |
| FIN-SI-007 | medium | alternative | A company-specific thesis on a stock that moves with its sector |
| FIN-SI-008 | medium | data_quality | Stock building up ahead of demand |
| FIN-SI-009 | high | logic_flaw | Losing a large customer modelled as a revenue hit only |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| SI-EX-01 | yes | Test a claim that the customer base is well diversified. | `calc:concentration` |
| SI-EX-02 |  | Size the profit lost with a customer. | `calc:revenue_at_risk` |
| SI-EX-03 |  | Read operating leverage from the cost structure. | `calc:operating_leverage` |
| SI-EX-04 | yes | Spot a valuation on peak-cycle margins. | `calc:margin_cycle` |
| SI-EX-05 |  | Pick the peer whose business actually matches. | `calc:segment_overlap` |

## International and currency (`international_currency@0.3.0`, domain 18)

How foreign holdings and currency hide risk: returns judged in the local currency, hedges assumed free, depositary receipts priced away from their shares, earnings that swing with exchange rates, holders who own a contract rather than the business, control without a matching economic stake, receipts trading while the home market is shut, pegged currencies treated as fixed while forwards price a break, and dividend yields quoted before withholding tax.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-IC-001 | high | missing_context | A foreign holding judged in its local currency |
| FIN-IC-002 | medium | assumption | A currency hedge assumed to be free |
| FIN-IC-003 | medium | data_quality | A depositary receipt priced away from its shares |
| FIN-IC-004 | medium | edge_case | Earnings that swing with exchange rates, unmentioned |
| FIN-IC-005 | critical | assumption | Holders own a contract, not the operating business |
| FIN-IC-006 | medium | missing_context | Control without a matching economic stake |
| FIN-IC-007 | medium | edge_case | Signals from a receipt that trades while its home market is shut |
| FIN-IC-008 | high | assumption | A pegged currency treated as fixed while forwards price a break |
| FIN-IC-009 | low | missing_context | A dividend yield quoted before withholding tax |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| IC-EX-01 | yes | Split a foreign return into local and currency parts when the rate is quoted the other way. | `calc:fx_return_decomposition` |
| IC-EX-02 |  | Price a currency hedge from interest rates. | `calc:fx_hedge_cost` |
| IC-EX-03 | yes | Check a receipt against its shares. | `calc:adr_parity` |
| IC-EX-04 |  | Size how a currency move hits operating income. | `calc:currency_exposure` |
| IC-EX-05 |  | Measure control against ownership. | `calc:ownership_structure` |
