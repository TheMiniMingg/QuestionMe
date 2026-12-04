# pyright: reportArgumentType=false
"""Calculations for the wave 3 operations packs (W13): broker, account and tax; other
markets (betting, prediction markets, crypto derivatives); infrastructure, operations and
cost; UI design and quality of life.

References (paraphrased; see each pack's ``sources.toml``): IRS Publication 550 on wash
sales, holding periods and qualified dividends; IRC section 1256 on 60/40 contracts;
FINRA Rule 4210 on margin and pattern day trading; Federal Reserve Regulation T on cash
accounts; Cboe margin rules for uncovered options; the Kelly-style odds arithmetic of
bookmaking; perpetual futures funding and isolated-margin liquidation; Google SRE on
availability and retries; WCAG 2.2 on contrast; Card, Moran and Newell (1983) on the
keystroke-level model; Tufte (1983) on the lie factor.
"""

from __future__ import annotations

import itertools
import math
from collections import Counter
from datetime import date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
from pydantic import Field, field_validator, model_validator
from scipy import stats as sstats

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc

Side = Literal["buy", "sell"]


def _anniversary(d: date) -> date:
    """Same day one year later (29 February maps to 28 February)."""
    try:
        return d.replace(year=d.year + 1)
    except ValueError:
        return d.replace(year=d.year + 1, day=28)


def _long_term(acquired: date, sold: date) -> bool:
    """Held more than one year: the holding period starts the day after purchase, so a sale
    on the anniversary is still short-term."""
    return sold > _anniversary(acquired)


def _business_days(start: date, end: date, holidays: set[date]) -> list[date]:
    out = []
    d = start
    while d <= end:
        if d.weekday() < 5 and d not in holidays:
            out.append(d)
        d += timedelta(days=1)
    return out


def _add_business_days(d: date, n: int, holidays: set[date]) -> date:
    out = d
    left = n
    while left > 0:
        out += timedelta(days=1)
        if out.weekday() < 5 and out not in holidays:
            left -= 1
    return out


def _zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise CalcError(f"unknown time zone {name!r}") from exc


def _hhmm(s: str) -> time:
    h, m = s.split(":")
    if not (0 <= int(h) <= 23 and 0 <= int(m) <= 59):
        raise ValueError(f"{s!r} is not a time of day")
    return time(int(h), int(m))


# ======================================================================================
# Broker, account and tax
# ======================================================================================


class TaxTrade(CalcInput):
    date: date
    symbol: str = Field(min_length=1, max_length=20)
    side: Side
    quantity: float = Field(gt=0)
    price: float = Field(gt=0)
    account: str = Field(default="taxable", min_length=1, max_length=50)
    """Which account the trade is in. Replacement buys in any account count."""


class WashSaleInput(CalcInput):
    trades: list[TaxTrade] = Field(min_length=1, max_length=5000)
    """In any order; trades on the same date keep their given order. Sales use first in,
    first out lots within the same account."""
    window_days: int = Field(default=30, ge=1, le=90)
    tax_deferred_accounts: list[str] = Field(
        default_factory=lambda: ["ira", "roth_ira", "401k"], max_length=50
    )
    """Accounts whose replacement shares get no basis increase (the loss is lost)."""


class WashSaleRow(CalcRecord):
    date: date
    symbol: str
    account: str
    loss: float
    """Positive number: the loss realised on the sale before the rule."""
    disallowed_shares: float
    disallowed_loss: float
    replacement_accounts: list[str]


class WashSaleOutput(CalcOutput):
    total_loss: float
    disallowed_loss: float
    disallowed_share: float | None
    """Disallowed loss / total loss (None when there is no loss)."""
    allowed_loss: float
    wash_sales: int
    """Loss sales with at least one replacement share."""
    cross_account_wash_sales: int
    """Wash sales where a replacement was bought in a different account than the sale."""
    rows: list[WashSaleRow]


@calc("tax.wash_sale_scan")
def wash_sale_scan(inputs: WashSaleInput) -> WashSaleOutput:
    """Flag losses disallowed because the same security was bought within the window
    before or after the sale, in any account. Each replacement share is used once, and the
    disallowed loss is added to its basis (except in tax-deferred accounts). Shares left
    from the same purchase as the shares sold are not replacements (Rev. Rul. 56-602)."""
    order = sorted(range(len(inputs.trades)), key=lambda i: (inputs.trades[i].date, i))
    trades = [inputs.trades[i] for i in order]
    deferred = {a.lower() for a in inputs.tax_deferred_accounts}
    # (account, symbol) -> lot pieces [trade index, quantity, price per share, used flag].
    lots: dict[tuple[str, str], list[list[float]]] = {}
    pending: dict[int, list[tuple[float, float]]] = {}
    """Future buys already matched as replacements: (shares, basis added per share)."""
    rows: list[WashSaleRow] = []
    total_loss = 0.0
    for i, t in enumerate(trades):
        key = (t.account, t.symbol)
        if t.side == "buy":
            pieces = lots.setdefault(key, [])
            rest = t.quantity
            for q, add in pending.pop(i, []):
                pieces.append([i, q, t.price + add, 1.0])
                rest -= q
            if rest > 1e-12:
                pieces.append([i, rest, t.price, 0.0])
            continue
        held = sum(lot[1] for lot in lots.get(key, []))
        if t.quantity > held + 1e-9:
            raise CalcError(
                f"sale of {t.quantity:g} {t.symbol} on {t.date} exceeds the {held:g} held"
            )
        left = t.quantity
        basis = 0.0
        sold_from: set[int] = set()
        for lot in lots[key]:
            if left <= 1e-12:
                break
            take = min(left, lot[1])
            basis += take * lot[2]
            lot[1] -= take
            left -= take
            sold_from.add(int(lot[0]))
        lots[key] = [lot for lot in lots[key] if lot[1] > 1e-12]
        loss = basis - t.quantity * t.price
        if loss <= 0:
            continue
        total_loss += loss
        per_share = loss / t.quantity
        need = t.quantity
        accounts: list[str] = []
        lo = t.date - timedelta(days=inputs.window_days)
        hi = t.date + timedelta(days=inputs.window_days)
        for j, b in enumerate(trades):
            if need <= 1e-12:
                break
            if b.side != "buy" or b.symbol != t.symbol or not lo <= b.date <= hi:
                continue
            if sold_from == {j}:
                # Rev. Rul. 56-602: the rest of the purchase the sold shares came from is
                # not a replacement for them. A sale drawn from several purchases is matched
                # as a whole (the loss is averaged per share), so each purchase can still
                # replace shares sold from the others.
                continue
            add = 0.0 if b.account.lower() in deferred else per_share
            took = 0.0
            if j > i:
                room = b.quantity - sum(q for q, _ in pending.get(j, []))
                took = min(need, max(room, 0.0))
                if took > 1e-12:
                    pending.setdefault(j, []).append((took, add))
            else:
                pieces = lots.get((b.account, b.symbol), [])
                shift = 0
                for k, piece in enumerate(list(pieces)):
                    if need - took <= 1e-12:
                        break
                    if int(piece[0]) != j or piece[3] or piece[1] <= 1e-12:
                        continue
                    q = min(need - took, piece[1])
                    piece[1] -= q
                    pieces.insert(k + shift, [j, q, piece[2] + add, 1.0])
                    shift += 1
                    took += q
                pieces[:] = [p for p in pieces if p[1] > 1e-12]
            if took > 1e-12:
                need -= took
                if b.account not in accounts:
                    accounts.append(b.account)
        shares = t.quantity - need
        rows.append(
            WashSaleRow(
                date=t.date,
                symbol=t.symbol,
                account=t.account,
                loss=loss,
                disallowed_shares=shares,
                disallowed_loss=per_share * shares,
                replacement_accounts=accounts,
            )
        )
    disallowed = sum(r.disallowed_loss for r in rows)
    washes = [r for r in rows if r.disallowed_shares > 0]
    cross = sum(1 for r in washes if any(a != r.account for a in r.replacement_accounts))
    warnings = []
    if cross:
        warnings.append(
            "A replacement bought in a retirement account can make the loss unrecoverable "
            "(no basis adjustment carries over)."
        )
    return WashSaleOutput(
        total_loss=total_loss,
        disallowed_loss=disallowed,
        disallowed_share=disallowed / total_loss if total_loss > 0 else None,
        allowed_loss=total_loss - disallowed,
        wash_sales=len(washes),
        cross_account_wash_sales=cross,
        rows=rows,
        warnings=warnings,
    )


