"""The trade check: each real position against its plan, signals and journal, without a model.

For every position opened in the lookback window (``checks.lookback_days``) the check finds
the plan it most likely followed (same symbol, made around the time it was opened; the same
contract scores highest), the latest signal on the symbol before it, and the nearest journal
note. Then it looks for:

=====================  ==========================================================  ========
check                  raised when                                                 severity
=====================  ==========================================================  ========
``contract_differs``   strike, expiry, call/put or buy/sell differ from the plan   high
``off_size``           size differs from the plan's by more than the tolerance     medium+
``over_budget``        cost is over the plan's maximum                             high
``price_outside``      paid above (or sold below) the plan's range, beyond         medium
                       the tolerance
``entered_late``       opened after the plan's deadline                            medium
``entered_early``      opened before the plan was valid                            low
``plan_blocked``       the plan was blocked or cancelled                           high
``against_signal``     the position bets against the latest signal                 high
``no_plan``            no plan for the symbol at all (when a plan source is set)    medium
``no_journal_note``    no journal note on the symbol around an entry that followed  low
                       no plan (when a source keeps a journal; a plan already
                       says why the trade was made)
``exit_not_done``      an exit plan's deadline passed and the position is open,    high,
                       or was held until it expired or was assigned                medium
``exit_price_off``     closed outside the exit plan's range                        medium
=====================  ==========================================================  ========

A position's entry is its first day of fills (and the rest of the order that opened it);
each later addition is checked on its own. A check about a whole multi-leg trade is asked
about one of its legs.

What the check establishes is recorded as a finding (it is a fact: the fill and the plan
differ, with every number from ``trades.compare_to_plan``). What it cannot know is why, so
each finding also becomes one question, about one named trade, with the numbers, the
comparison side by side, and what the difference could cost. A question already asked about
a position is never asked again; at most ``checks.max_questions`` new questions are asked
per run, the most severe first (the rest wait for the next run).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, time, timedelta
from decimal import Decimal
from typing import Any

from questionme.brokers.plans import (
    Direction,
    JournalNote,
    Plan,
    PlanBundle,
    PlanLeg,
    Signal,
    combined_bet,
    exposure,
)
from questionme.brokers.positions import Position, build_positions, expiry_close
from questionme.brokers.schema import (
    AssetClass,
    Fill,
    FillEvent,
    Instrument,
    OptionRight,
    Side,
    money,
    plain,
)
from questionme.brokers.settings import CheckSettings
from questionme.config.priorities import Priority, floor, touched
from questionme.present.build import PresentationOut, build_presentation
from questionme.present.data import DataSources, PresentationError
from questionme.review.quality import numbers_in, output_numbers, specificity_problems
from questionme.review.service import resolve_target
from questionme.review.untrusted import clean
from questionme.schedule.calendar import MARKET_TZ
from questionme.schemas import (
    Actor,
    CheckedItem,
    Domain,
    Evidence,
    EvidenceStatus,
    Figure,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    Question,
    QuestionCategory,
    QuestionKind,
    QuestionProvenance,
    Review,
    ReviewDepth,
    ReviewStatus,
    Severity,
    SourceKind,
    SourceRef,
    StopReason,
    TargetKind,
    Verification,
    VerificationMethod,
    utcnow,
)
from questionme.schemas.common import SEVERITY_RANK
from questionme.store import Store

log = logging.getLogger(__name__)

CHECK_PREFIX = "trades."
PROVIDER = "questionme"
MODEL = "trade-check"
LOCATOR_SCHEME = "trades:"
WHY_TOOLS_CANNOT = (
    "QuestionMe can see what was filled and what was planned, but not why the trade was made this "
    "way; only you know that."
)


# --------------------------------------------------------------------------------------
# Formatting (code writes every number; each one is an output of the calculation)
# --------------------------------------------------------------------------------------


def _num(value: float | Decimal | None) -> str:
    if value is None:
        return "n/a"
    return plain(Decimal(str(value)))


def _usd(value: float | Decimal | None) -> str:
    if value is None:
        return "n/a"
    return money(Decimal(str(value)))


def _when(dt: datetime, time_known: bool = True) -> str:
    local = dt.astimezone(MARKET_TZ)
    return local.strftime("%Y-%m-%d %H:%M ET") if time_known else local.strftime("%Y-%m-%d")


def _contract(instrument: Instrument) -> str:
    return instrument.describe()


def _verb(side: Side) -> str:
    return "bought" if side is Side.BUY else "sold"


def _after(out: dict[str, Any]) -> str:
    """``40 minutes after`` or, from two hours, ``18 hours after`` (both calc outputs); by
    calendar day (``2 days after``) when only the day is known."""
    minutes = out.get("minutes_after_deadline")
    if minutes is None:
        days = out.get("days_after_deadline")
        if days:
            return f"{_num(days)} {'day' if days == 1 else 'days'} after"
        return "on a day after"
    if minutes >= 120 and out.get("hours_after_deadline") is not None:
        return f"{_num(out['hours_after_deadline'])} hours after"
    return f"{_num(minutes)} minutes after"


def _still_open(quantity: float | Decimal, instrument: Instrument) -> str:
    """``1 contract is still open`` or ``30 shares are still open``."""
    one = Decimal(str(quantity)) == 1
    if instrument.is_option:
        unit = "contract is" if one else "contracts are"
    else:
        unit = "share is" if one else "shares are"
    return f"{_num(quantity)} {unit} still open"


def _units(quantity: float | Decimal, instrument: Instrument) -> str:
    """``2 contracts`` or ``30 shares``."""
    one = Decimal(str(quantity)) == 1
    if instrument.is_option:
        return f"{_num(quantity)} {'contract' if one else 'contracts'}"
    return f"{_num(quantity)} {'share' if one else 'shares'}"


def _sized(quantity: float | Decimal, instrument: Instrument) -> str:
    """``2 contracts of the NKE 2027-01-15 $35.00 put`` or ``30 NKE shares``."""
    if instrument.is_option:
        unit = "contract" if Decimal(str(quantity)) == 1 else "contracts"
        return f"{_num(quantity)} {unit} of the {_contract(instrument)}"
    return f"{_num(quantity)} {_contract(instrument)}"


# --------------------------------------------------------------------------------------
# Matching
# --------------------------------------------------------------------------------------


def _plan_time(plan: Plan) -> datetime | None:
    return plan.created_at or plan.valid_from


def _leg_matches(plan: Plan, instrument: Instrument, side: Side | None = None) -> bool:
    return any(
        leg.instrument.key == instrument.key and (side is None or leg.side is side)
        for leg in plan.legs
    )


def match_plan(position: Position, plans: Sequence[Plan], checks: CheckSettings) -> Plan | None:
    """The entry plan this position most likely followed, or ``None``."""
    opened = position.opened_at
    best: tuple[tuple[int, float], Plan] | None = None
    for plan in plans:
        if plan.action != "open" or plan.symbol != position.instrument.symbol:
            continue
        t = _plan_time(plan)
        if t is not None and t > opened + timedelta(hours=checks.match_before_hours):
            continue
        reference = plan.valid_until or t
        if reference is not None and reference < opened - timedelta(days=checks.match_after_days):
            continue
        if t is None and plan.valid_until is None:
            continue  # a plan with no time at all cannot be placed against a trade
        if _leg_matches(plan, position.instrument, position.side):
            score = 3
        elif any(
            leg.instrument.right == position.instrument.right and leg.side is position.side
            for leg in plan.legs
        ):
            score = 2
        else:
            score = 1
        gap = abs(((t or plan.valid_until) - opened).total_seconds())  # type: ignore[operator]
        key = (score, -gap)
        if best is None or key > best[0]:
            best = (key, plan)
    return best[1] if best else None


def _day_of(at: datetime) -> tuple[datetime, datetime]:
    """The start and end of ``at``'s day in market time."""
    start = datetime.combine(at.astimezone(MARKET_TZ).date(), time(0), MARKET_TZ)
    return start, start + timedelta(days=1)


