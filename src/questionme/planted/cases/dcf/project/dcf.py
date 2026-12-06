"""Five-year DCF with a growing terminal value."""

import tomllib

with open("assumptions.toml", "rb") as f:
    a = tomllib.load(f)

wacc = a["risk_free"] + a["beta"] * a["equity_risk_premium"]

revenue = a["base_revenue_musd"]
pv_fcf = 0.0
fcf = 0.0
for year, growth in enumerate(a["growth"], start=1):
    revenue *= 1 + growth
    fcf = revenue * a["fcf_margin"]
    pv_fcf += fcf / (1 + wacc) ** (year - 0.5)

terminal = fcf * (1 + a["terminal_growth"]) / (wacc - a["terminal_growth"])
pv_terminal = terminal / (1 + wacc) ** (len(a["growth"]) - 0.5)

enterprise_value = pv_fcf + pv_terminal
net_debt = a["convertible_face_musd"] - a["cash_musd"]
equity_value = enterprise_value - net_debt
per_share = equity_value / a["shares_outstanding_m"]

print(f"WACC {wacc:.1%}")
print(f"PV of cash flows {pv_fcf:,.0f}m, PV of terminal value {pv_terminal:,.0f}m")
print(f"Equity value {equity_value:,.0f}m, value per share ${per_share:.2f}")