class TaxLot(CalcInput):
    acquired: date
    quantity: float = Field(gt=0)
    cost_per_share: float = Field(ge=0)


class LotReliefInput(CalcInput):
    lots: list[TaxLot] = Field(min_length=1, max_length=1000)
    sell_quantity: float = Field(gt=0)
    sell_price: float = Field(gt=0)
    sell_date: date
    short_term_rate: float = Field(ge=0, le=0.7)
    long_term_rate: float = Field(ge=0, le=0.7)

    @model_validator(mode="after")
    def _enough(self) -> LotReliefInput:
        if self.sell_quantity > sum(lot.quantity for lot in self.lots) + 1e-9:
            raise ValueError("sell_quantity exceeds the shares in the lots")
        if any(lot.acquired > self.sell_date for lot in self.lots):
            raise ValueError("a lot is acquired after the sale date")
        return self


class LotMethodRow(CalcRecord):
    method: str
    gain: float
    short_term_gain: float
    long_term_gain: float
    tax: float
    """Tax on net short-term and net long-term gains at the given rates (losses within a
    class offset gains in that class; a net loss is taxed at zero here)."""


class LotReliefOutput(CalcOutput):
    rows: list[LotMethodRow]
    lowest_tax_method: str
    sale_tax_fifo: float
    """Tax on the sale under first in, first out (the usual broker default)."""
    tax_saved_vs_fifo: float


@calc("tax.lot_relief")
def lot_relief(inputs: LotReliefInput) -> LotReliefOutput:
    """Realised gain and tax from selling the same shares under first-in-first-out,
    last-in-first-out and highest-cost lot selection."""

    def run(method: str) -> LotMethodRow:
        if method == "fifo":
            order = sorted(inputs.lots, key=lambda lot: lot.acquired)
        elif method == "lifo":
            order = sorted(inputs.lots, key=lambda lot: lot.acquired, reverse=True)
        else:
            order = sorted(inputs.lots, key=lambda lot: lot.cost_per_share, reverse=True)
        left = inputs.sell_quantity
        st = lt = 0.0
        for lot in order:
            if left <= 1e-12:
                break
            q = min(left, lot.quantity)
            g = q * (inputs.sell_price - lot.cost_per_share)
            if _long_term(lot.acquired, inputs.sell_date):
                lt += g
            else:
                st += g
            left -= q
        tax = max(st, 0) * inputs.short_term_rate + max(lt, 0) * inputs.long_term_rate
        # Losses in one class offset gains in the other.
        if st < 0 < lt:
            tax = max(lt + st, 0) * inputs.long_term_rate
        elif lt < 0 < st:
            tax = max(st + lt, 0) * inputs.short_term_rate
        return LotMethodRow(
            method=method, gain=st + lt, short_term_gain=st, long_term_gain=lt, tax=tax
        )

    rows = [run(m) for m in ("fifo", "lifo", "hifo")]
    best = min(rows, key=lambda r: (r.tax, -r.gain))
    return LotReliefOutput(
        rows=rows,
        lowest_tax_method=best.method,
        sale_tax_fifo=rows[0].tax,
        tax_saved_vs_fifo=rows[0].tax - best.tax,
    )


class AfterTaxInput(CalcInput):
    gain: float
    acquired: date
    sell_date: date
    short_term_rate: float = Field(ge=0, le=0.7)
    long_term_rate: float = Field(ge=0, le=0.7)

    @model_validator(mode="after")
    def _order(self) -> AfterTaxInput:
        if self.sell_date < self.acquired:
            raise ValueError("sell_date is before acquired")
        return self


class AfterTaxOutput(CalcOutput):
    days_held: int
    long_term: bool
    tax: float
    after_tax_gain: float
    first_long_term_date: date
    days_to_long_term: int
    """0 when the sale is already long-term."""
    tax_saved_by_waiting: float
    """Tax saved by selling on the first long-term date instead (same gain)."""
    breakeven_gain_drop_share: float | None
    """Share of the gain that could be lost while waiting before waiting stops paying:
    (short rate - long rate) / (1 - long rate). None when the sale is already long-term or
    there is no gain."""


@calc("tax.after_tax_return")
def after_tax_return(inputs: AfterTaxInput) -> AfterTaxOutput:
    """After-tax gain of a sale and what waiting for the long-term rate is worth."""
    i = inputs
    lt = _long_term(i.acquired, i.sell_date)
    rate = i.long_term_rate if lt else i.short_term_rate
    tax = max(i.gain, 0) * rate
    first_lt = _anniversary(i.acquired) + timedelta(days=1)
    wait = 0 if lt else (first_lt - i.sell_date).days
    saved = 0.0 if lt else max(i.gain, 0) * (i.short_term_rate - i.long_term_rate)
    drop = (
        (i.short_term_rate - i.long_term_rate) / (1 - i.long_term_rate)
        if not lt and i.gain > 0
        else None
    )
    warnings = []
    if i.long_term_rate > i.short_term_rate:
        warnings.append("The long-term rate is above the short-term rate; check the inputs.")
    return AfterTaxOutput(
        days_held=(i.sell_date - i.acquired).days,
        long_term=lt,
        tax=tax,
        after_tax_gain=i.gain - tax,
        first_long_term_date=first_lt,
        days_to_long_term=wait,
        tax_saved_by_waiting=saved,
        breakeven_gain_drop_share=drop,
        warnings=warnings,
    )


class Section1256Input(CalcInput):
    gain: float
    short_term_rate: float = Field(ge=0, le=0.7)
    long_term_rate: float = Field(ge=0, le=0.7)


class Section1256Output(CalcOutput):
    blended_rate: float
    """0.6 x long-term rate + 0.4 x short-term rate."""
    tax_as_1256: float
    tax_as_short_term: float
    difference: float
    """Tax as short-term minus tax as a 60/40 contract."""


@calc("tax.section_1256")
def section_1256(inputs: Section1256Input) -> Section1256Output:
    """Tax on a gain treated as a section 1256 contract (60% long-term, 40% short-term,
    whatever the holding period) against the same gain taxed as short-term."""
    blended = 0.6 * inputs.long_term_rate + 0.4 * inputs.short_term_rate
    g = max(inputs.gain, 0)
    return Section1256Output(
        blended_rate=blended,
        tax_as_1256=g * blended,
        tax_as_short_term=g * inputs.short_term_rate,
        difference=g * (inputs.short_term_rate - blended),
        warnings=(
            ["A net 1256 loss can be carried back three years; a gain has no such option."]
            if inputs.gain < 0
            else []
        ),
    )


class QualifiedDividendInput(CalcInput):
    ex_dividend_date: date
    buy_date: date
    sell_date: date | None = None
    """None while the shares are still held."""
    preferred: bool = False
    """Preferred dividends for periods over 366 days need 91 of 181 days."""

    @model_validator(mode="after")
    def _order(self) -> QualifiedDividendInput:
        if self.sell_date is not None and self.sell_date <= self.buy_date:
            raise ValueError("sell_date must be after buy_date")
        return self


class QualifiedDividendOutput(CalcOutput):
    window_start: date
    window_end: date
    held_days_in_window: int
    required_days: int
    """Days that must be held: more than 60 (more than 90 for long-period preferred)."""
    qualified: bool
    earliest_qualifying_sale: date | None
    """First sale date that meets the test given the buy date; None if it cannot."""


@calc("tax.qualified_dividend")
def qualified_dividend(inputs: QualifiedDividendInput) -> QualifiedDividendOutput:
    """The holding-period test for a qualified dividend: more than 60 days held within the
    121-day window that starts 60 days before the ex-dividend date. The day of purchase
    does not count; the day of sale does."""
    before, length, need = (90, 181, 91) if inputs.preferred else (60, 121, 61)
    ws = inputs.ex_dividend_date - timedelta(days=before)
    we = ws + timedelta(days=length - 1)

    def held(sale: date | None) -> int:
        first = max(inputs.buy_date + timedelta(days=1), ws)
        last = min(sale, we) if sale is not None else we
        return max((last - first).days + 1, 0)

    days = held(inputs.sell_date)
    earliest = None
    d = inputs.buy_date + timedelta(days=1)
    while d <= we:
        if held(d) >= need:
            earliest = d
            break
        d += timedelta(days=1)
    warnings = []
    if inputs.buy_date >= inputs.ex_dividend_date:
        warnings.append("Bought on or after the ex-dividend date: no dividend is received.")
    return QualifiedDividendOutput(
        window_start=ws,
        window_end=we,
        held_days_in_window=days,
        required_days=need,
        qualified=days >= need and inputs.buy_date < inputs.ex_dividend_date,
        earliest_qualifying_sale=earliest,
        warnings=warnings,
    )