def latest_signal(
    position: Position, signals: Sequence[Signal], checks: CheckSettings
) -> Signal | None:
    """The latest signal on the symbol before the position was opened.

    When the export gives only the day of the trade, a signal that day may have come before
    or after it: the signal is then the latest one through that day, unless the day's signals
    (with the one before them) disagree, when it cannot be told which the trade followed
    (``None``)."""
    opened = position.opened_at
    mine = [s for s in signals if s.symbol.upper() == position.instrument.symbol]
    if position.time_known:
        since = opened - timedelta(hours=checks.signal_hours)
        found = [s for s in mine if since <= s.at <= opened]
        return max(found, key=lambda s: s.at) if found else None
    start, end = _day_of(opened)
    since = start - timedelta(hours=checks.signal_hours)
    before = [s for s in mine if since <= s.at < start]
    candidates = [s for s in mine if start <= s.at < end]
    if before:
        candidates.append(max(before, key=lambda s: s.at))
    if not candidates or len({s.direction for s in candidates}) > 1:
        return None
    return max(candidates, key=lambda s: s.at)


def nearest_note(
    position: Position, notes: Sequence[JournalNote], checks: CheckSettings
) -> JournalNote | None:
    opened = position.opened_at
    sym = position.instrument.symbol
    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])")
    window_start = opened - timedelta(hours=checks.journal_hours)
    window_end = opened + timedelta(hours=24)
    found = [
        n
        for n in notes
        if window_start <= n.at <= window_end
        and (sym in {s.upper() for s in n.symbols} or pattern.search(n.text))
    ]
    return min(found, key=lambda n: abs((n.at - opened).total_seconds())) if found else None


def position_bet(
    position: Position, plan: Plan | None, together: Sequence[Fill] = ()
) -> Direction | None:
    """Which way the position bets, or ``None`` when its own leg does not say.

    One leg of a spread does not bet alone: a bull call spread's short call is part of a
    bullish trade. So a position that is a leg of its multi-leg plan bets the plan's way; one
    opened in the same order as other contracts bets the way of the order's legs. ``None``
    (not known) when the legs do not settle it.

    A call sold on its own is ``None`` too: against shares held (a covered call) it caps a
    gain rather than betting on a fall, and the shares may have been bought before the
    imported history began, so the trades read cannot tell a covered call from a bearish one.
    """
    inst, side = position.instrument, position.side
    if plan is not None and plan.single is None and _leg_matches(plan, inst, side):
        return plan.bets()
    if together:
        legs = {(f.instrument.key, f.side): (f.instrument, f.side) for f in together}
        return combined_bet(list(legs.values()))
    if inst.is_option and inst.right is OptionRight.CALL and side is Side.SELL:
        return None
    return exposure(inst, side)


def _conflicts(bet: Direction | None, signal: Signal) -> bool:
    if signal.direction == "avoid":
        return True
    return (bet == "bullish" and signal.direction == "bearish") or (
        bet == "bearish" and signal.direction == "bullish"
    )


# --------------------------------------------------------------------------------------
# Issues
# --------------------------------------------------------------------------------------


@dataclass
class Issue:
    check: str
    position: Position
    severity: Severity
    kind: HypothesisKind
    categories: list[QuestionCategory]
    domains: list[Domain]
    statement: str
    finding: str
    question: str
    why: str
    resolve: str
    figures: list[tuple[str, str]]
    """(label, output key) pairs shown as figures."""
    calc_key: str = "entry"
    plan: Plan | None = None
    signal: Signal | None = None
    note: JournalNote | None = None
    present: bool = False
    """Show the plan and the fill side by side."""
    part: str = ""
    """Set for an addition to a position (``add:<first fill id>``): asked apart from the
    opening entry, under its own fingerprint and calculation."""
    trade: tuple[str, ...] | None = None
    """The multi-leg order or plan this leg belongs to: a check that is about the whole
    trade (no plan, against a signal, a missed exit) is asked about one leg, not each."""

    @property
    def check_id(self) -> str:
        return CHECK_PREFIX + self.check

    @property
    def fingerprint(self) -> str:
        return f"chk:{self.check_id}" + (f":{self.part}" if self.part else "")


@dataclass
class _Calc:
    inputs: dict[str, Any]
    result: Any = None


def _terms(instrument: Instrument, side: Side) -> dict[str, Any]:
    out: dict[str, Any] = {"symbol": instrument.symbol, "side": side.value}
    if instrument.is_option:
        assert instrument.right
        assert instrument.strike
        assert instrument.expiry
        out |= {
            "right": instrument.right.value,
            "strike": float(instrument.strike),
            "expiry": instrument.expiry.isoformat(),
        }
    return out


def _plan_leg(plan: Plan, position: Position) -> PlanLeg:
    """The plan's leg that this position is (or should have been)."""
    legs = plan.legs
    leg = next((lg for lg in legs if lg.instrument.key == position.instrument.key), None)
    if leg is None:
        leg = next((lg for lg in legs if lg.side is position.side), legs[0])
    return leg


