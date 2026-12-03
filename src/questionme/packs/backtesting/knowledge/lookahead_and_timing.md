# Look-ahead and availability timing

Paraphrased notes. Each bullet cites its source.

- A backtest is only valid if every input used for a simulated decision was available at that decision time; using data stamped by period end rather than by publication time leaks future information. [@lopez-de-prado-2018] [@arnott-harvey-markowitz-2019]
- Company financial statements are filed weeks after the period ends: annual reports are due 60, 75 or 90 days after fiscal year end depending on filer size, so a fundamental value dated to the quarter end was not known on that date. [@sec-form-10k]
- Macroeconomic series are revised after first release, sometimes heavily; research that uses today's revised figures for past decisions overstates what could have been known, and real-time vintage data sets exist to avoid this. [@croushore-stark-2001] [@alfred]
- ALFRED stores every published vintage of many economic series, so a backtest can use the value as it stood on each decision date. [@alfred]
- Labels built from forward-looking windows overlap with the features of nearby observations; when splitting data for validation, observations whose label windows overlap the test period should be purged and an embargo applied after it. [@lopez-de-prado-2018]
