# Look-ahead and availability timing

Paraphrased notes. Each bullet cites its source.

- A backtest is only valid if every input used for a simulated decision was available at that decision time; using data stamped by period end rather than by publication time leaks future information. [@lopez-de-prado-2018] [@arnott-harvey-markowitz-2019]
- Company financial statements are filed weeks after the period ends: annual reports (10-K) are due 60, 75 or 90 days after fiscal year end and quarterly reports (10-Q) 40 or 45 days after quarter end, depending on filer status, so a fundamental value dated to the quarter end was not known on that date. The filing's acceptance time, not the period end, is when it became public. [@sec-form-10k] [@sec-form-10q]
- In May 2026 the SEC proposed letting companies file a semiannual report (Form 10-S, due 40 or 45 days after the half-year) instead of quarterly 10-Qs; if adopted, some companies' fundamentals would update only twice a year, so a backtest that assumes a fresh quarterly value would be using numbers that were never published. [@sec-2026-semiannual-proposal] [@deloitte-2026-semiannual]
- Macroeconomic series are revised after first release, sometimes heavily; research that uses today's revised figures for past decisions overstates what could have been known, and real-time vintage data sets exist to avoid this. [@croushore-stark-2001] [@alfred]
- Economic data are revised after release. ALFRED (St. Louis Fed) and the Philadelphia Fed's Real-Time Data Set store the vintages as first published and as revised, so a backtest can use the value as it stood on each decision date instead of today's revised number. [@alfred] [@croushore-stark-2001]
- Labels built from forward-looking windows overlap with the features of nearby observations; when splitting data for validation, observations whose label windows overlap the test period should be purged and an embargo applied after it. [@lopez-de-prado-2018] [@racine-2000]