def _f(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def entry_inputs(
    position: Position,
    plan: Plan | None,
    signal: Signal | None,
    note: JournalNote | None,
    checks: CheckSettings,
    *,
    sized: bool = True,
    quantity: Decimal | None = None,
) -> dict[str, Any]:
    """Inputs for ``trades.compare_to_plan``. ``sized`` False leaves the plan's size out;
    ``quantity`` replaces the position's (an addition is sized by what it brought the
    position to)."""
    inputs: dict[str, Any] = {
        "filled": _terms(position.instrument, position.side),
        "quantity": float(position.quantity if quantity is None else quantity),
        "average_price": _f(position.average_entry),
        "multiplier": float(position.instrument.multiplier),
        "fees": _f(position.entry_fees),
        "executed_at": position.opened_at.isoformat(),
        "time_known": position.time_known,
        "price_tolerance_pct": float(checks.price_tolerance_pct),
        "size_tolerance_pct": float(checks.size_tolerance_pct),
        "late_grace_minutes": float(checks.late_grace_minutes),
        "signal_at": signal.at.isoformat() if signal else None,
        "note_at": note.at.isoformat() if note else None,
    }
    if plan is not None:
        single = plan.single is not None
        leg = _plan_leg(plan, position)
        # A ratio leg (the 2 in a 1x2 spread) is that many times the plan's quantity.
        planned_quantity = plan.quantity * leg.ratio if plan.quantity is not None else None
        inputs |= {
            "planned": _terms(leg.instrument, leg.side),
            "plan_quantity": _f(planned_quantity) if sized else None,
            # A multi-leg plan's range is a net per spread: not comparable with one leg.
            "plan_price_low": _f(plan.price_low) if single else None,
            "plan_price_high": _f(plan.price_high) if single else None,
            "plan_max_cost": _f(plan.max_cost) if single else None,
            "plan_valid_from": plan.valid_from.isoformat() if plan.valid_from else None,
            "plan_valid_until": plan.valid_until.isoformat() if plan.valid_until else None,
        }
    return {k: v for k, v in inputs.items() if v is not None}


def _differences(out: dict[str, Any]) -> list[str]:
    """What the plan named where the fill differs: ``the $40.00 strike``, ``a call``."""
    parts: list[str] = []
    planned = out["planned"]
    for name in out["contract_differences"]:
        if name == "strike":
            parts.append(f"the {_usd(out['plan_strike'])} strike")
        elif name == "expiry":
            parts.append(f"the {out['plan_expiry']} expiry")
        elif name == "right":
            parts.append(f"a {planned['right']}" if planned["right"] else "shares")
        elif name == "side":
            parts.append("a purchase" if planned["side"] == "buy" else "a sale")
    return parts


def entry_issues(
    position: Position,
    out: dict[str, Any],
    *,
    plan: Plan | None,
    signal: Signal | None,
    note: JournalNote | None,
    bundle: PlanBundle,
    together: Sequence[Fill] = (),
    covered: bool = False,
    added: str = "",
) -> list[Issue]:
    """``added``: ``add`` for an addition to a position (its own fills), ``held`` for what
    an addition brought the position to (its size)."""
    issues: list[Issue] = []
    inst = position.instrument
    if added == "held":
        what = f"added to the {_contract(inst)} to hold {_units(out['fill_quantity'], inst)}"
    else:
        verb = "added" if added == "add" else _verb(position.side)
        what = f"{verb} {_sized(out['fill_quantity'], inst)}"
    if together:
        what += " in a multi-leg order"
    when = _when(position.opened_at, position.time_known)
    common = {"position": position, "plan": plan, "signal": signal, "note": note}
    plan_from = f"the {plan.source} plan" if plan else ""
    if plan is not None:
        diffs = _differences(out)
        if diffs:
            listed = (
                " and ".join(diffs)
                if len(diffs) <= 2
                else ", ".join(diffs[:-1]) + " and " + diffs[-1]
            )
            issues.append(
                Issue(
                    check="contract_differs",
                    severity=Severity.HIGH,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.EXECUTION, QuestionCategory.LOGIC_FLAW],
                    domains=[Domain.DERIVATIVES, Domain.MICROSTRUCTURE_EXECUTION],
                    statement=f"The position differs from {plan_from}, which named {listed}.",
                    finding=f"On {when} you {what}, but {plan_from} named {listed}.",
                    question=f"On {when} you {what}, but {plan_from} named {listed}: was the "
                    "change deliberate, and does the plan's reasoning still hold for the contract "
                    "you hold?",
                    why="A different strike, expiry or side changes the break-even, the odds and "
                    "the time the trade has to work, so the plan's thesis and sizing may no "
                    "longer describe the position you actually hold.",
                    resolve="Say whether the change was deliberate and why; if it was a slip, "
                    "decide whether to fix the position or update the plan.",
                    figures=[
                        ("Strike filled", "fill_strike"),
                        ("Strike planned", "plan_strike"),
                        ("Expiry difference (days)", "expiry_difference_days"),
                    ],
                    present=True,
                    **common,
                )
            )
        if out["size_off_plan"]:
            bigger = (out["quantity_difference"] or 0) > 0
            pct = abs(out["quantity_difference_pct"] or 0)
            sev = Severity.HIGH if bigger and pct >= 50 else Severity.MEDIUM
            cost = (
                f" and cost {_usd(out['position_cost'])}"
                if out["position_cost"] is not None
                else ""
            )
            issues.append(
                Issue(
                    check="off_size",
                    severity=sev,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.RISK, QuestionCategory.EXECUTION],
                    domains=[Domain.PORTFOLIO_RISK],
                    statement=f"The position's size differs from {plan_from}'s by more than the "
                    "tolerance.",
                    finding=f"On {when} you {what}; {plan_from} sized it at "
                    f"{_num(out['plan_quantity'])} ({_num(pct)}% "
                    f"{'more' if bigger else 'fewer'}){cost}.",
                    question=f"You {what} on {when} where {plan_from} sized it at "
                    f"{_num(out['plan_quantity'])} ({_num(pct)}% {'more' if bigger else 'fewer'}): "
                    f"what led to the {'larger' if bigger else 'smaller'} size?",
                    why=(
                        "Size sets how much the trade can lose; a larger position than planned "
                        "puts more of the budget at risk than the plan accepted."
                        if bigger
                        else "A smaller position than planned limits what the trade can earn, so "
                        "its result will not show whether the plan works at the size it was meant "
                        "for."
                    ),
                    resolve="Say why the size changed, and whether the plan's sizing rule should "
                    "change or the position should be resized.",
                    figures=[
                        ("Filled quantity", "fill_quantity"),
                        ("Planned quantity", "plan_quantity"),
                        ("Difference (%)", "quantity_difference_pct"),
                    ],
                    present=True,
                    **common,
                )
            )
        if out["over_max_cost"] and not out["size_off_plan"]:
            issues.append(
                Issue(
                    check="over_budget",
                    severity=Severity.HIGH,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.RISK],
                    domains=[Domain.PORTFOLIO_RISK],
                    statement=f"The position cost more than {plan_from}'s maximum.",
                    finding=f"The {_contract(inst)} opened on {when} cost "
                    f"{_usd(out['position_cost'])}, {_usd(out['max_cost_excess'])} over the "
                    f"{_usd(out['plan_max_cost'])} maximum of {plan_from}.",
                    question=f"The {_contract(inst)} you opened on {when} cost "
                    f"{_usd(out['position_cost'])}, {_usd(out['max_cost_excess'])} over the "
                    f"{_usd(out['plan_max_cost'])} maximum of {plan_from}: was going over the "
                    "budget a decision?",
                    why="The maximum cost is the most the plan was willing to lose on this trade, "
                    "so going over it means a full loss would cost more than your budget allowed.",
                    resolve="Say whether the extra cost was intended; if not, decide whether to "
                    "trim the position back to the plan's budget.",
                    figures=[
                        ("Position cost", "position_cost"),
                        ("Plan's maximum cost", "plan_max_cost"),
                        ("Over by", "max_cost_excess"),
                    ],
                    present=True,
                    **common,
                )
            )
        if out["price_outside_range"]:
            buy = position.side is Side.BUY
            edge = "plan_price_high" if buy else "plan_price_low"
            issues.append(
                Issue(
                    check="price_outside",
                    severity=Severity.MEDIUM,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.EXECUTION],
                    domains=[Domain.MICROSTRUCTURE_EXECUTION],
                    statement=f"The fill price is outside {plan_from}'s price range by more than "
                    "the tolerance.",
                    finding=f"You {what} on {when} at {_usd(out['average_price'])}, "
                    f"{_usd(out['price_beyond_range'])} a share "
                    f"({_num(out['price_beyond_range_pct'])}%) "
                    f"{'above the top' if buy else 'below the bottom'} of {plan_from}'s range "
                    f"({_usd(out[edge])}).",
                    question=f"You {what} on {when} at {_usd(out['average_price'])}, "
                    f"{_num(out['price_beyond_range_pct'])}% "
                    f"{'above the top' if buy else 'below the bottom'} of {plan_from}'s range at "
                    f"{_usd(out[edge])}: what made it worth {'paying' if buy else 'accepting'} "
                    "that price instead of waiting?",
                    why=f"{'Paying more' if buy else 'Selling for less'} than the plan allowed "
                    f"gave up {_usd(out['extra_cost'])} on this trade and lowers its expected "
                    "return; if it happens often, real results will trail the plan's record.",
                    resolve="Say why the price was accepted, and whether the plan's range is too "
                    "tight or the order should have waited.",
                    figures=[
                        ("Fill price", "average_price"),
                        ("Beyond the plan's range (per share)", "price_beyond_range"),
                        ("Given up against the plan", "extra_cost"),
                    ],
                    present=True,
                    **common,
                )
            )
        if out["entered_late"]:
            deadline = plan.valid_until
            assert deadline is not None
            late = _after(out)
            issues.append(
                Issue(
                    check="entered_late",
                    severity=Severity.MEDIUM,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.TIMING],
                    domains=[Domain.MICROSTRUCTURE_EXECUTION],
                    statement=f"The position was opened after {plan_from}'s deadline.",
                    finding=f"You {what} on {when}, {late} {plan_from}'s deadline of "
                    f"{_when(deadline)}.",
                    question=f"You {what} on {when}, {late} {plan_from}'s deadline of "
                    f"{_when(deadline)}: had the setup the plan was based on changed by then?",
                    why="A plan's deadline marks when its prices and odds stop applying, so a "
                    "late entry may rest on stale signals with a worse risk to reward than "
                    "planned.",
                    resolve="Say why the entry came late and whether the plan still held at that "
                    "time; if not, decide whether to keep the position.",
                    figures=[
                        ("Minutes after the deadline", "minutes_after_deadline"),
                        ("Days after the deadline", "days_after_deadline"),
                    ],
                    **common,
                )
            )
        if out["entered_early"]:
            start = plan.valid_from
            assert start is not None
            issues.append(
                Issue(
                    check="entered_early",
                    severity=Severity.LOW,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.TIMING],
                    domains=[Domain.MICROSTRUCTURE_EXECUTION],
                    statement=f"The position was opened before {plan_from} was valid.",
                    finding=f"You {what} on {when}, before {plan_from} became valid at "
                    f"{_when(start)}.",
                    question=f"You {what} on {when}, before {plan_from} became valid at "
                    f"{_when(start)}: what made this trade worth entering before the plan's "
                    "start?",
                    why="A plan that is not yet valid may still be waiting on a check or an "
                    "event, so entering early can take on risk the plan was waiting to rule out.",
                    resolve="Say what you knew that made the early entry safe, or tighten the "
                    "rule.",
                    figures=[("Hours before the plan was valid", "hours_before_start")],
                    **common,
                )
            )
        if plan.status in ("blocked", "cancelled"):
            because = f" ({'; '.join(plan.blocked_by[:3])})" if plan.blocked_by else ""
            issues.append(
                Issue(
                    check="plan_blocked",
                    severity=Severity.HIGH,
                    kind=HypothesisKind.CONTRADICTION,
                    categories=[QuestionCategory.PROCESS, QuestionCategory.RISK],
                    domains=[Domain.GAME_THEORY_BEHAVIOR],
                    statement=f"The position was opened although {plan_from} was {plan.status}.",
                    finding=f"You {what} on {when} although {plan_from} was marked "
                    f"{plan.status}{because}.",
                    question=f"You {what} on {when} although {plan_from} was marked "
                    f"{plan.status}{because}: what told you the reason for the block no longer "
                    "applied?",
                    why=f"A {plan.status} plan means its own checks said not to trade it, so this "
                    "position may carry the very risk the block was there to avoid.",
                    resolve="Say why you traded it anyway; if the block was wrong, fix what set "
                    "it.",
                    figures=[("Filled quantity", "fill_quantity")],
                    **common,
                )
            )
    elif "plans" in bundle.provides and bundle.complete:
        issues.append(
            Issue(
                check="no_plan",
                severity=Severity.MEDIUM,
                kind=HypothesisKind.BLIND_SPOT,
                categories=[QuestionCategory.PROCESS, QuestionCategory.MISSING_CONTEXT],
                domains=[Domain.GAME_THEORY_BEHAVIOR],
                statement="The position matches no plan, pick or instruction from any plan source.",
                finding=f"You {what} on {when}, and no plan source has a plan for {inst.symbol} "
                "around then.",
                question=f"You {what} on {when} with no plan for {inst.symbol} in any plan source: "
                "what was the reason for this trade, and should it be written down as a plan?",
                why="A trade without a plan has no target, exit or size rule to hold it to, so "
                "its result cannot be judged and the same impulse may repeat unnoticed.",
                resolve="Say why you took the trade; add it as a plan (with an exit) if you mean "
                "to keep it.",
                figures=[("Filled quantity", "fill_quantity"), ("Position cost", "position_cost")],
                **common,
            )
        )
    bet = None if covered else position_bet(position, plan, together)
    if signal is not None and bet is not None and _conflicts(bet, signal):
        if position.time_known and out.get("hours_after_signal") is not None:
            after = f"{_num(out['hours_after_signal'])} hours after"
            signal_figures = [("Hours after the signal", "hours_after_signal")]
        else:  # only the day is known: no hours to count
            after = f"on a day when the latest signal ({_when(signal.at)}) was"
            signal_figures = [("Filled quantity", "fill_quantity")]
        issues.append(
            Issue(
                check="against_signal",
                severity=Severity.HIGH,
                kind=HypothesisKind.CONTRADICTION,
                categories=[QuestionCategory.RISK, QuestionCategory.LOGIC_FLAW],
                domains=[Domain.GAME_THEORY_BEHAVIOR, Domain.FLOWS_SENTIMENT_POSITIONING],
                statement=f"The position bets {bet} against the latest {signal.direction} signal "
                f"on {inst.symbol}.",
                finding=f"You {what} on {when}, a {bet} bet, {after} a {signal.direction} "
                f"signal on {inst.symbol} from {signal.source}.",
                question=f"You {what} on {when}, a {bet} bet, {after} a {signal.direction} "
                f"signal on {inst.symbol} from {signal.source}: what did you see that outweighed "
                "the signal?",
                why="Trading against your own signal means either the signal is wrong and should "
                "be fixed, or this position bets on something the signal says will not happen; "
                "either way money is at risk on one of them.",
                resolve="Say why you went against the signal; if the signal was wrong, note what "
                "it missed.",
                figures=signal_figures,
                **common,
            )
        )
    if note is None and plan is None and "journal" in bundle.provides and bundle.complete:
        issues.append(
            Issue(
                check="no_journal_note",
                severity=Severity.LOW,
                kind=HypothesisKind.BLIND_SPOT,
                categories=[QuestionCategory.PROCESS, QuestionCategory.MISSING_CONTEXT],
                domains=[Domain.GAME_THEORY_BEHAVIOR],
                statement=f"There is no journal note on {inst.symbol} around the entry.",
                finding=f"No journal note mentions {inst.symbol} near {when}, when you {what}.",
                question=f"No journal note mentions {inst.symbol} around {when}, when you {what}: "
                "what was the reasoning, so it can be checked against the result later?",
                why="Without a note written at the time, the reasoning behind this trade cannot "
                "be compared with its outcome later, which hides whether the edge is real.",
                resolve="Write a short note on why you took the trade and what would prove it "
                "wrong.",
                figures=[("Filled quantity", "fill_quantity")],
                **common,
            )
        )
    return issues


