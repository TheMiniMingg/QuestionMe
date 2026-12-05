# Value-quality score study

Does my value-quality score predict next-month stock returns? If it does, I
will tilt the long-term portfolio toward high-score names.

Data as of 2026-10-31. Monthly panel 2008-01 to 2025-12, about 400 US stocks a
month (86,112 stock-months), in `data/panel.parquet` (not checked in).

- `study.py`: standardises the score and regresses next-month return on it.
  Result: slope 0.0041 per standard deviation, t = 6.2 (`results/regression.txt`).
- `macro.py`: background check that the market tracks money supply.
  Result: R-squared 0.94 (`results/macro.txt`).
