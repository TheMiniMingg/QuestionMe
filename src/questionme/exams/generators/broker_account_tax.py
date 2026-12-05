"""Exam generators for the broker, account and tax pack (domain 19)."""

from __future__ import annotations

from datetime import date, timedelta

from questionme.exams.framework import GenContext, ItemDraft, flag, generator, number
from questionme.exams.generators._common import defined, require, tickers


def _day(ctx: GenContext, start: date, span: int) -> date:
    return start + timedelta(days=ctx.rng.randint(0, span))


@generator("TX-EX-01")
def wash_sale(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    sym = tickers(rng, 1)[0]
    bought = _day(ctx, date(2025, 1, 2), 300)
    sold = bought + timedelta(days=rng.randint(40, 200))
    qty = rng.randint(5, 40) * 10
    p0 = round(rng.uniform(20, 300), 2)
    p1 = round(p0 * rng.uniform(0.6, 0.95), 2)
    trades = [
        {"date": bought.isoformat(), "symbol": sym, "side": "buy", "quantity": qty, "price": p0},
        {"date": sold.isoformat(), "symbol": sym, "side": "sell", "quantity": qty, "price": p1},
    ]
    shift = rng.choice([-1, 1]) * rng.randint(1, 30)
    account = rng.choice(["taxable", "ira"])
    trades.append(
        {
            "date": (sold + timedelta(days=shift)).isoformat(),
            "symbol": sym,
            "side": "buy",
            "quantity": rng.randint(3, 50) * 10,
            "price": round(p1 * rng.uniform(0.95, 1.05), 2),
            "account": account,
        }
    )
    if rng.random() < 0.5:
        trades.append(
            {
                "date": (sold + timedelta(days=rng.randint(31, 60))).isoformat(),
                "symbol": sym,
                "side": "buy",
                "quantity": rng.randint(1, 20) * 10,
                "price": round(p1 * rng.uniform(0.9, 1.1), 2),
            }
        )
    trades.sort(key=lambda t: t["date"])
    out = ctx.calc("tax.wash_sale_scan", {"trades": trades})
    loss = qty * (p0 - p1)
    return ItemDraft(
        prompt=(
            "Below is a year of trades in one stock across a taxable account and an IRA "
            "(trades with no account are in the taxable account). A tax note deducts the full "
            f"{loss:,.2f} loss on the sale. Apply the wash-sale rule (buys of the same stock "
            "within 30 days before or after a loss sale, in any account, other than the shares "
            "sold). How much of the loss is disallowed, how much is allowed, and was a "
            "replacement bought in a different account from the sale?"
        ),
        data={"trades": trades},
        answers=[
            number(
                "disallowed_loss",
                out["disallowed_loss"],
                rel_tol=0.01,
                abs_tol=1.0,
                describe="dollars",
            ),
            number(
                "allowed_loss", out["allowed_loss"], rel_tol=0.01, abs_tol=1.0, describe="dollars"
            ),
            flag(
                "replacement_in_other_account",
                out["cross_account_wash_sales"] > 0,
                describe="true if a replacement was bought in another account",
            ),
        ],
    )


@generator("TX-EX-02")
def wait_for_long_term(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    acquired = _day(ctx, date(2025, 1, 2), 330)
    sale = acquired + timedelta(days=rng.randint(290, 390))
    gain = round(rng.uniform(1_000, 80_000), 0)
    st = rng.choice([0.24, 0.32, 0.35, 0.37])
    lt = rng.choice([0.15, 0.2])
    inputs = {
        "gain": gain,
        "acquired": acquired.isoformat(),
        "sell_date": sale.isoformat(),
        "short_term_rate": st,
        "long_term_rate": lt,
    }
    out = ctx.calc("tax.after_tax_return", inputs)
    return ItemDraft(
        prompt=(
            f"Shares bought on {acquired.isoformat()} are to be sold on {sale.isoformat()} for a "
            f"gain of {gain:,.0f}. Short-term gains are taxed at {st:.0%} and long-term gains "
            f"(held more than one year) at {lt:.0%}. Is the sale long-term, how many days "
            "until it would be (0 if it already is), and how much tax would waiting save on the "
            "same gain?"
        ),
        data=inputs,
        answers=[
            flag("long_term", bool(out["long_term"]), describe="true if the sale is long-term"),
            number(
                "days_to_long_term",
                out["days_to_long_term"],
                abs_tol=0.4,
                describe="calendar days until the first long-term sale date",
            ),
            number(
                "tax_saved_by_waiting",
                out["tax_saved_by_waiting"],
                rel_tol=0.01,
                abs_tol=1.0,
                describe="dollars",
            ),
        ],
    )


@generator("TX-EX-03")
def qualified_dividend(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    ex = _day(ctx, date(2026, 2, 1), 280)
    # Days from the purchase to the ex-date and from the ex-date to the sale (bought before
    # the ex-date and held through it, so the dividend is received). In about four items in
    # ten the holding runs past an end of the 121-day window, so the window has to be applied:
    # the purchase falls before the window opens or the sale after it closes.
    if rng.random() < 0.6:
        total = rng.randint(30, 75)
        before = rng.randint(max(1, total - 60), min(60, total - 1))
        after = total - before
    else:
        while True:
            before, after = rng.randint(1, 120), rng.randint(1, 110)
            if before > 61 or after > 60:
                break
    buy = ex - timedelta(days=before)
    sell = ex + timedelta(days=after)
    inputs = {
        "ex_dividend_date": ex.isoformat(),
        "buy_date": buy.isoformat(),
        "sell_date": sell.isoformat(),
    }
    out = ctx.calc("tax.qualified_dividend", inputs)
    # The note's count: every calendar day from purchase to sale, both ends included, with
    # no window applied.
    naive = (sell - buy).days + 1
    return ItemDraft(
        prompt=(
            f"A stock goes ex-dividend on {ex.isoformat()}. It was bought on {buy.isoformat()} "
            f"and is to be sold on {sell.isoformat()}. A note counts {naive} days held: every "
            "day from purchase to sale, the purchase day included. Using the rule for common "
            "stock (more than 60 days held in the 121-day period starting 60 days before the "
            "ex-dividend date; the purchase day does not count, the sale day does), how many "
            "days count, and is the dividend qualified?"
        ),
        data=inputs,
        answers=[
            number(
                "days_held_in_window",
                out["held_days_in_window"],
                rel_tol=0.0,  # exact: a count of 100 or more must not pass one day off
                abs_tol=0.4,
                describe="days",
            ),
            flag("qualified", bool(out["qualified"]), describe="true if qualified"),
        ],
    )


@generator("TX-EX-04")
def margin_call(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    shares = rng.randint(1, 40) * 50
    price = round(rng.uniform(10, 400), 2)
    loan = round(shares * price * rng.uniform(0.3, 0.8), 0)
    m = rng.choice([0.25, 0.3, 0.35, 0.4])
    inputs = {"shares": shares, "price": price, "loan": loan, "maintenance": m}
    out = ctx.calc("account.margin_call_price", inputs)
    require(abs(out["equity_ratio"] - m) > 0.01, "clearly in or out of a call")
    return ItemDraft(
        prompt=(
            f"An account holds {shares} shares at {price} with a margin loan of {loan:,.0f}. The "
            f"broker requires equity of {m:.0%} of market value. At what price does a "
            "maintenance call come, by what share would the price have to fall to reach it "
            "(negative; positive if already below), is the account in a call now, and what "
            "deposit would meet it (0 if none)?"
        ),
        data=inputs,
        answers=[
            number("call_price", out["call_price"], rel_tol=0.005, describe="price per share"),
            number(
                "drop_to_call",
                out["drop_to_call"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="call price / price - 1, decimal",
            ),
            flag("in_call", bool(out["in_call"]), describe="true if in a call now"),
            number(
                "deposit_to_meet_call",
                out["deposit_to_meet_call"],
                rel_tol=0.01,
                abs_tol=1.0,
                describe="dollars",
            ),
        ],
    )


@generator("TX-EX-05")
def naked_margin(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    options = []
    for _ in range(rng.randint(1, 3)):
        s = round(rng.uniform(20, 500), 2)
        kind = rng.choice(["call", "put"])
        k = round(s * (rng.uniform(1.0, 1.25) if kind == "call" else rng.uniform(0.75, 1.0)), 0)
        options.append(
            {
                "kind": kind,
                "strike": k,
                "underlying_price": s,
                "premium": round(s * rng.uniform(0.005, 0.05), 2),
                "contracts": rng.randint(1, 10),
            }
        )
    out = ctx.calc("account.short_option_margin", {"options": options})
    ratio = defined(out["requirement_to_premium"], "premium is positive")
    return ItemDraft(
        prompt=(
            "Below are uncovered short equity options (100 shares a contract; premium is per "
            "share). A plan sizes them by the premium received. Using the standard rule "
            "(premium plus the greater of 20% of the underlying less any out-of-the-money "
            "amount, and 10% of the underlying for calls or of the strike for puts), what is "
            "the total margin requirement, and how many times the premium is it?"
        ),
        data={"options": options, "multiplier": 100},
        answers=[
            number(
                "total_requirement",
                out["total_requirement"],
                rel_tol=0.005,
                describe="dollars",
            ),
            number("requirement_to_premium", ratio, rel_tol=0.01, describe="ratio"),
        ],
    )