def exit_issues(
    position: Position, plan: Plan, out: dict[str, Any], *, now: datetime
) -> list[Issue]:
    issues: list[Issue] = []
    inst = position.instrument
    plan_from = f"the {plan.source} exit plan"
    deadline = plan.valid_until
    common = {"position": position, "plan": plan, "calc_key": "exit"}
    contract = _contract(inst) + (" with the plan's other legs" if len(plan.legs) > 1 else "")
    ended_by = position.closed_by if position.closed_at is not None else None
    by_event = ended_by not in (None, FillEvent.TRADE) and not any(
        f.event is FillEvent.TRADE for f in position.exits
    )
    if position.closed_at is None and deadline is not None and out["entered_late"]:
        issues.append(
            Issue(
                check="exit_not_done",
                severity=Severity.HIGH,
                kind=HypothesisKind.CONTRADICTION,
                categories=[QuestionCategory.TIMING, QuestionCategory.EXECUTION],
                domains=[Domain.PORTFOLIO_RISK],
                statement=f"{plan_from.capitalize()}'s deadline passed and the position is still "
                "open.",
                finding=f"{plan_from.capitalize()} said to close the {contract} by "
                f"{_when(deadline)}; {_still_open(out['fill_quantity'], inst)}, "
                f"{_after(out)} it.",
                question=f"{plan_from.capitalize()} said to close the {contract} by "
                f"{_when(deadline)}, and {_still_open(out['fill_quantity'], inst)} "
                f"{_after(out)} it: is holding it a decision, or was the exit missed?",
                why="An exit plan exists to cap a loss or take a gain at a set time, so holding "
                "past it leaves the position exposed to the moves the plan meant to step away "
                "from.",
                resolve="Close the position, or say why holding it is better than the plan's exit.",
                figures=[
                    ("Still open", "fill_quantity"),
                    ("Minutes past the deadline", "minutes_after_deadline"),
                ],
                **common,
            )
        )
    elif by_event and deadline is not None and out["entered_late"]:
        assert position.closed_at is not None
        how = (
            "reached its expiry"
            if position.expired_at is not None and position.open_quantity > 0
            else {
                FillEvent.EXPIRATION: "expired",
                FillEvent.ASSIGNMENT: "was assigned",
                FillEvent.EXERCISE: "was exercised",
            }.get(ended_by or FillEvent.EXPIRATION, "ended")
        )
        ended = _when(position.closed_at, time_known=False)
        issues.append(
            Issue(
                check="exit_not_done",
                severity=Severity.MEDIUM,
                kind=HypothesisKind.CONTRADICTION,
                categories=[QuestionCategory.TIMING, QuestionCategory.EXECUTION],
                domains=[Domain.PORTFOLIO_RISK, Domain.DERIVATIVES],
                statement=f"{plan_from.capitalize()}'s deadline passed and the position was held "
                f"until it {how}.",
                finding=f"{plan_from.capitalize()} said to close the {contract} by "
                f"{_when(deadline)}; it was held until it {how} on {ended}, {_after(out)} the "
                "deadline.",
                question=f"{plan_from.capitalize()} said to close the {contract} by "
                f"{_when(deadline)}, but it was held until it {how} on {ended}: was holding it "
                "a decision, or was the exit missed?",
                why="An exit plan that closes before expiry steps away from the last days, when "
                "an option's value can swing to nothing or into an assignment; holding through "
                "them took on the risk the plan meant to avoid.",
                resolve="Say whether holding to the end was a decision; if the exit was missed, "
                "note what would have caught it.",
                figures=[
                    ("Held at the end", "fill_quantity"),
                    ("Days past the deadline", "days_after_deadline"),
                ],
                **common,
            )
        )
    elif position.closed_at is not None and out["price_outside_range"]:
        buy = position.side is Side.SELL  # closing a short buys
        edge = "plan_price_high" if buy else "plan_price_low"
        issues.append(
            Issue(
                check="exit_price_off",
                severity=Severity.MEDIUM,
                kind=HypothesisKind.CONTRADICTION,
                categories=[QuestionCategory.EXECUTION],
                domains=[Domain.MICROSTRUCTURE_EXECUTION],
                statement=f"The exit price is outside {plan_from}'s range by more than the "
                "tolerance.",
                finding=f"The {_contract(inst)} was closed at {_usd(out['average_price'])}, "
                f"{_num(out['price_beyond_range_pct'])}% {'above' if buy else 'below'} "
                f"{plan_from}'s {_usd(out[edge])}.",
                question=f"You closed the {_contract(inst)} at {_usd(out['average_price'])}, "
                f"{_num(out['price_beyond_range_pct'])}% {'above' if buy else 'below'} "
                f"{plan_from}'s {_usd(out[edge])}: what made that exit price acceptable?",
                why=f"Exiting outside the planned range gave up {_usd(out['extra_cost'])} against "
                "the plan, and repeated exits like this make the plan's record look better than "
                "real trading.",
                resolve="Say why the exit price was accepted, and whether the exit rule needs "
                "changing.",
                figures=[
                    ("Exit price", "average_price"),
                    ("Given up against the plan", "extra_cost"),
                ],
                present=True,
                **common,
            )
        )
    return issues