class MarginCallInput(CalcInput):
    shares: float = Field(gt=0)
    price: float = Field(gt=0)
    loan: float = Field(ge=0)
    """Debit balance owed to the broker."""
    maintenance: float = Field(default=0.25, gt=0, lt=1)
    """Equity / market value the broker requires (FINRA minimum 25%; brokers often more)."""


class MarginCallOutput(CalcOutput):
    market_value: float
    equity: float
    equity_ratio: float
    call_price: float
    """Price at which equity / market value falls to the maintenance requirement."""
    drop_to_call: float
    """call_price / price - 1 (negative: the fall that triggers a call)."""
    in_call: bool
    deposit_to_meet_call: float
    """Cash needed now to restore the requirement (0 when not in a call)."""


@calc("account.margin_call_price")
def margin_call_price(inputs: MarginCallInput) -> MarginCallOutput:
    """Price at which a long margin position gets a maintenance call."""
    mv = inputs.shares * inputs.price
    eq = mv - inputs.loan
    call = inputs.loan / (inputs.shares * (1 - inputs.maintenance))
    need = max(inputs.maintenance * mv - eq, 0.0)
    return MarginCallOutput(
        market_value=mv,
        equity=eq,
        equity_ratio=eq / mv,
        call_price=call,
        drop_to_call=call / inputs.price - 1,
        in_call=eq < inputs.maintenance * mv,
        deposit_to_meet_call=need,
    )


class PdtInput(CalcInput):
    day_trades: list[date] = Field(max_length=5000)
    """One entry per day trade (a date repeats for several day trades that day)."""
    account_equity: float = Field(ge=0)
    as_of: date
    holidays: list[date] = Field(default_factory=list, max_length=1000)
    threshold: int = Field(default=4, ge=1, le=20)
    """Day trades within five business days that mark a pattern day trader."""
    minimum_equity: float = Field(default=25_000, ge=0)
    total_trades: dict[date, int] | None = Field(default=None, max_length=5000)
    """All trades per business day, day trades included. When given, a window flags only
    if its day trades are more than 6% of its trades, as FINRA's definition requires."""


class PdtOutput(CalcOutput):
    max_in_five_days: int
    flagged: bool
    restricted: bool
    """Flagged with equity below the minimum."""
    count_in_window_now: int
    """Day trades in the five business days ending on ``as_of``."""
    day_trades_left: int
    """More day trades allowed in the current window before the flag."""


_PDT_REPLACED = date(2026, 6, 4)
"""Effective date of FINRA Regulatory Notice 26-10, which replaced the PDT rule."""


@calc("account.pattern_day_trader")
def pattern_day_trader(inputs: PdtInput) -> PdtOutput:
    """Rolling five-business-day day-trade count against the pattern day trader rule.

    The defaults are FINRA's pre-2026 rule (4 day trades in 5 business days, $25,000
    minimum). A warning is added for ``as_of`` on or after 2026-06-04, when Notice 26-10
    replaced it."""
    hol = set(inputs.holidays)
    counts = Counter(inputs.day_trades)
    for d in counts:
        if d.weekday() >= 5 or d in hol:
            raise CalcError(f"day trade on {d}, which is not a business day")
    if counts:
        start = min(min(counts), inputs.as_of - timedelta(days=14))
        end = max(max(counts), inputs.as_of)
    else:
        start, end = inputs.as_of - timedelta(days=14), inputs.as_of
    days = _business_days(start, end, hol)
    per_day = [counts.get(d, 0) for d in days]
    windows = range(max(len(days) - 4, 1))
    best = max((sum(per_day[k : k + 5]) for k in windows), default=0)
    totals = inputs.total_trades

    def pattern(k: int) -> bool:
        n = sum(per_day[k : k + 5])
        if n < inputs.threshold:
            return False
        if totals is None:
            return True
        return n > 0.06 * sum(totals.get(d, 0) for d in days[k : k + 5])

    upto = [k for k, d in enumerate(days) if d <= inputs.as_of]
    now = sum(per_day[k] for k in upto[-5:]) if upto else 0
    flagged = any(pattern(k) for k in windows)
    warnings = []
    if inputs.as_of >= _PDT_REPLACED:
        warnings.append(
            "FINRA Regulatory Notice 26-10 replaced the pattern day trader rule (the day-trade "
            "count and the $25,000 minimum) with intraday margin standards from 2026-06-04; "
            "brokers may phase in until 2027-10-20, so check whether this broker still "
            "applies the old rule."
        )
    return PdtOutput(
        max_in_five_days=best,
        flagged=flagged,
        restricted=flagged and inputs.account_equity < inputs.minimum_equity,
        count_in_window_now=now,
        day_trades_left=max(inputs.threshold - 1 - now, 0),
        warnings=warnings,
    )


class CashTrade(CalcInput):
    date: date
    symbol: str = Field(min_length=1, max_length=20)
    side: Side
    quantity: float = Field(gt=0)
    price: float = Field(gt=0)


class SettlementInput(CalcInput):
    starting_settled_cash: float = Field(ge=0)
    trades: list[CashTrade] = Field(min_length=1, max_length=5000)
    settlement_days: int = Field(default=1, ge=0, le=5)
    holidays: list[date] = Field(default_factory=list, max_length=1000)
    as_of: date | None = None
    """Date the trailing twelve months end on (default: the last trade date)."""


class ViolationRow(CalcRecord):
    date: date
    symbol: str
    kind: Literal["good_faith", "unfunded_buy"]


class SettlementOutput(CalcOutput):
    good_faith_violations: int
    unfunded_buys: int
    max_violations_in_12_months: int
    """Most good-faith violations inside any twelve-month span of the log."""
    violations_in_last_12_months: int
    """Good-faith violations in the twelve months ending on ``as_of``: the count a broker's
    rolling limit looks at today."""
    restriction_likely: bool
    """Some twelve-month span of the log holds three or more good-faith violations, the count
    that usually brings a 90-day settled-cash-only restriction. That span may be long past:
    ``violations_in_last_12_months`` is the count that matters today."""
    rows: list[ViolationRow]


@calc("account.settlement_check")
def settlement_check(inputs: SettlementInput) -> SettlementOutput:
    """Good-faith violations in a cash account: a position bought with unsettled sale
    proceeds and sold before those proceeds settle."""
    hol = set(inputs.holidays)
    order = sorted(range(len(inputs.trades)), key=lambda i: (inputs.trades[i].date, i))
    settled = inputs.starting_settled_cash
    pending: list[list] = []  # [settle date, amount left]
    lots: dict[str, list[list]] = {}  # symbol -> [quantity left, funds settle date]
    rows: list[ViolationRow] = []
    for idx in order:
        t = inputs.trades[idx]
        for p in pending:
            if p[0] <= t.date and p[1] > 0:
                settled += p[1]
                p[1] = 0.0
        pending = [p for p in pending if p[1] > 0]
        amount = t.quantity * t.price
        if t.side == "buy":
            use = min(amount, max(settled, 0.0))
            settled -= use
            rest = amount - use
            latest = t.date
            for p in sorted(pending, key=lambda p: p[0]):
                if rest <= 1e-9:
                    break
                take = min(rest, p[1])
                p[1] -= take
                rest -= take
                latest = max(latest, p[0])
            if rest > 1e-6:
                rows.append(ViolationRow(date=t.date, symbol=t.symbol, kind="unfunded_buy"))
            lots.setdefault(t.symbol, []).append([t.quantity, latest])
        else:
            held = sum(lot[0] for lot in lots.get(t.symbol, []))
            if t.quantity > held + 1e-9:
                raise CalcError(f"sale of {t.symbol} on {t.date} exceeds the shares held")
            left = t.quantity
            violated = False
            for lot in lots[t.symbol]:
                if left <= 1e-12:
                    break
                take = min(left, lot[0])
                if lot[1] > t.date:
                    violated = True
                lot[0] -= take
                left -= take
            lots[t.symbol] = [lot for lot in lots[t.symbol] if lot[0] > 1e-12]
            if violated:
                rows.append(ViolationRow(date=t.date, symbol=t.symbol, kind="good_faith"))
            pending.append([_add_business_days(t.date, inputs.settlement_days, hol), float(amount)])
    gfv_dates = sorted(r.date for r in rows if r.kind == "good_faith")
    end = inputs.as_of or max(t.date for t in inputs.trades)
    worst = 0
    for k, d in enumerate(gfv_dates):
        worst = max(worst, sum(1 for e in gfv_dates[k:] if e < _anniversary(d)))
    return SettlementOutput(
        good_faith_violations=len(gfv_dates),
        unfunded_buys=sum(1 for r in rows if r.kind == "unfunded_buy"),
        max_violations_in_12_months=worst,
        violations_in_last_12_months=sum(1 for d in gfv_dates if d <= end < _anniversary(d)),
        restriction_likely=worst >= 3,
        rows=rows,
    )


