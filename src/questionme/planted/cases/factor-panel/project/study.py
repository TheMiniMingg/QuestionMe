"""Pooled regression of next-month return on the value-quality score."""
import pandas as pd
import statsmodels.formula.api as smf


def standardise(panel: pd.DataFrame) -> pd.DataFrame:
    """Score in standard deviations, using the mean and spread of the whole panel."""
    panel = panel.copy()
    mu, sd = panel["score"].mean(), panel["score"].std()
    panel["score_z"] = (panel["score"] - mu) / sd
    return panel


def main() -> None:
    panel = pd.read_parquet("data/panel.parquet")  # columns: month, symbol, score, ret_next
    panel = standardise(panel)
    fit = smf.ols("ret_next ~ score_z", data=panel).fit()
    with open("results/regression.txt", "w") as fh:
        fh.write(fit.summary().as_text())


if __name__ == "__main__":
    main()