def exit_inputs(
    position: Position, plan: Plan, checks: CheckSettings, now: datetime
) -> dict[str, Any]:
    closing = Side.SELL if position.side is Side.BUY else Side.BUY
    trades = [f for f in position.exits if f.event is FillEvent.TRADE]
    closed = position.closed_at is not None
    quantity = sum((f.quantity for f in trades), Decimal(0)) if closed else position.open_quantity
    when = (trades[0].executed_at if trades else position.closed_at) if closed else now
    time_known = all(f.time_known for f in trades) if closed and trades else True
    if closed and not trades:
        # Ended by an expiration (at the expiry day's close) or by an assignment or
        # exercise, whose time exports rarely give: then only its day is known.
        gone = expiry_close(position.instrument)
        if position.closed_by is FillEvent.EXPIRATION and gone is not None:
            when, time_known = gone, True
        else:
            time_known = all(f.time_known for f in position.exits) and bool(position.exits)
        quantity = position.open_quantity or sum((f.quantity for f in position.exits), Decimal(0))
    single = plan.single is not None
    inputs: dict[str, Any] = {
        "filled": _terms(position.instrument, closing),
        "quantity": float(quantity) if quantity > 0 else float(position.quantity),
        "average_price": _f(position.average_exit) if closed and trades else None,
        "multiplier": float(position.instrument.multiplier),
        "executed_at": (when or now).isoformat(),
        "time_known": time_known,
        "planned": _terms(position.instrument, closing),
        "plan_price_low": _f(plan.price_low) if single else None,
        "plan_price_high": _f(plan.price_high) if single else None,
        "plan_valid_until": plan.valid_until.isoformat() if plan.valid_until else None,
        "price_tolerance_pct": float(checks.price_tolerance_pct),
        "late_grace_minutes": float(checks.late_grace_minutes),
    }
    return {k: v for k, v in inputs.items() if v is not None}


def match_exit_plan(position: Position, plans: Sequence[Plan]) -> Plan | None:
    closing = Side.SELL if position.side is Side.BUY else Side.BUY
    found = [
        p
        for p in plans
        if p.action == "close"
        and p.status == "active"
        and _leg_matches(p, position.instrument, closing)
        and (_plan_time(p) or p.valid_until or position.opened_at) >= position.opened_at
        and (
            position.closed_at is None
            or (_plan_time(p) or position.opened_at) <= position.closed_at
        )
    ]
    return (
        max(found, key=lambda p: _plan_time(p) or p.valid_until or position.opened_at)
        if found
        else None
    )


# --------------------------------------------------------------------------------------
# Running the check and recording it
# --------------------------------------------------------------------------------------


@dataclass
class CheckReport:
    positions: int = 0
    issues: list[Issue] = field(default_factory=list)
    asked: list[Question] = field(default_factory=list)
    already_asked: int = 0
    held: int = 0
    """Issues left for a later run by the per-run limit."""
    review_ids: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _calc(inputs: dict[str, Any]) -> Any:
    from questionme.calc import registry
    from questionme.sandbox import CalcRequest, InProcessRunner

    result = InProcessRunner(registry()).run(
        CalcRequest(function="trades.compare_to_plan", inputs=inputs)
    )
    if not result.ok or not result.outputs:
        raise RuntimeError(f"trades.compare_to_plan failed: {result.error}")
    return result


#: Checks about one leg's own contract or price; every other check is about the whole
#: multi-leg trade and is asked about one of its legs only.
PER_LEG = frozenset({"contract_differs", "price_outside", "exit_price_off"})