class ShortPut(CalcInput):
    symbol: str = Field(min_length=1, max_length=20)
    strike: float = Field(gt=0)
    contracts: int = Field(ge=1, le=100_000)
    multiplier: int = Field(default=100, ge=1, le=1000)
    underlying_price: float | None = Field(default=None, gt=0)


class AssignmentInput(CalcInput):
    puts: list[ShortPut] = Field(min_length=1, max_length=500)
    cash: float = Field(ge=0)


class AssignmentOutput(CalcOutput):
    cash_if_all_assigned: float
    shortfall: float
    coverage: float
    """cash / cash needed if every put is assigned."""
    in_the_money_need: float | None
    """Cash needed for the puts now below their strike (None when prices are missing)."""


@calc("account.assignment_cash_need")
def assignment_cash_need(inputs: AssignmentInput) -> AssignmentOutput:
    """Cash needed if short puts are assigned, against the cash on hand."""
    need = sum(p.strike * p.contracts * p.multiplier for p in inputs.puts)
    itm = None
    if all(p.underlying_price is not None for p in inputs.puts):
        itm = sum(
            p.strike * p.contracts * p.multiplier
            for p in inputs.puts
            if p.underlying_price is not None and p.underlying_price < p.strike
        )
    return AssignmentOutput(
        cash_if_all_assigned=need,
        shortfall=max(need - inputs.cash, 0.0),
        coverage=inputs.cash / need,
        in_the_money_need=itm,
    )


class ShortOption(CalcInput):
    kind: Literal["call", "put"]
    strike: float = Field(gt=0)
    underlying_price: float = Field(gt=0)
    premium: float = Field(ge=0)
    """Per share."""
    contracts: int = Field(ge=1, le=100_000)
    multiplier: int = Field(default=100, ge=1, le=1000)


class ShortOptionMarginInput(CalcInput):
    options: list[ShortOption] = Field(min_length=1, max_length=500)
    base_rate: float = Field(default=0.20, gt=0, le=1)
    minimum_rate: float = Field(default=0.10, gt=0, le=1)


class ShortOptionRow(CalcRecord):
    kind: str
    strike: float
    out_of_the_money: float
    requirement: float


class ShortOptionMarginOutput(CalcOutput):
    rows: list[ShortOptionRow]
    total_requirement: float
    premium_only: float
    """What a premium-only estimate would hold (premium x shares)."""
    requirement_to_premium: float | None


@calc("account.short_option_margin")
def short_option_margin(inputs: ShortOptionMarginInput) -> ShortOptionMarginOutput:
    """Margin for uncovered short equity options: premium plus the greater of 20% of the
    underlying less the out-of-the-money amount, and 10% of the underlying (calls) or of
    the strike (puts)."""
    rows = []
    prem = 0.0
    for o in inputs.options:
        s = o.underlying_price
        if o.kind == "call":
            otm = max(o.strike - s, 0.0)
            floor = inputs.minimum_rate * s
        else:
            otm = max(s - o.strike, 0.0)
            floor = inputs.minimum_rate * o.strike
        per = o.premium + max(inputs.base_rate * s - otm, floor)
        shares = o.contracts * o.multiplier
        rows.append(
            ShortOptionRow(
                kind=o.kind, strike=o.strike, out_of_the_money=otm, requirement=per * shares
            )
        )
        prem += o.premium * shares
    total = sum(r.requirement for r in rows)
    return ShortOptionMarginOutput(
        rows=rows,
        total_requirement=total,
        premium_only=prem,
        requirement_to_premium=total / prem if prem > 0 else None,
    )


# ======================================================================================
# Other markets: betting, prediction markets, crypto derivatives
# ======================================================================================


def _decimal(odds: float, fmt: str) -> float:
    if fmt == "decimal":
        if odds <= 1:
            raise CalcError("decimal odds must be above 1")
        return odds
    if abs(odds) < 100:
        raise CalcError("American odds must be +100 or more, or -100 or less")
    return 1 + odds / 100 if odds > 0 else 1 + 100 / -odds


class ImpliedProbabilityInput(CalcInput):
    odds: list[float] = Field(min_length=2, max_length=100)
    """Prices for every outcome of one market."""
    format: Literal["american", "decimal"] = "decimal"


class ImpliedProbabilityOutput(CalcOutput):
    decimal_odds: list[float]
    implied: list[float]
    """1 / decimal odds: includes the bookmaker's margin."""
    overround: float
    """Sum of implied probabilities minus one."""
    hold: float
    """Bookmaker's expected margin on balanced action: 1 - 1 / sum of implied."""
    fair: list[float]
    """Implied probabilities scaled to sum to one (proportional margin removal)."""
    fair_decimal_odds: list[float]


@calc("betting.implied_probability")
def implied_probability(inputs: ImpliedProbabilityInput) -> ImpliedProbabilityOutput:
    """Implied and margin-free probabilities from a market's odds."""
    dec = [_decimal(o, inputs.format) for o in inputs.odds]
    imp = [1 / d for d in dec]
    total = sum(imp)
    fair = [p / total for p in imp]
    warnings = []
    if total < 1:
        warnings.append("The prices add to less than one: an arbitrage, or a missing outcome.")
    return ImpliedProbabilityOutput(
        decimal_odds=dec,
        implied=imp,
        overround=total - 1,
        hold=1 - 1 / total,
        fair=fair,
        fair_decimal_odds=[1 / p for p in fair],
        warnings=warnings,
    )


class ParlayLeg(CalcInput):
    decimal_odds: float = Field(gt=1, le=1000)
    fair_probability: float | None = Field(default=None, gt=0, lt=1)


class ParlayInput(CalcInput):
    legs: list[ParlayLeg] = Field(min_length=2, max_length=20)
    offered_decimal_odds: float | None = Field(default=None, gt=1)
    """The book's parlay price; defaults to the product of the legs."""


class ParlayOutput(CalcOutput):
    product_odds: float
    offered_odds: float
    fair_probability: float | None
    """Product of leg fair probabilities (assumes the legs are independent)."""
    fair_odds: float | None
    expected_value: float | None
    """Per unit staked: fair probability x offered odds - 1."""
    house_edge: float | None


@calc("betting.parlay_pricing")
def parlay_pricing(inputs: ParlayInput) -> ParlayOutput:
    """Price and expected value of a parlay: the margin compounds with every leg."""
    prod = math.prod(leg.decimal_odds for leg in inputs.legs)
    offered = inputs.offered_decimal_odds or prod
    fp = None
    if all(leg.fair_probability is not None for leg in inputs.legs):
        fp = math.prod(leg.fair_probability or 0.0 for leg in inputs.legs)
    ev = fp * offered - 1 if fp is not None else None
    return ParlayOutput(
        product_odds=prod,
        offered_odds=offered,
        fair_probability=fp,
        fair_odds=1 / fp if fp else None,
        expected_value=ev,
        house_edge=-ev if ev is not None else None,
        warnings=["Legs are treated as independent; same-game legs usually are not."],
    )


class PredictionMarketInput(CalcInput):
    price: float = Field(gt=0, lt=1)
    """Cost of a contract that pays 1 if the outcome happens."""
    probability: float = Field(ge=0, le=1)
    """Your probability of the outcome."""
    fee_on_profit: float = Field(default=0.0, ge=0, lt=1)
    fee_per_contract: float = Field(default=0.0, ge=0, lt=1)
    variance_fee_rate: float = Field(default=0.0, ge=0, le=0.5)
    """Fee of rate x contracts x price x (1 - price), rounded up to the cent per order: the
    form Kalshi's fee schedule uses (check the venue's current rate). Added to
    ``fee_per_contract``."""
    contracts: int = Field(default=1, ge=1, le=1_000_000)
    """Contracts in the order (the variance fee is rounded per order)."""
    days_to_resolution: float = Field(gt=0, le=3650)
    cash_rate: float = Field(default=0.0, ge=-0.05, le=0.5)
    """Annual rate the stake could earn elsewhere."""


