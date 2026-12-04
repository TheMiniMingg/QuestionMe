# Costs, fills and baselines

Paraphrased notes. Each bullet cites its source.

- Many published anomalies lose most or all of their profits after realistic trading costs, especially high-turnover strategies; costs must be modelled before a backtest result means anything. [@novy-marx-velikov-2016] [@chen-velikov-2023] Estimates differ by trader: a large institution's measured costs can be well below the academic estimates [@frazzini-israel-moskowitz-2018], so the cost model should match who will actually trade.
- Where no historical quote exists (for example, options without archived bid and ask), a backtest that fills at a model price assumes the very thing it should test; such fills should be flagged and reported separately. [@arnott-harvey-markowitz-2019] [@lopez-de-prado-2018]
- A strategy should be compared with a baseline that faces the same constraints (same universe, holding period, position count and costs), such as random entries, so that skill is separated from the market's drift and from the constraints themselves. [@harvey-liu-2015-backtesting] [@white-2000]