def find_issues(
    fills: Sequence[Fill],
    bundle: PlanBundle,
    checks: CheckSettings,
    *,
    now: datetime,
) -> tuple[list[Issue], dict[tuple[str, str], Any], int]:
    """Issues in the lookback window, the calc results behind them, and positions checked.

    A position's opening entry (its first day's fills, and the rest of the order that opened
    it) is checked against its plan; each later addition is checked on its own (its price,
    timing and what it brought the position's size to), so a scale-in is not read as one
    larger entry on the first day."""
    since = now - timedelta(days=checks.lookback_days)
    every = build_positions(fills, now=now)
    opening = {f.id for p in every for f in p.entries}
    positions = [
        p for p in every if p.opened_at >= since or p.closed_at is None or p.closed_at >= since
    ]
    # The fills of each order that opened something: the closing leg of a roll is not part
    # of the bet the order makes.
    orders: dict[tuple[str, str | None, str], list[Fill]] = {}
    for f in fills:
        if f.order_id and f.event is FillEvent.TRADE and f.id in opening:
            orders.setdefault((f.broker, f.account, f.order_id), []).append(f)
    issues: list[Issue] = []
    calcs: dict[tuple[str, str], Any] = {}
    checked = 0
    for pos in positions:
        try:
            found: list[Issue] = []
            if (
                not pos.opened_before_data
                and pos.entries
                and pos.entries[0].event is FillEvent.TRADE  # not shares from an assignment
            ):
                groups = _entry_groups(pos)
                first = replace(pos, entries=groups[0])
                plan = match_plan(first, bundle.plans, checks)
                signal = latest_signal(first, bundle.signals, checks)
                if first.opened_at >= since:
                    checked += 1
                    note = nearest_note(first, bundle.notes, checks)
                    together = _order_legs(first, orders)
                    result = _calc(entry_inputs(first, plan, signal, note, checks))
                    calcs[(pos.id, "entry")] = result
                    trade = _trade_key(first, together, plan)
                    for issue in entry_issues(
                        first,
                        result.outputs,
                        plan=plan,
                        signal=signal,
                        note=note,
                        bundle=bundle,
                        together=together,
                        covered=_covered_call(first, fills),
                    ):
                        issue.trade = trade
                        found.append(issue)
                for group in groups[1:]:
                    found += _addition_issues(
                        pos, group, plan, signal, bundle, checks, since=since, calcs=calcs
                    )
            exit_plan = match_exit_plan(pos, bundle.plans)
            if exit_plan is not None and not (
                pos.closed_at is None and exit_plan.valid_until is None
            ):
                result = _calc(exit_inputs(pos, exit_plan, checks, now))
                calcs[(pos.id, "exit")] = result
                for issue in exit_issues(pos, exit_plan, result.outputs, now=now):
                    if len(exit_plan.legs) > 1:
                        issue.trade = ("exit", exit_plan.source, exit_plan.id)
                    found.append(issue)
            for issue in found:
                issue.position = pos  # the whole position is the question's target
            issues += found
        except Exception:
            log.exception("trade check skipped the %s", pos.describe())
    return _one_per_trade(issues), calcs, checked


def _entry_groups(position: Position) -> list[list[Fill]]:
    """A position's entries by when they were made: the fills of one trading day (or of one
    order) together, in time order. The first group is the opening entry."""
    groups: list[list[Fill]] = []
    by_day: dict[Any, int] = {}
    by_order: dict[str, int] = {}
    for f in position.entries:
        day = f.executed_at.astimezone(MARKET_TZ).date()
        if f.order_id and f.order_id in by_order:
            i = by_order[f.order_id]
        elif day in by_day:
            i = by_day[day]
        else:
            groups.append([])
            i = by_day[day] = len(groups) - 1
        groups[i].append(f)
        if f.order_id:
            by_order.setdefault(f.order_id, i)
    return groups


def _held_after(position: Position, group: Sequence[Fill]) -> Decimal:
    """How much the position held once ``group`` (an addition) was filled."""
    end = group[-1].executed_at
    bought = sum((f.quantity for f in position.entries if f.executed_at <= end), Decimal(0))
    sold = sum((f.quantity for f in position.exits if f.executed_at <= end), Decimal(0))
    return bought - sold


def _addition_issues(
    position: Position,
    group: list[Fill],
    opening_plan: Plan | None,
    opening_signal: Signal | None,
    bundle: PlanBundle,
    checks: CheckSettings,
    *,
    since: datetime,
    calcs: dict[tuple[str, str], Any],
) -> list[Issue]:
    """An addition to a position against the plan it followed: its own price and timing, a
    signal that came after the opening, and the size it brought the position to. An
    addition that follows no plan is left alone (the opening already asked about that)."""
    add = replace(position, entries=group)
    if add.opened_at < since:
        return []
    plan = match_plan(add, bundle.plans, checks)
    if plan is None:
        return []
    same = opening_plan is not None and (plan.source, plan.id) == (
        opening_plan.source,
        opening_plan.id,
    )
    signal = latest_signal(add, bundle.signals, checks)
    if signal == opening_signal:
        signal = None  # asked about with the opening entry
    part = f"add:{group[0].id}"
    keep = {"price_outside", "entered_late", "against_signal"}
    if not same:  # an entry on a new plan: its contract, size and status too
        keep |= {"contract_differs", "plan_blocked", "off_size", "over_budget"}
    priced = _calc(entry_inputs(add, plan, signal, None, checks, sized=not same))
    calcs[(position.id, part)] = priced
    found = [
        i
        for i in entry_issues(
            add, priced.outputs, plan=plan, signal=signal, note=None, bundle=bundle, added="add"
        )
        if i.check in keep
    ]
    for issue in found:
        issue.part = issue.calc_key = part
    if same:
        key = f"{part}:held"
        held = _calc(
            entry_inputs(add, plan, None, None, checks, quantity=_held_after(position, group))
        )
        calcs[(position.id, key)] = held
        for issue in entry_issues(
            add, held.outputs, plan=plan, signal=None, note=None, bundle=bundle, added="held"
        ):
            if issue.check == "off_size":
                issue.part, issue.calc_key = part, key
                found.append(issue)
    return found


def _trade_key(
    position: Position, together: Sequence[Fill], plan: Plan | None
) -> tuple[str, ...] | None:
    """The multi-leg trade a position is one leg of: its order, or its multi-leg plan."""
    if together:
        first = position.entries[0]
        return ("order", first.broker, first.account or "", first.order_id or "")
    if plan is not None and plan.single is None and _leg_matches(plan, position.instrument):
        return ("plan", plan.source, plan.id)
    return None


def _one_per_trade(issues: Sequence[Issue]) -> list[Issue]:
    """One question per multi-leg trade for checks about the whole trade (the first leg's)."""
    seen: set[tuple[Any, ...]] = set()
    out: list[Issue] = []
    for issue in issues:
        if issue.trade is not None and issue.check not in PER_LEG:
            key = (issue.trade, issue.check, issue.part)
            if key in seen:
                continue
            seen.add(key)
        out.append(issue)
    return out


def _order_legs(
    position: Position, orders: dict[tuple[str, str | None, str], list[Fill]]
) -> list[Fill]:
    """The opening fills of the multi-leg order that opened this position (empty for one
    leg)."""
    first = position.entries[0]
    if not first.order_id:
        return []
    legs = orders.get((first.broker, first.account, first.order_id), [])
    return legs if len({f.instrument.key for f in legs}) > 1 else []


def _covered_call(position: Position, fills: Sequence[Fill]) -> bool:
    """A call sold while the account held at least the shares it could deliver."""
    inst = position.instrument
    if not (inst.is_option and inst.right is OptionRight.CALL and position.side is Side.SELL):
        return False
    first = position.entries[0]
    held = Decimal(0)
    for f in fills:
        if (
            f.broker == first.broker
            and f.account == first.account
            and f.instrument.asset_class is AssetClass.STOCK
            and f.instrument.symbol == inst.symbol
            and f.executed_at <= first.executed_at
        ):
            held += f.quantity if f.side is Side.BUY else -f.quantity
    return held >= position.quantity * inst.multiplier


def _calc_label(issue: Issue) -> str:
    if issue.calc_key in ("entry", "exit"):
        return issue.calc_key
    return "size after an addition" if issue.calc_key.endswith(":held") else "addition"