class PredictionMarketOutput(CalcOutput):
    fee_per_contract_total: float
    """All per-contract fees, the variance fee included."""
    win_profit: float
    loss: float
    expected_profit: float
    expected_return: float
    """Expected profit / money tied up (price + fee)."""
    annualized_return: float | None
    breakeven_probability: float
    beats_cash: bool | None


@calc("betting.prediction_market_return")
def prediction_market_return(inputs: PredictionMarketInput) -> PredictionMarketOutput:
    """Expected and annualised return of buying a binary contract, after fees and time."""
    i = inputs
    order_fee = (
        math.ceil(round(i.variance_fee_rate * i.contracts * i.price * (1 - i.price) * 100, 9)) / 100
    )
    fee = i.fee_per_contract + order_fee / i.contracts
    win = (1 - i.price) * (1 - i.fee_on_profit) - fee
    lose = -i.price - fee
    ev = i.probability * win + (1 - i.probability) * lose
    stake = i.price + fee
    er = ev / stake
    ann = (1 + er) ** (365 / i.days_to_resolution) - 1 if er > -1 else None
    be = -lose / (win - lose)
    return PredictionMarketOutput(
        fee_per_contract_total=fee,
        win_profit=win,
        loss=lose,
        expected_profit=ev,
        expected_return=er,
        annualized_return=ann,
        breakeven_probability=be,
        beats_cash=ann > i.cash_rate if ann is not None else None,
    )


class ClvBet(CalcInput):
    taken_decimal_odds: float = Field(gt=1, le=1000)
    closing_decimal_odds: float = Field(gt=1, le=1000)
    closing_fair_probability: float | None = Field(default=None, gt=0, lt=1)


class ClvInput(CalcInput):
    bets: list[ClvBet] = Field(min_length=1, max_length=100_000)


class ClvOutput(CalcOutput):
    n: int
    mean_clv: float
    """Mean of taken odds / closing odds - 1."""
    share_beating_close: float
    mean_ev_at_close: float | None
    """Mean of closing fair probability x taken odds - 1, when every bet has it."""


@calc("betting.closing_line_value")
def closing_line_value(inputs: ClvInput) -> ClvOutput:
    """Whether bets were taken at better prices than the market closed at."""
    b = inputs.bets
    clv = [x.taken_decimal_odds / x.closing_decimal_odds - 1 for x in b]
    ev = None
    if all(x.closing_fair_probability is not None for x in b):
        ev = float(
            np.mean([(x.closing_fair_probability or 0) * x.taken_decimal_odds - 1 for x in b])
        )
    warnings = []
    if len(b) < 50:
        warnings.append(f"Only {len(b)} bets: the average is noisy.")
    return ClvOutput(
        n=len(b),
        mean_clv=float(np.mean(clv)),
        share_beating_close=sum(1 for c in clv if c > 0) / len(b),
        mean_ev_at_close=ev,
        warnings=warnings,
    )


class PerpFundingInput(CalcInput):
    funding_rates: list[float] = Field(min_length=1, max_length=100_000)
    """Per funding interval, decimal; positive means longs pay shorts."""
    side: Literal["long", "short"]
    notional: float = Field(gt=0)
    intervals_per_day: float = Field(default=3, gt=0, le=1440)
    """3 for eight-hour funding; some venues fund hourly (24)."""

    @field_validator("funding_rates")
    @classmethod
    def _sane(cls, v: list[float]) -> list[float]:
        if any(abs(x) > 0.1 for x in v):
            raise ValueError("a funding rate above 10% per interval is not plausible")
        return v


class PerpFundingOutput(CalcOutput):
    funding_paid: float
    """Positive: the position paid; negative: it received."""
    paid_share_of_notional: float
    days: float
    mean_rate: float
    annualized_rate: float
    """Mean rate x intervals a day x 365 (sign as paid by longs)."""
    annualized_cost_to_side: float
    """The same rate signed for this position: positive means its side pays."""


@calc("crypto.perp_funding")
def perp_funding(inputs: PerpFundingInput) -> PerpFundingOutput:
    """Funding a perpetual futures position paid or received at constant notional."""
    sign = 1 if inputs.side == "long" else -1
    paid = sign * sum(inputs.funding_rates) * inputs.notional
    mean = float(np.mean(inputs.funding_rates))
    return PerpFundingOutput(
        funding_paid=paid,
        paid_share_of_notional=paid / inputs.notional,
        days=len(inputs.funding_rates) / inputs.intervals_per_day,
        mean_rate=mean,
        annualized_rate=mean * inputs.intervals_per_day * 365,
        annualized_cost_to_side=sign * mean * inputs.intervals_per_day * 365,
    )


class LiquidationInput(CalcInput):
    side: Literal["long", "short"]
    entry: float = Field(gt=0)
    leverage: float = Field(ge=1, le=200)
    maintenance_margin_rate: float = Field(ge=0, lt=0.5)
    daily_volatility: float | None = Field(default=None, gt=0, le=1)
    """Standard deviation of daily log returns."""
    horizon_days: float | None = Field(default=None, gt=0, le=3650)


class LiquidationOutput(CalcOutput):
    liquidation_price: float
    distance: float
    """liquidation price / entry - 1."""
    distance_in_daily_sigmas: float | None
    touch_probability: float | None
    """Chance the price touches the liquidation level within the horizon (driftless
    lognormal, reflection principle)."""


@calc("crypto.liquidation_price")
def liquidation_price(inputs: LiquidationInput) -> LiquidationOutput:
    """Liquidation price of an isolated-margin linear perpetual position (fees and funding
    left out), and how likely a move of that size is."""
    i = inputs
    if i.side == "long":
        liq = i.entry * (1 - 1 / i.leverage) / (1 - i.maintenance_margin_rate)
    else:
        liq = i.entry * (1 + 1 / i.leverage) / (1 + i.maintenance_margin_rate)
    sig = touch = None
    warnings = []
    if liq <= 0:
        liq = 0.0
        warnings.append("At this leverage a long cannot be liquidated before zero.")
    if i.daily_volatility is not None and liq > 0:
        d = abs(math.log(liq / i.entry))
        sig = d / i.daily_volatility
        if i.horizon_days is not None:
            touch = float(2 * sstats.norm.cdf(-d / (i.daily_volatility * i.horizon_days**0.5)))
    return LiquidationOutput(
        liquidation_price=liq,
        distance=liq / i.entry - 1,
        distance_in_daily_sigmas=sig,
        touch_probability=touch,
        warnings=warnings,
    )


# ======================================================================================
# Infrastructure, operations and cost
# ======================================================================================


class ScheduleAuditInput(CalcInput):
    run_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    run_timezone: str
    """Time zone the scheduler reads ``run_time`` in (often UTC)."""
    run_weekdays: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4], max_length=7)
    """Weekdays the job fires in its own time zone (Monday = 0)."""
    market_timezone: str
    market_close: str = Field(default="16:00", pattern=r"^\d{2}:\d{2}$")
    data_ready_minutes: int = Field(default=0, ge=0, le=1440)
    """Minutes after the close before the day's data is final."""
    start: date
    end: date
    market_holidays: list[date] = Field(default_factory=list, max_length=2000)

    @model_validator(mode="after")
    def _check(self) -> ScheduleAuditInput:
        _hhmm(self.run_time)
        _hhmm(self.market_close)
        if self.end < self.start or (self.end - self.start).days > 3 * 366:
            raise ValueError("end must be after start and within about three years")
        if any(not 0 <= d <= 6 for d in self.run_weekdays):
            raise ValueError("weekdays run from 0 (Monday) to 6 (Sunday)")
        return self


class ScheduleAuditOutput(CalcOutput):
    runs: int
    runs_on_closed_days: int
    """Runs landing on a market weekend or holiday (in the market's time zone)."""
    runs_before_data_ready: int
    """Runs on a trading day but before the close plus the data delay."""
    trading_days_without_good_run: int
    """Trading days in the range with no run after the data is ready."""
    market_local_times: list[str]
    """Distinct wall-clock times the job fires at in the market's time zone."""
    runs_in_clock_gap: int
    """Runs whose local time does not exist that day (spring-forward gap)."""
    first_bad_date: date | None


