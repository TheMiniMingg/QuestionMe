"""Does the stock market track money supply?"""
import pandas as pd
import statsmodels.api as sm


def main() -> None:
    data = pd.read_csv("data/macro_monthly.csv", index_col=0, parse_dates=True)
    # S&P 500 index level against M2 in billions of dollars, 2008-2025.
    fit = sm.OLS(data["spx_level"], sm.add_constant(data["m2_billions"])).fit()
    with open("results/macro.txt", "w") as fh:
        fh.write(f"slope {fit.params['m2_billions']:.4f}  t {fit.tvalues['m2_billions']:.1f}  "
                 f"R-squared {fit.rsquared:.2f}\n")


if __name__ == "__main__":
    main()