def _source_label(position: Position) -> str:
    names = sorted(
        {f.source.file_name or f.source.name for f in [*position.entries, *position.exits]}
    )
    return ", ".join(names)[:200]


def _fills_summary(position: Position) -> str:
    lines = []
    for f in [*position.entries, *position.exits][:12]:
        where = f.source.file_name or f.source.name
        row = f" row {f.source.row}" if f.source.row else ""
        lines.append(
            f"{_when(f.executed_at, f.time_known)}: {f.describe()} ({f.broker} {f.account or ''}, "
            f"{where}{row})"
        )
    more = len(position.entries) + len(position.exits) - 12
    if more > 0:
        lines.append(f"and {more} more")
    return "Imported fills for this position: " + "; ".join(lines)


def _plan_summary(plan: Plan) -> str:
    legs = ", ".join(f"{_verb(leg.side)} {_contract(leg.instrument)}" for leg in plan.legs)
    parts = [f"{plan.action} plan from {plan.source}: {legs}"]
    if plan.quantity is not None:
        parts.append(f"quantity {plain(plan.quantity)}")
    if plan.price_low is not None or plan.price_high is not None:
        parts.append(f"price {money(plan.price_low)} to {money(plan.price_high)}")
    if plan.max_cost is not None:
        parts.append(f"maximum cost {money(plan.max_cost)}")
    if plan.created_at:
        parts.append(f"made {_when(plan.created_at)}")
    if plan.valid_until:
        parts.append(f"valid until {_when(plan.valid_until)}")
    if plan.status != "active":
        parts.append(f"status {plan.status}")
    return "; ".join(parts)


def stray_numbers(question: Question, calc_outputs: dict[str, Any], target_name: str) -> list[str]:
    """Numbers in the question's text that neither its calculation, its figures nor its
    target name produced (should be empty; checked in tests)."""
    from questionme.review.quality import _allowed_numbers

    allowed = output_numbers(calc_outputs) | _allowed_numbers([target_name])
    allowed |= _allowed_numbers(f.value for f in question.figures)
    for value in calc_outputs.values():
        if isinstance(value, dict):
            allowed |= output_numbers(value)
    shown = [
        n
        for t in (question.text, question.why_it_matters, question.what_would_resolve)
        for n in numbers_in(t)
    ]
    return [n for n in shown if n not in allowed and n.lstrip("-") not in allowed]


def _figure_value(key: str, value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if key in (
        "average_price",
        "price_beyond_range",
        "position_cost",
        "plan_max_cost",
        "max_cost_excess",
        "extra_cost",
        "fill_strike",
        "plan_strike",
    ):
        return _usd(value)
    if key.endswith("_pct"):
        return f"{_num(value)}%"
    return _num(value)


def record(
    store: Store,
    issues: Sequence[Issue],
    calcs: dict[tuple[str, str], Any],
    *,
    requested_by: Actor,
    priorities: Sequence[Priority] = (),
    max_questions: int = 5,
    now: datetime | None = None,
) -> CheckReport:
    """Store a review, evidence, finding and question for each new issue (most severe first)."""
    now = now or utcnow()
    report = CheckReport(issues=list(issues))

    def shown(issue: Issue) -> Severity:
        hits = touched(
            priorities,
            domains=issue.domains,
            categories=issue.categories,
            texts=[issue.question, issue.why],
        )
        return floor(issue.severity, hits)

    # Most severe first as the user will see it (after their priorities raise it).
    ordered = sorted(issues, key=lambda i: (SEVERITY_RANK[shown(i)], i.position.opened_at))
    by_position: dict[str, list[Issue]] = {}
    for issue in ordered:
        target = _target(store, issue.position)
        if store.questions.find(target_id=target.id, fingerprint=issue.fingerprint, limit=1):
            report.already_asked += 1
            continue
        if sum(len(v) for v in by_position.values()) >= max_questions:
            report.held += 1
            continue
        by_position.setdefault(issue.position.id, []).append(issue)
    for issues_here in by_position.values():
        position = issues_here[0].position
        target = _target(store, position)
        review = Review(
            id=Review.make_id(),
            target_id=target.id,
            requested_by=requested_by,
            status=ReviewStatus.RUNNING,
            depth=ReviewDepth.QUICK,
            angle=f"Trade check: the {position.describe()} opened "
            f"{_when(position.opened_at, position.time_known)} against its plan, signals and "
            "journal (no model).",
            started_at=now,
        )
        with store.transaction():
            store.reviews.add(review)
            questions: list[Question] = []
            findings: list[Finding] = []
            fills_ev = Evidence(
                id=Evidence.make_id(),
                target_id=target.id,
                summary=_fills_summary(position)[:4000],
                status=EvidenceStatus.SUPPORTED,
                sources=[
                    SourceRef(
                        kind=SourceKind.FILE,
                        locator=f"{LOCATOR_SCHEME}{position.id}",
                        title=_source_label(position) or "imported fills",
                    )
                ],
                verification=Verification(
                    method=VerificationMethod.TOOL,
                    check_ref=f"{LOCATOR_SCHEME}{position.id}",
                    scope="the fills imported for this contract and account",
                ),
            )
            store.evidence.add(fills_ev)
            calc_evidence: dict[str, Evidence] = {}
            for issue in issues_here:
                calc = calcs[(position.id, issue.calc_key)]
                out = calc.outputs
                if calc.ref not in calc_evidence:
                    ev = Evidence(
                        id=Evidence.make_id(),
                        target_id=target.id,
                        summary=(
                            "Calculation trades.compare_to_plan (in-process tested function) for "
                            f"the {_calc_label(issue)} of this position. Inputs "
                            f"{_compact(calc.inputs)}; outputs {_compact(out)}."
                        )[:4000],
                        status=EvidenceStatus.SUPPORTED,
                        sources=[
                            SourceRef(
                                kind=SourceKind.SANDBOX,
                                locator=calc.ref,
                                title="trades.compare_to_plan",
                                untrusted=False,
                            )
                        ],
                        verification=Verification(
                            method=VerificationMethod.SANDBOX,
                            check_ref=calc.ref,
                            scope="trades.compare_to_plan on the inputs listed in this evidence",
                        ),
                    )
                    store.evidence.add(ev)
                    calc_evidence[calc.ref] = ev
                evidence = [fills_ev, calc_evidence[calc.ref]]
                if issue.plan is not None:
                    evidence.append(
                        _cited(
                            store,
                            target.id,
                            issue.plan.locator or f"plan:{issue.plan.source}",
                            issue.plan.title,
                            _plan_summary(issue.plan),
                        )
                    )
                if issue.signal is not None and issue.check == "against_signal":
                    s = issue.signal
                    evidence.append(
                        _cited(
                            store,
                            target.id,
                            s.locator or f"signal:{s.source}",
                            s.title or f"{s.direction} signal",
                            f"{s.direction} signal on {s.symbol} from {s.source} at {_when(s.at)}: "
                            f"{s.title}",
                        )
                    )
                figures = [
                    Figure(label=label, value=v, calc_ref=calc.ref)
                    for label, key in issue.figures
                    if (v := _figure_value(key, out.get(key))) is not None
                ]
                hyp = Hypothesis(
                    id=Hypothesis.make_id(),
                    target_id=target.id,
                    review_id=review.id,
                    kind=issue.kind,
                    statement=issue.statement[:2000],
                    stake=issue.why[:2000],
                    stake_severity=issue.severity,
                    domains=issue.domains,
                    status=HypothesisStatus.SUPPORTED,
                    evidence_ids=[e.id for e in evidence],
                    provenance=QuestionProvenance(
                        provider=PROVIDER, model=MODEL, check_id=issue.check_id
                    ),
                    facts={
                        k: v
                        for k, v in out.items()
                        if isinstance(v, int | float | str | bool) or v is None
                    },
                )
                store.hypotheses.add(hyp)
                finding = Finding(
                    id=Finding.make_id(),
                    target_id=target.id,
                    review_id=review.id,
                    hypothesis_id=hyp.id,
                    outcome=HypothesisStatus.SUPPORTED,
                    summary=issue.finding[:2000],
                    severity=issue.severity,
                    domains=issue.domains,
                    evidence_ids=[e.id for e in evidence],
                    figures=figures,
                )
                store.findings.add(finding)
                findings.append(finding)
                texts = [issue.question, issue.why]
                hits = touched(
                    priorities, domains=issue.domains, categories=issue.categories, texts=texts
                )
                severity = floor(issue.severity, hits)
                presentation = None
                if issue.present and out.get("planned"):
                    try:
                        presentation = build_presentation(
                            PresentationOut(
                                format="comparison",
                                title="Plan and fill side by side",
                                request={
                                    "left": {
                                        "label": "Planned",
                                        "ref": calc.ref,
                                        "path": "outputs.planned",
                                    },
                                    "right": {
                                        "label": "Filled",
                                        "ref": calc.ref,
                                        "path": "outputs.filled",
                                    },
                                },
                            ),
                            DataSources(calcs={calc.ref: calc}, evidence=evidence),
                        )
                    except PresentationError as exc:
                        log.info("comparison for %s dropped: %s", issue.check_id, exc)
                question = Question(
                    id=Question.make_id(),
                    target_id=target.id,
                    review_id=review.id,
                    hypothesis_id=hyp.id,
                    kind=QuestionKind.SUBSTANTIVE,
                    text=issue.question[:1000],
                    why_it_matters=issue.why[:2000],
                    what_would_resolve=issue.resolve[:2000],
                    categories=issue.categories,
                    domains=issue.domains,
                    severity=severity,
                    priorities=[p.name for p in hits],
                    evidence_ids=[e.id for e in evidence],
                    figures=figures,
                    checked=_checked(issue, calc.ref, evidence),
                    why_tools_cannot_answer=WHY_TOOLS_CANNOT,
                    provenance=QuestionProvenance(
                        provider=PROVIDER, model=MODEL, check_id=issue.check_id
                    ),
                    fingerprint=issue.fingerprint,
                    presentation=presentation,
                )
                problems = specificity_problems(question)
                stray = stray_numbers(question, out, target.name or "")
                if problems or stray:
                    log.warning("trade question %s: %s %s", issue.check_id, problems, stray)
                store.questions.add(question)
                questions.append(question)
            # Validated (not model_copy): a finished review must say why it stopped. The
            # check is one deterministic pass, so there is nothing more to iterate on.
            store.reviews.update(
                Review.model_validate(
                    review.model_dump()
                    | {
                        "status": ReviewStatus.DONE,
                        "finished_at": utcnow(),
                        "iterations": 1,
                        "stop_reason": StopReason.NO_MATERIAL_CHANGE,
                        "question_ids": [q.id for q in questions],
                        "finding_ids": [f.id for f in findings],
                    }
                )
            )
        report.asked += questions
        report.review_ids.append(review.id)
    return report


def _cited(store: Store, target_id: str, locator: str, title: str, summary: str) -> Evidence:
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=target_id,
        summary=clean(summary, 4000),
        status=EvidenceStatus.UNCHECKED,
        sources=[
            SourceRef(
                kind=SourceKind.FILE
                if locator.startswith("file:")
                else SourceKind.MCP_TOOL
                if locator.startswith("mcp:")
                else SourceKind.USER,
                locator=locator[:2000],
                title=clean(title, 500),
                excerpt=clean(summary, 4000),
                untrusted=True,
            )
        ],
    )
    store.evidence.add(ev)
    return ev