@calc("ops.schedule_audit")
def schedule_audit(inputs: ScheduleAuditInput) -> ScheduleAuditOutput:
    """Replay a daily job's schedule against the market calendar: daylight-saving shifts,
    holidays and runs that fire before the day's data exists."""
    rz, mz = _zone(inputs.run_timezone), _zone(inputs.market_timezone)
    rt, close = _hhmm(inputs.run_time), _hhmm(inputs.market_close)
    hol = set(inputs.market_holidays)
    trading = set(_business_days(inputs.start, inputs.end, hol))
    good_days: set[date] = set()
    closed = early = gap = runs = 0
    times: set[str] = set()
    bad: list[date] = []
    d = inputs.start
    while d <= inputs.end:
        if d.weekday() in inputs.run_weekdays:
            runs += 1
            local = datetime.combine(d, rt, tzinfo=rz)
            utc = local.astimezone(ZoneInfo("UTC"))
            if utc.astimezone(rz).replace(tzinfo=None) != local.replace(tzinfo=None):
                gap += 1
            m = utc.astimezone(mz)
            md = m.date()
            times.add(m.strftime("%H:%M"))
            ready = datetime.combine(md, close, tzinfo=mz) + timedelta(
                minutes=inputs.data_ready_minutes
            )
            if md.weekday() >= 5 or md in hol:
                closed += 1
                bad.append(d)
            elif m < ready:
                early += 1
                bad.append(d)
            else:
                good_days.add(md)
        d += timedelta(days=1)
    return ScheduleAuditOutput(
        runs=runs,
        runs_on_closed_days=closed,
        runs_before_data_ready=early,
        trading_days_without_good_run=len(trading - good_days),
        market_local_times=sorted(times),
        runs_in_clock_gap=gap,
        first_bad_date=min(bad) if bad else None,
    )


class MissedRunsInput(CalcInput):
    run_times: list[datetime] = Field(min_length=1, max_length=100_000)
    expected_interval_minutes: float = Field(gt=0, le=60 * 24 * 31)
    tolerance: float = Field(default=1.5, ge=1, le=10)
    """A gap longer than tolerance x interval counts as a miss."""
    window_start: datetime | None = None
    window_end: datetime | None = None

    @model_validator(mode="after")
    def _aware(self) -> MissedRunsInput:
        stamps = [*self.run_times, self.window_start, self.window_end]
        if any(t is not None and t.tzinfo is None for t in stamps):
            raise ValueError("give every time with its time zone")
        if self.window_start is not None and self.window_start > min(self.run_times):
            raise ValueError("window_start must be at or before the first run")
        if self.window_end is not None and self.window_end < max(self.run_times):
            raise ValueError("window_end must be at or after the last run")
        return self


class MissedRunsOutput(CalcOutput):
    runs: int
    gaps_over_tolerance: int
    longest_gap_minutes: float
    missed_runs: int
    """Sum over late gaps of round(gap / interval) - 1."""
    duplicate_runs: int
    """Runs closer than half an interval to the previous one."""


@calc("ops.missed_runs")
def missed_runs(inputs: MissedRunsInput) -> MissedRunsOutput:
    """Find silent gaps and doubled runs in a scheduled job's run history."""
    t = sorted(inputs.run_times)
    edges = t
    if inputs.window_start is not None:
        edges = [inputs.window_start, *edges]
    if inputs.window_end is not None:
        edges = [*edges, inputs.window_end]
    step = inputs.expected_interval_minutes
    gaps = [(b - a).total_seconds() / 60 for a, b in itertools.pairwise(edges)]
    late = [g for g in gaps if g > inputs.tolerance * step]
    run_gaps = [(b - a).total_seconds() / 60 for a, b in itertools.pairwise(t)]
    return MissedRunsOutput(
        runs=len(t),
        gaps_over_tolerance=len(late),
        longest_gap_minutes=max(gaps, default=0.0),
        missed_runs=sum(max(round(g / step) - 1, 0) for g in late),
        duplicate_runs=sum(1 for g in run_gaps if g < 0.5 * step),
    )


class CostItem(CalcInput):
    name: str = Field(min_length=1, max_length=80)
    monthly_cost: float = Field(ge=0)
    monthly_growth: float = Field(default=0.0, gt=-1, le=5)


class CostProjectionInput(CalcInput):
    items: list[CostItem] = Field(min_length=1, max_length=200)
    months: int = Field(ge=1, le=120)
    monthly_budget: float | None = Field(default=None, gt=0)

    @field_validator("items")
    @classmethod
    def _unique(cls, v: list[CostItem]) -> list[CostItem]:
        if len({i.name for i in v}) != len(v):
            raise ValueError("item names must be unique")
        return v


class CostProjectionOutput(CalcOutput):
    month_totals: list[float]
    total: float
    final_month: float
    first_month_over_budget: int | None
    """1-based month; None if never over (or no budget)."""
    month_over_budget_or_beyond: int | None
    """``first_month_over_budget``, or ``months + 1`` when the budget holds over the whole
    projection, so "never within the horizon" is a value a check can compare (None with
    no budget)."""
    months_projected: int
    largest_item_final: str
    largest_item_share_final: float


@calc("ops.cost_projection")
def cost_projection(inputs: CostProjectionInput) -> CostProjectionOutput:
    """Project running costs that grow at different monthly rates against a budget."""
    path = [
        {i.name: i.monthly_cost * (1 + i.monthly_growth) ** t for i in inputs.items}
        for t in range(inputs.months)
    ]
    totals = [sum(m.values()) for m in path]
    over = None
    if inputs.monthly_budget is not None:
        over = next((k + 1 for k, v in enumerate(totals) if v > inputs.monthly_budget), None)
    last = path[-1]
    top = max(last, key=lambda n: last[n])
    return CostProjectionOutput(
        month_totals=totals,
        total=sum(totals),
        final_month=totals[-1],
        first_month_over_budget=over,
        month_over_budget_or_beyond=(
            None
            if inputs.monthly_budget is None
            else over
            if over is not None
            else inputs.months + 1
        ),
        months_projected=inputs.months,
        largest_item_final=top,
        largest_item_share_final=last[top] / totals[-1] if totals[-1] > 0 else 0.0,
    )


class RateLimitInput(CalcInput):
    calls_per_item: float = Field(gt=0)
    items_per_run: int = Field(ge=1, le=10_000_000)
    runs_per_day: float = Field(gt=0, le=1440)
    run_minutes: float = Field(gt=0, le=1440)
    """Minutes over which one run's calls are spread."""
    retry_share: float = Field(default=0.0, ge=0, le=10)
    """Extra calls from retries, as a share of first attempts."""
    limit_per_minute: float | None = Field(default=None, gt=0)
    limit_per_day: float | None = Field(default=None, gt=0)


class RateLimitOutput(CalcOutput):
    calls_per_run: float
    calls_per_day: float
    peak_per_minute: float
    """Calls per run / run minutes (assumes even spacing; bursts are worse)."""
    minute_utilization: float | None
    day_utilization: float | None
    max_items_per_run: int | None
    """Largest run that stays within both limits at this pace."""


@calc("ops.rate_limit_budget")
def rate_limit_budget(inputs: RateLimitInput) -> RateLimitOutput:
    """Calls a job makes against an API's per-minute and per-day limits."""
    i = inputs
    per_item = i.calls_per_item * (1 + i.retry_share)
    per_run = per_item * i.items_per_run
    per_day = per_run * i.runs_per_day
    peak = per_run / i.run_minutes
    caps = []
    if i.limit_per_minute is not None:
        caps.append(i.limit_per_minute * i.run_minutes / per_item)
    if i.limit_per_day is not None:
        caps.append(i.limit_per_day / i.runs_per_day / per_item)
    return RateLimitOutput(
        calls_per_run=per_run,
        calls_per_day=per_day,
        peak_per_minute=peak,
        minute_utilization=peak / i.limit_per_minute if i.limit_per_minute else None,
        day_utilization=per_day / i.limit_per_day if i.limit_per_day else None,
        max_items_per_run=math.floor(min(caps) + 1e-9) if caps else None,
    )


class RetryInput(CalcInput):
    failure_probability: float = Field(ge=0, lt=1)
    """Chance one attempt fails (independent attempts)."""
    max_retries: int = Field(ge=0, le=20)
    layers: int = Field(default=1, ge=1, le=10)
    """Stacked services that each retry the call below them."""
    base_rate: float | None = Field(default=None, gt=0)
    """Calls per second arriving at the top."""