def _checked(issue: Issue, calc_ref: str, evidence: Sequence[Evidence]) -> list[CheckedItem]:
    items = [
        CheckedItem(
            what=f"Read the imported fills for this position ({_source_label(issue.position)})",
            ref=f"{LOCATOR_SCHEME}{issue.position.id}",
        ),
        CheckedItem(
            what="Compared the position with its plan using the tested calculation "
            "trades.compare_to_plan",
            ref=calc_ref,
        ),
    ]
    if issue.plan is not None:
        items.append(
            CheckedItem(
                what=f"Matched it to the {issue.plan.source} plan made around the trade",
                ref=issue.plan.locator,
            )
        )
    elif issue.check == "no_plan":
        items.append(
            CheckedItem(
                what=f"Looked for a plan for {issue.position.instrument.symbol} in every plan "
                "source"
            )
        )
    if issue.check == "against_signal" and issue.signal is not None:
        items.append(
            CheckedItem(
                what=f"Read the latest signal on {issue.signal.symbol} before the trade",
                ref=issue.signal.locator,
            )
        )
    if issue.check == "no_journal_note":
        items.append(
            CheckedItem(
                what=f"Looked for a journal note on {issue.position.instrument.symbol} around the "
                "entry"
            )
        )
    return items


def _compact(value: Any, limit: int = 1500) -> str:
    import json

    text = json.dumps(value, default=str, separators=(",", ":"))
    return text if len(text) <= limit else text[: limit - 1] + "…"


def target_name(position: Position) -> str:
    account = f" {position.account}" if position.account else ""
    return (
        f"{position.describe()} opened {_when(position.opened_at, position.time_known)} "
        f"({position.broker}{account})"
    )


def _target(store: Store, position: Position) -> Any:
    return resolve_target(
        store,
        f"{LOCATOR_SCHEME}{position.id}",
        kind=TargetKind.POSITION,
        name=target_name(position),
        attributes={
            "schedule_group": "trade",
            "symbol": position.instrument.symbol,
            "broker": position.broker,
            "trades_position": position.id,
            "trade_sources": sorted({f.source.name for f in [*position.entries, *position.exits]}),
        },
    )


SCRUBBED_FILLS = (
    "The imported fills behind this question were deleted with `questionme trades forget`."
)
SCRUBBED_CALC = (
    "Calculation trades.compare_to_plan for this position; its inputs and outputs were deleted "
    "with `questionme trades forget`."
)


def scrub_trades(store: Store, sources: Collection[str] | None = None) -> int:
    """Delete the trade details the check kept for its questions: the fill lists, the
    calculations' inputs and outputs and the facts drawn from them, for positions read from
    ``sources`` (every position when ``None``). The questions stay, with the figures they
    quote. Returns how many records were cleared."""
    cleared = 0
    for target in store.targets.find(kind=TargetKind.POSITION):
        if not target.locator.startswith(LOCATOR_SCHEME):
            continue
        read_from = target.attributes.get("trade_sources")
        if (
            sources is not None
            and isinstance(read_from, list)
            and not {str(s) for s in read_from} & set(sources)
        ):
            continue
        for ev in store.evidence.find(target_id=target.id):
            fills = any(r.locator.startswith(LOCATOR_SCHEME) for r in ev.sources)
            calc = any(
                r.kind is SourceKind.SANDBOX and r.title == "trades.compare_to_plan"
                for r in ev.sources
            )
            summary = SCRUBBED_FILLS if fills else SCRUBBED_CALC if calc else None
            if summary is None or ev.summary == summary:
                continue
            refs = [
                r.model_copy(update={"title": "imported fills (deleted)"})
                if r.locator.startswith(LOCATOR_SCHEME)
                else r
                for r in ev.sources
            ]
            store.evidence.update(ev.model_copy(update={"summary": summary, "sources": refs}))
            cleared += 1
        for hyp in store.hypotheses.find(target_id=target.id):
            check = hyp.provenance.check_id if hyp.provenance else None
            if hyp.facts and check and check.startswith(CHECK_PREFIX):
                store.hypotheses.update(hyp.model_copy(update={"facts": {}}))
                cleared += 1
    return cleared