class RetryOutput(CalcOutput):
    expected_attempts_per_layer: float
    expected_load_multiplier: float
    """Expected calls reaching the bottom per top-level call: attempts per layer ^ layers."""
    worst_case_multiplier: float
    """(max retries + 1) ^ layers: every attempt fails."""
    failure_after_retries: float
    """Chance a single layer's call still fails after all retries."""
    bottom_rate: float | None


@calc("ops.retry_amplification")
def retry_amplification(inputs: RetryInput) -> RetryOutput:
    """How retries multiply load on a failing dependency, layer by layer."""
    p, r, n = inputs.failure_probability, inputs.max_retries, inputs.layers
    e = (1 - p ** (r + 1)) / (1 - p) if p > 0 else 1.0
    mult = e**n
    return RetryOutput(
        expected_attempts_per_layer=e,
        expected_load_multiplier=mult,
        worst_case_multiplier=float((r + 1) ** n),
        failure_after_retries=p ** (r + 1),
        bottom_rate=inputs.base_rate * mult if inputs.base_rate is not None else None,
        warnings=(
            ["Failures under overload are not independent: retries make them worse."]
            if p > 0.2
            else []
        ),
    )


class Component(CalcInput):
    name: str = Field(min_length=1, max_length=80)
    availability: float = Field(gt=0, le=1)
    replicas: int = Field(default=1, ge=1, le=100)
    """Independent copies, any one of which is enough."""


class AvailabilityInput(CalcInput):
    components: list[Component] = Field(min_length=1, max_length=200)
    """All are needed (in series)."""
    target: float | None = Field(default=None, gt=0, le=1)

    @field_validator("components")
    @classmethod
    def _unique(cls, v: list[Component]) -> list[Component]:
        if len({c.name for c in v}) != len(v):
            raise ValueError("component names must be unique")
        return v


class AvailabilityOutput(CalcOutput):
    availability: float
    downtime_minutes_per_month: float
    """(1 - availability) x 30 days."""
    weakest_component: str
    meets_target: bool | None


@calc("ops.service_availability")
def service_availability(inputs: AvailabilityInput) -> AvailabilityOutput:
    """Availability of a chain of required components, some with redundant copies."""
    each = {c.name: 1 - (1 - c.availability) ** c.replicas for c in inputs.components}
    total = float(np.prod(list(each.values())))
    return AvailabilityOutput(
        availability=total,
        downtime_minutes_per_month=(1 - total) * 30 * 24 * 60,
        weakest_component=min(each, key=lambda n: each[n]),
        meets_target=total >= inputs.target if inputs.target is not None else None,
        warnings=["Copies are treated as failing independently; shared causes break that."],
    )


class RunDurationsInput(CalcInput):
    durations_minutes: list[float] = Field(min_length=3, max_length=100_000)
    """Oldest first."""
    deadline_minutes: float | None = Field(default=None, gt=0)

    @field_validator("durations_minutes")
    @classmethod
    def _pos(cls, v: list[float]) -> list[float]:
        if any(x < 0 for x in v):
            raise ValueError("durations cannot be negative")
        return v


class RunDurationsOutput(CalcOutput):
    median: float
    p95: float
    max: float
    share_over_deadline: float | None
    trend_per_run: float
    """Least-squares slope of duration on run number (minutes per run)."""
    runs_until_deadline: float | None
    """Runs until the fitted trend reaches the deadline (None when flat, falling or past)."""


@calc("ops.run_durations")
def run_durations(inputs: RunDurationsInput) -> RunDurationsOutput:
    """Tail and trend of a job's run times against its deadline."""
    x = np.asarray(inputs.durations_minutes, dtype=float)
    k = np.arange(len(x))
    slope, intercept = np.polyfit(k, x, 1)
    dl = inputs.deadline_minutes
    fitted_last = intercept + slope * (len(x) - 1)
    until = None
    if dl is not None and slope > 1e-12 and fitted_last < dl:
        until = float((dl - fitted_last) / slope)
    return RunDurationsOutput(
        median=float(np.median(x)),
        p95=float(np.percentile(x, 95)),
        max=float(x.max()),
        share_over_deadline=float(np.mean(x > dl)) if dl is not None else None,
        trend_per_run=float(slope),
        runs_until_deadline=until,
    )


class ExpiringItem(CalcInput):
    name: str = Field(min_length=1, max_length=120)
    expires: date
    issued: date | None = None
    """When it was issued or last renewed. With ``auto_renews`` it shows whether a renewal
    that should already have happened did not."""
    auto_renews: bool = False


class ExpiryInput(CalcInput):
    items: list[ExpiringItem] = Field(min_length=1, max_length=5000)
    as_of: date
    warn_days: int = Field(default=30, ge=0, le=3650)
    overdue_fraction: float = Field(default=0.25, gt=0, lt=1)
    """An automatically renewed item with less than this share of its life left counts as
    overdue: renewal is due about two-thirds of the way through, so it should have run."""


class ExpiryRow(CalcRecord):
    name: str
    days_left: int


class ExpiryOutput(CalcOutput):
    rows: list[ExpiryRow]
    expired: int
    expiring_soon: int
    """0 to warn_days days left."""
    soonest: str
    soonest_days_left: int
    overdue_renewals: int | None
    """Automatically renewed items, not yet expired, with less than ``overdue_fraction`` of
    their life left: a renewal that should have happened and did not. None when no
    automatically renewed item gives its issue date."""


@calc("ops.expiry_scan")
def expiry_scan(inputs: ExpiryInput) -> ExpiryOutput:
    """Credentials, certificates, domains and contracts by days left before they expire, and
    automatic renewals that are overdue."""
    rows = sorted(
        (ExpiryRow(name=i.name, days_left=(i.expires - inputs.as_of).days) for i in inputs.items),
        key=lambda r: r.days_left,
    )
    auto = [i for i in inputs.items if i.auto_renews]
    dated = [i for i in auto if i.issued is not None and i.expires > i.issued]
    overdue: int | None = None
    if dated or not auto:
        overdue = sum(
            1
            for i in dated
            if 0
            <= (i.expires - inputs.as_of).days
            < inputs.overdue_fraction * (i.expires - i.issued).days  # type: ignore[operator]
        )
    warnings = []
    if auto and len(dated) < len(auto):
        warnings.append(
            f"{len(auto) - len(dated)} automatically renewed item(s) give no issue date, so "
            "an overdue renewal cannot be seen for them."
        )
    return ExpiryOutput(
        rows=rows,
        expired=sum(1 for r in rows if r.days_left < 0),
        expiring_soon=sum(1 for r in rows if 0 <= r.days_left <= inputs.warn_days),
        soonest=rows[0].name,
        soonest_days_left=rows[0].days_left,
        overdue_renewals=overdue,
        warnings=warnings,
    )


# ======================================================================================
# UI design and quality of life
# ======================================================================================


class AxisInput(CalcInput):
    values: list[float] = Field(min_length=2, max_length=10_000)
    """Bar heights."""
    axis_min: float
    """Where the bars start (the baseline)."""


class AxisOutput(CalcOutput):
    actual_ratio: float | None
    """Largest value / smallest value (None unless the smallest is positive)."""
    shown_ratio: float | None
    """Longest bar / shortest bar as drawn."""
    lie_factor: float | None
    """(shown ratio - 1) / (actual ratio - 1)."""
    baseline_at_zero: bool
    bars_hidden: int
    """Bars at or below the baseline (drawn with no length)."""


@calc("display.axis_exaggeration")
def axis_exaggeration(inputs: AxisInput) -> AxisOutput:
    """How much a bar chart with a baseline above zero exaggerates differences."""
    lo, hi = min(inputs.values), max(inputs.values)
    base = inputs.axis_min
    actual = hi / lo if lo > 0 else None
    shown = (hi - base) / (lo - base) if lo > base else None
    lf = None
    if actual is not None and shown is not None and actual != 1:
        lf = (shown - 1) / (actual - 1)
    return AxisOutput(
        actual_ratio=actual,
        shown_ratio=shown,
        lie_factor=lf,
        baseline_at_zero=base == 0,
        bars_hidden=sum(1 for v in inputs.values if v <= base),
    )


class Metric(CalcInput):
    name: str = Field(min_length=1, max_length=80)
    value: float
    standard_error: float = Field(gt=0)
    shown_decimals: int = Field(ge=0, le=12)


class PrecisionInput(CalcInput):
    metrics: list[Metric] = Field(min_length=1, max_length=1000)


class PrecisionRow(CalcRecord):
    name: str
    justified_decimals: int
    """Decimals down to the standard error's first significant digit."""
    excess_decimals: int
    noise_share: float | None
    """Standard error / |value|."""


class PrecisionOutput(CalcOutput):
    rows: list[PrecisionRow]
    over_precise: int
    max_excess_decimals: int


@calc("display.precision_check")
def precision_check(inputs: PrecisionInput) -> PrecisionOutput:
    """Digits shown beyond what a number's uncertainty supports."""
    rows = []
    for m in inputs.metrics:
        just = max(0, -math.floor(math.log10(m.standard_error)))
        rows.append(
            PrecisionRow(
                name=m.name,
                justified_decimals=just,
                excess_decimals=max(m.shown_decimals - just, 0),
                noise_share=m.standard_error / abs(m.value) if m.value else None,
            )
        )
    return PrecisionOutput(
        rows=rows,
        over_precise=sum(1 for r in rows if r.excess_decimals > 0),
        max_excess_decimals=max(r.excess_decimals for r in rows),
    )


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    chans = []
    for k in range(3):
        c = int(h[2 * k : 2 * k + 2], 16) / 255
        chans.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2]


class ContrastInput(CalcInput):
    foreground: str = Field(pattern=r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
    background: str = Field(pattern=r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


class ContrastOutput(CalcOutput):
    foreground_luminance: float
    background_luminance: float
    ratio: float
    passes_aa_text: bool
    """At least 4.5 : 1."""
    passes_aa_large_text: bool
    """At least 3 : 1 (also the bar for icons, chart lines and other non-text)."""
    passes_aaa_text: bool
    """At least 7 : 1."""


@calc("display.contrast_ratio")
def contrast_ratio(inputs: ContrastInput) -> ContrastOutput:
    """WCAG contrast ratio between two sRGB colours."""
    a, b = _luminance(inputs.foreground), _luminance(inputs.background)
    ratio = (max(a, b) + 0.05) / (min(a, b) + 0.05)
    return ContrastOutput(
        foreground_luminance=a,
        background_luminance=b,
        ratio=ratio,
        passes_aa_text=ratio >= 4.5,
        passes_aa_large_text=ratio >= 3,
        passes_aaa_text=ratio >= 7,
    )


class TruncationInput(CalcInput):
    labels: list[str] = Field(min_length=1, max_length=10_000)
    max_chars: int = Field(ge=2, le=500)
    """Characters that fit, including the ellipsis when a label is cut."""

    @field_validator("labels")
    @classmethod
    def _unique(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError("labels must be unique")
        return v


class TruncationOutput(CalcOutput):
    truncated: int
    collision_groups: list[list[str]]
    """Labels that read the same once cut."""
    labels_in_collisions: int
    min_chars_unique: int
    """Smallest width at which no two labels read the same."""


def _cut(label: str, n: int) -> str:
    return label if len(label) <= n else label[: n - 1] + "…"


@calc("display.label_truncation")
def label_truncation(inputs: TruncationInput) -> TruncationOutput:
    """Labels cut to fit a column, and the ones that become indistinguishable."""

    def groups(n: int) -> list[list[str]]:
        by: dict[str, list[str]] = {}
        for lab in inputs.labels:
            by.setdefault(_cut(lab, n), []).append(lab)
        return [g for g in by.values() if len(g) > 1]

    g = groups(inputs.max_chars)
    longest = max(len(lab) for lab in inputs.labels)
    need = next((n for n in range(2, longest + 1) if not groups(n)), longest)
    return TruncationOutput(
        truncated=sum(1 for lab in inputs.labels if len(lab) > inputs.max_chars),
        collision_groups=g,
        labels_in_collisions=sum(len(x) for x in g),
        min_chars_unique=need,
    )


_KLM = {"K": 0.28, "P": 1.1, "B": 0.1, "H": 0.4, "M": 1.35}


class Flow(CalcInput):
    name: str = Field(min_length=1, max_length=80)
    operators: str = Field(min_length=1, max_length=2000)
    """Keystroke-level operators separated by spaces: K (key), P (point), B (button press
    or release; a click is B B), H (move hand between mouse and keyboard), M (mental
    preparation)."""

    @field_validator("operators")
    @classmethod
    def _known(cls, v: str) -> str:
        bad = {t for t in v.split() if t.upper() not in _KLM}
        if bad:
            raise ValueError(f"unknown operators {sorted(bad)}; use K, P, B, H, M")
        return v


class StepsInput(CalcInput):
    flows: list[Flow] = Field(min_length=1, max_length=50)
    keystroke_seconds: float = Field(default=0.28, gt=0, le=2)
    """0.28 s for an average typist; 0.12 to 0.2 for a fast one."""


class FlowRow(CalcRecord):
    name: str
    seconds: float
    operators: dict[str, int]


class StepsOutput(CalcOutput):
    rows: list[FlowRow]
    fastest: str
    saving_vs_slowest: float
    """Seconds saved by the fastest flow against the slowest."""


@calc("display.steps_to_act")
def steps_to_act(inputs: StepsInput) -> StepsOutput:
    """Keystroke-level estimate of how long a task takes in each interface flow."""
    times = dict(_KLM, K=inputs.keystroke_seconds)
    rows = []
    for f in inputs.flows:
        ops = [t.upper() for t in f.operators.split()]
        rows.append(
            FlowRow(name=f.name, seconds=sum(times[o] for o in ops), operators=dict(Counter(ops)))
        )
    fast = min(rows, key=lambda r: r.seconds)
    slow = max(rows, key=lambda r: r.seconds)
    return StepsOutput(rows=rows, fastest=fast.name, saving_vs_slowest=slow.seconds - fast.seconds)


class ChangeFramingInput(CalcInput):
    before: float
    after: float
    """Both as decimals of the same rate (0.02 is 2%)."""


class ChangeFramingOutput(CalcOutput):
    point_change: float
    """after - before, decimal (0.01 is one percentage point)."""
    basis_points: float
    relative_change: float | None
    """after / before - 1 (None when before is 0)."""


@calc("display.change_framing")
def change_framing(inputs: ChangeFramingInput) -> ChangeFramingOutput:
    """A change in a rate stated in points and as a relative change, side by side."""
    d = inputs.after - inputs.before
    return ChangeFramingOutput(
        point_change=d,
        basis_points=d * 10_000,
        relative_change=inputs.after / inputs.before - 1 if inputs.before else None,
    )


class RoundedSharesInput(CalcInput):
    values: list[float] = Field(min_length=2, max_length=1000)
    decimals: int = Field(default=0, ge=0, le=3)
    """Decimals shown on each percentage."""

    @field_validator("values")
    @classmethod
    def _pos(cls, v: list[float]) -> list[float]:
        if any(x < 0 for x in v) or sum(v) <= 0:
            raise ValueError("values must be non-negative with a positive total")
        return v


class RoundedSharesOutput(CalcOutput):
    exact_percent: list[float]
    rounded_percent: list[float]
    """Each share rounded half up on its own."""
    rounded_sum: float
    off_by: float
    """Rounded sum - 100."""
    largest_remainder_percent: list[float]
    """Shares rounded so they add to exactly 100 (largest remainder method)."""


@calc("display.rounded_shares")
def rounded_shares(inputs: RoundedSharesInput) -> RoundedSharesOutput:
    """Percent shares that are rounded one by one stop adding up to 100."""
    total = sum(inputs.values)
    scale = 10**inputs.decimals
    exact = [100 * v / total for v in inputs.values]
    units = [e * scale for e in exact]
    naive = [math.floor(u + 0.5 + 1e-9) / scale for u in units]
    floors = [math.floor(u + 1e-9) for u in units]
    short = round(100 * scale - sum(floors))
    order = sorted(range(len(units)), key=lambda k: units[k] - floors[k], reverse=True)
    for k in order[: max(short, 0)]:
        floors[k] += 1
    s = round(sum(naive), inputs.decimals + 2)
    return RoundedSharesOutput(
        exact_percent=exact,
        rounded_percent=naive,
        rounded_sum=s,
        off_by=round(s - 100, inputs.decimals + 2),
        largest_remainder_percent=[f / scale for f in floors],
    )
