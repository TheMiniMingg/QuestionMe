# pyright: reportArgumentType=false
"""Data integrity checks: duplicates, gaps, stale values, bad ticks, units, calendars, revisions.

Every check takes plain rows or series so it works on any source (a feed, a table, a
dataset from an MCP tool). Registered under the ``data.`` area.
"""

from __future__ import annotations

import itertools
import math
from collections import Counter, defaultdict
from datetime import date, datetime, time
from typing import Any, Literal
from zoneinfo import ZoneInfo

import numpy as np
from pydantic import AwareDatetime, Field, computed_field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc
from questionme.calc._util import arr

Row = dict[str, Any]
_NY = ZoneInfo("America/New_York")


def _is_missing(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, str) and v.strip() in ("", ".", "NA", "N/A", "null", "None", "nan", "NaN"):
        return True
    return isinstance(v, float) and math.isnan(v)


def _num(v: Any) -> float | None:
    if _is_missing(v) or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _key(row: Row, fields: list[str]) -> tuple:
    return tuple(repr(row.get(f)) for f in fields)


# --------------------------------------------------------------------------------------
# Duplicates and reruns
# --------------------------------------------------------------------------------------


class DuplicateInput(CalcInput):
    rows: list[Row] = Field(min_length=1, max_length=2_000_000)
    key_fields: list[str] = Field(min_length=1, max_length=20)
    value_field: str | None = None


class DuplicateGroup(CalcRecord):
    key: list[str]
    count: int
    identical: bool
    """True when every copy is the same row (a double load), not a conflicting value."""


class DuplicateOutput(CalcOutput):
    rows: int
    unique_keys: int
    duplicate_keys: int
    extra_rows: int
    conflicting_keys: int
    """Keys whose copies disagree on some field."""
    total_all_rows: float | None
    total_first_per_key: float | None
    total_inflation: float | None
    """total_all_rows - total_first_per_key: what the duplicates add to the total."""
    examples: list[DuplicateGroup]

    @computed_field
    @property
    def duplicate_key_rate(self) -> float:
        """Share of rows whose key appears more than once."""
        return (self.extra_rows + self.duplicate_keys) / self.rows if self.rows else 0.0


@calc("data.duplicate_scan")
def duplicate_scan(inputs: DuplicateInput) -> DuplicateOutput:
    """Find rows that repeat a key, and how much the repeats change totals."""
    groups: dict[tuple, list[Row]] = defaultdict(list)
    for r in inputs.rows:
        groups[_key(r, inputs.key_fields)].append(r)
    dups = {k: v for k, v in groups.items() if len(v) > 1}
    conflicting = [k for k, v in dups.items() if any(x != v[0] for x in v[1:])]
    tot_all = tot_first = None
    if inputs.value_field:
        vals = [_num(r.get(inputs.value_field)) for r in inputs.rows]
        tot_all = float(sum(v for v in vals if v is not None))
        tot_first = float(
            sum(
                v
                for v in (_num(g[0].get(inputs.value_field)) for g in groups.values())
                if v is not None
            )
        )
    ex = [
        DuplicateGroup(key=list(k), count=len(v), identical=all(x == v[0] for x in v[1:]))
        for k, v in list(dups.items())[:20]
    ]
    extra = sum(len(v) - 1 for v in dups.values())
    warnings = []
    if extra:
        warnings.append(f"{extra} extra rows share a key with another row.")
    return DuplicateOutput(
        rows=len(inputs.rows),
        unique_keys=len(groups),
        duplicate_keys=len(dups),
        extra_rows=extra,
        conflicting_keys=len(conflicting),
        total_all_rows=tot_all,
        total_first_per_key=tot_first,
        total_inflation=None if tot_all is None or tot_first is None else tot_all - tot_first,
        examples=ex,
        warnings=warnings,
    )


class IdempotenceInput(CalcInput):
    first_run: list[Row] = Field(min_length=0, max_length=2_000_000)
    second_run: list[Row] = Field(min_length=0, max_length=2_000_000)
    """The same load run again on the same input."""
    key_fields: list[str] = Field(min_length=1, max_length=20)
    value_field: str | None = None


class IdempotenceOutput(CalcOutput):
    idempotent: bool
    rows_first: int
    rows_second: int
    keys_added: int
    keys_removed: int
    keys_changed: int
    total_first: float | None
    total_second: float | None

    @computed_field
    @property
    def ingest_idempotent(self) -> bool:
        return self.idempotent


@calc("data.idempotence_test")
def idempotence_test(inputs: IdempotenceInput) -> IdempotenceOutput:
    """Does running a load twice give the same result, or does it double-count?"""

    def index(rows: list[Row]) -> dict[tuple, list[Row]]:
        d: dict[tuple, list[Row]] = defaultdict(list)
        for r in rows:
            d[_key(r, inputs.key_fields)].append(r)
        return d

    a, b = index(inputs.first_run), index(inputs.second_run)
    added = set(b) - set(a)
    removed = set(a) - set(b)
    changed = [k for k in set(a) & set(b) if a[k] != b[k]]

    def total(rows: list[Row]) -> float | None:
        if not inputs.value_field:
            return None
        return float(
            sum(v for v in (_num(r.get(inputs.value_field)) for r in rows) if v is not None)
        )

    ok = (
        not added
        and not removed
        and not changed
        and len(inputs.first_run) == len(inputs.second_run)
    )
    warnings = [] if ok else ["The load is not idempotent: a retry or rerun changes the data."]
    return IdempotenceOutput(
        idempotent=ok,
        rows_first=len(inputs.first_run),
        rows_second=len(inputs.second_run),
        keys_added=len(added),
        keys_removed=len(removed),
        keys_changed=len(changed),
        total_first=total(inputs.first_run),
        total_second=total(inputs.second_run),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Missing values
# --------------------------------------------------------------------------------------


class MissingInput(CalcInput):
    rows: list[Row] = Field(min_length=1, max_length=2_000_000)
    fields: list[str] | None = Field(default=None, description="Default: every field seen")


class FieldMissing(CalcRecord):
    field: str
    missing: int
    absent: int
    """Rows without the field at all."""
    zeros: int
    """Exact zeros: in many feeds a zero is a missing value in disguise."""
    missing_rate: float
    longest_missing_run: int


class MissingOutput(CalcOutput):
    rows: int
    fields: list[FieldMissing]

    @computed_field
    @property
    def missing_rate(self) -> float:
        """Share of all field values missing, across the fields checked."""
        cells = self.rows * len(self.fields)
        return sum(f.missing for f in self.fields) / cells if cells else 0.0


@calc("data.missing_rate")
def missing_rate(inputs: MissingInput) -> MissingOutput:
    """Missing, absent and zero values per field, and the longest run of gaps."""
    fields = inputs.fields or sorted({k for r in inputs.rows for k in r})
    out = []
    for f in fields:
        miss = absent = zeros = run = longest = 0
        for r in inputs.rows:
            if f not in r:
                absent += 1
                run += 1
            elif _is_missing(r[f]):
                miss += 1
                run += 1
            else:
                if _num(r[f]) == 0:
                    zeros += 1
                run = 0
            longest = max(longest, run)
        n = len(inputs.rows)
        out.append(
            FieldMissing(
                field=f,
                missing=miss,
                absent=absent,
                zeros=zeros,
                missing_rate=(miss + absent) / n,
                longest_missing_run=longest,
            )
        )
    warnings = [
        f"{x.field}: {x.zeros} exact zeros; check they are real values."
        for x in out
        if x.zeros and x.zeros / len(inputs.rows) > 0.05
    ]
    return MissingOutput(rows=len(inputs.rows), fields=out, warnings=warnings)


class MissingRerunInput(CalcInput):
    values: list[float | None] = Field(min_length=1, max_length=2_000_000)
    zeros_are_missing: bool = False


class MissingRerunOutput(CalcOutput):
    n: int
    missing: int
    mean_missing_as_zero: float
    mean_missing_dropped: float | None
    sum_missing_as_zero: float
    sum_missing_dropped: float
    mean_shift: float | None
    """mean_missing_as_zero - mean_missing_dropped."""


@calc("data.rerun_with_missing_preserved")
def rerun_with_missing_preserved(inputs: MissingRerunInput) -> MissingRerunOutput:
    """Recompute an average treating gaps as missing instead of zero, and show the difference."""
    vals = [
        None if v is None or (inputs.zeros_are_missing and v == 0) else v for v in inputs.values
    ]
    present = np.array([v for v in vals if v is not None], dtype=float)
    as_zero = np.array([0.0 if v is None else v for v in vals])
    md = float(present.mean()) if present.size else None
    warnings = []
    miss = sum(v is None for v in vals)
    if md is not None and miss and abs(as_zero.mean() - md) > 0.05 * max(abs(md), 1e-12):
        warnings.append("Treating gaps as zero moves the average by more than 5%.")
    return MissingRerunOutput(
        n=len(vals),
        missing=miss,
        mean_missing_as_zero=float(as_zero.mean()),
        mean_missing_dropped=md,
        sum_missing_as_zero=float(as_zero.sum()),
        sum_missing_dropped=float(present.sum()),
        mean_shift=None if md is None else float(as_zero.mean()) - md,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Prices: corporate actions, bad ticks, stale values
# --------------------------------------------------------------------------------------

_SPLIT_RATIOS = [2, 3, 4, 5, 10, 1.5, 20, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 10, 1 / 20]


class JumpDetectionInput(CalcInput):
    prices: list[float] = Field(min_length=2, max_length=2_000_000)
    labels: list[str] | None = Field(default=None, description="Dates or ids, one per price")
    threshold: float = Field(default=0.25, gt=0, le=10, description="Absolute return to flag")
    ratio_tolerance: float = Field(default=0.03, gt=0, le=0.2)


class PriceJump(CalcRecord):
    index: int
    label: str | None
    ret: float
    matches_split_ratio: float | None
    """Split ratio (old shares per new share inverted) the move matches, e.g. 2.0 for 2-for-1."""


class JumpDetectionOutput(CalcOutput):
    jumps: list[PriceJump]
    likely_unadjusted_splits: int


@calc("data.jump_detection")
def jump_detection(inputs: JumpDetectionInput) -> JumpDetectionOutput:
    """Large one-period moves, and which look like an unapplied split or reverse split."""
    p = arr(inputs.prices)
    if np.any(p <= 0):
        raise CalcError("prices must be positive")
    r = p[1:] / p[:-1]
    out = []
    for k in np.nonzero(np.abs(r - 1) >= inputs.threshold)[0]:
        ratio = None
        for q in _SPLIT_RATIOS:
            if abs(r[k] * q - 1) <= inputs.ratio_tolerance:
                ratio = q
                break
        out.append(
            PriceJump(
                index=int(k + 1),
                label=inputs.labels[k + 1] if inputs.labels else None,
                ret=float(r[k] - 1),
                matches_split_ratio=ratio,
            )
        )
    n_split = sum(j.matches_split_ratio is not None for j in out)
    warnings = []
    if n_split:
        warnings.append(
            f"{n_split} move(s) match a split ratio: check whether the corporate "
            "action was applied."
        )
    return JumpDetectionOutput(jumps=out, likely_unadjusted_splits=n_split, warnings=warnings)


class BadTickInput(CalcInput):
    prices: list[float] = Field(min_length=5, max_length=2_000_000)
    z_threshold: float = Field(default=8.0, gt=2, le=100, description="Robust z of the spike")
    reversion_tolerance: float = Field(default=0.5, gt=0, le=1)


class BadTick(CalcRecord):
    index: int
    price: float
    robust_z: float
    reverted: bool


class BadTickOutput(CalcOutput):
    suspects: list[BadTick]
    non_positive: list[int]

    @computed_field
    @property
    def outliers_found(self) -> int:
        return len(self.suspects) + len(self.non_positive)


@calc("data.bad_tick_scan")
def bad_tick_scan(inputs: BadTickInput) -> BadTickOutput:
    """Spikes that jump far beyond normal moves and snap back: likely bad prints."""
    p = arr(inputs.prices)
    nonpos = [int(k) for k in np.nonzero(p <= 0)[0]]
    lp = np.log(np.where(p > 0, p, np.nan))
    r = np.diff(lp)
    good = r[np.isfinite(r)]
    if good.size < 3:
        raise CalcError("too few valid prices")
    med = float(np.median(good))
    mad = float(np.median(np.abs(good - med))) * 1.4826
    if mad == 0:
        mad = float(np.std(good)) or 1e-12
    out = []
    for k in range(r.size):
        if not np.isfinite(r[k]):
            continue
        z = (r[k] - med) / mad
        if abs(z) < inputs.z_threshold:
            continue
        rev = False
        if k + 1 < r.size and np.isfinite(r[k + 1]):
            rev = r[k + 1] * r[k] < 0 and abs(r[k + 1] + r[k]) <= inputs.reversion_tolerance * abs(
                r[k]
            )
        out.append(
            BadTick(index=k + 1, price=float(p[k + 1]), robust_z=float(z), reverted=bool(rev))
        )
    warnings = []
    if any(b.reverted for b in out):
        warnings.append("Spikes that revert at once are usually bad ticks, not real moves.")
    if nonpos:
        warnings.append(f"{len(nonpos)} non-positive prices.")
    return BadTickOutput(suspects=out, non_positive=nonpos, warnings=warnings)


class CarriedInput(CalcInput):
    values: list[float | None] = Field(min_length=2, max_length=2_000_000)
    min_run: int = Field(default=3, ge=2, le=10_000)


class CarriedRun(CalcRecord):
    start_index: int
    length: int
    value: float


class CarriedOutput(CalcOutput):
    runs: list[CarriedRun]
    longest_run: int
    share_in_runs: float

    @computed_field
    @property
    def carried_value_share(self) -> float:
        return self.share_in_runs


@calc("data.carried_value_scan")
def carried_value_scan(inputs: CarriedInput) -> CarriedOutput:
    """Runs of identical values: a feed carrying the last value forward instead of updating."""
    v = inputs.values
    runs = []
    start = 0
    for k in range(1, len(v) + 1):
        if k == len(v) or v[k] is None or v[k] != v[start]:
            length = k - start
            if v[start] is not None and length >= inputs.min_run:
                runs.append(CarriedRun(start_index=start, length=length, value=float(v[start])))  # type: ignore[arg-type]
            start = k
    covered = sum(r.length for r in runs)
    warnings = []
    if covered / len(v) > 0.05:
        warnings.append(
            f"{covered / len(v):.0%} of values sit in runs of {inputs.min_run}+ identical values."
        )
    return CarriedOutput(
        runs=runs[:1000],
        longest_run=max((r.length for r in runs), default=0),
        share_in_runs=covered / len(v),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Units, time zones, freshness, revisions, recomputation
# --------------------------------------------------------------------------------------


class UnitInput(CalcInput):
    fields: dict[str, list[float | None]] = Field(min_length=1, max_length=500)
    expected_ranges: dict[str, tuple[float, float]] = Field(default_factory=dict)
    factor_threshold: float = Field(default=30, gt=2)


class UnitField(CalcRecord):
    field: str
    count: int
    min: float | None
    median: float | None
    max: float | None
    out_of_expected_range: int
    scale_outliers: int
    """Values more than factor_threshold times larger or smaller than the median magnitude."""
    suspected_factor: float | None
    """Most common power of ten between outliers and the median (100: percent vs fraction)."""


class UnitOutput(CalcOutput):
    fields: list[UnitField]

    @computed_field
    @property
    def unit_mismatches_found(self) -> int:
        """Fields with values off by a power of ten or outside their expected range."""
        return sum(1 for f in self.fields if f.scale_outliers > 0 or f.out_of_expected_range > 0)


@calc("data.unit_range_scan")
def unit_range_scan(inputs: UnitInput) -> UnitOutput:
    """Values out of range or on another scale from the rest (percent vs fraction, cents)."""
    out = []
    warnings = []
    for name, raw in inputs.fields.items():
        x = np.array([v for v in raw if v is not None], dtype=float)
        if x.size == 0:
            out.append(
                UnitField(
                    field=name,
                    count=0,
                    min=None,
                    median=None,
                    max=None,
                    out_of_expected_range=0,
                    scale_outliers=0,
                    suspected_factor=None,
                )
            )
            continue
        oor = 0
        if name in inputs.expected_ranges:
            lo, hi = inputs.expected_ranges[name]
            oor = int(((x < lo) | (x > hi)).sum())
        mag = np.abs(x[x != 0])
        outliers = 0
        factor = None
        if mag.size:
            medm = float(np.median(mag))
            ratio = mag / medm
            mask = (ratio > inputs.factor_threshold) | (ratio < 1 / inputs.factor_threshold)
            outliers = int(mask.sum())
            if outliers:
                pw = np.round(np.log10(ratio[mask]))
                common = Counter(pw.tolist()).most_common(1)[0][0]
                factor = float(10**common)
        if oor or outliers:
            warnings.append(f"{name}: {oor} out of range, {outliers} on a different scale.")
        out.append(
            UnitField(
                field=name,
                count=int(x.size),
                min=float(x.min()),
                median=float(np.median(x)),
                max=float(x.max()),
                out_of_expected_range=oor,
                scale_outliers=outliers,
                suspected_factor=factor,
            )
        )
    return UnitOutput(fields=out, warnings=warnings)


class CalendarEvent(CalcInput):
    time: datetime
    """Aware timestamps are converted; naive ones are read in assume_timezone and flagged."""
    label: str = Field(default="", max_length=200)


class CalendarInput(CalcInput):
    events: list[CalendarEvent] = Field(min_length=1, max_length=2_000_000)
    expect: Literal["regular_session", "trading_day", "after_close"] = "regular_session"
    holidays: list[date] = Field(default_factory=list, max_length=5000)
    early_closes: dict[date, time] = Field(
        default_factory=dict, description="Date -> close time, New York"
    )
    assume_timezone: str = "UTC"


class CalendarIssue(CalcRecord):
    index: int
    label: str
    new_york_time: datetime
    issue: str


class CalendarOutput(CalcOutput):
    events: int
    naive_timestamps: int
    weekend: int
    holiday: int
    outside_session: int
    after_early_close: int
    utc_date_differs: int
    """Events whose UTC calendar date differs from the New York trading date."""
    issues: list[CalendarIssue]


@calc("data.calendar_replay")
def calendar_replay(inputs: CalendarInput) -> CalendarOutput:
    """Replay timestamps on the New York exchange calendar: weekends, holidays, early closes, DST.

    Holidays and early closes are inputs because exchange calendars change each year.
    """
    try:
        assume = ZoneInfo(inputs.assume_timezone)
    except Exception as exc:
        raise CalcError(f"unknown time zone {inputs.assume_timezone!r}") from exc
    hol = set(inputs.holidays)
    c = Counter()
    issues: list[CalendarIssue] = []

    def flag(k: int, e: CalendarEvent, loc: datetime, what: str) -> None:
        c[what] += 1
        if len(issues) < 500:
            issues.append(CalendarIssue(index=k, label=e.label, new_york_time=loc, issue=what))

    for k, e in enumerate(inputs.events):
        t = e.time
        if t.tzinfo is None:
            c["naive"] += 1
            t = t.replace(tzinfo=assume)
        loc = t.astimezone(_NY)
        d = loc.date()
        if t.astimezone(ZoneInfo("UTC")).date() != d:
            c["utc_date"] += 1
        if loc.weekday() >= 5:
            flag(k, e, loc, "weekend")
            continue
        if d in hol:
            flag(k, e, loc, "holiday")
            continue
        close = inputs.early_closes.get(d, time(16, 0))
        if inputs.expect == "regular_session":
            if loc.time() < time(9, 30) or loc.time() >= time(16, 0):
                flag(k, e, loc, "outside_session")
            elif loc.time() >= close:
                flag(k, e, loc, "after_early_close")
        elif inputs.expect == "after_close" and d in inputs.early_closes and loc.time() < close:
            flag(k, e, loc, "before_early_close")
    warnings = []
    if c["naive"]:
        warnings.append(
            f"{c['naive']} timestamps had no time zone and were read as {inputs.assume_timezone}."
        )
    if c["utc_date"]:
        warnings.append(
            f"{c['utc_date']} events fall on a different date in UTC than in New York: "
            "joins on UTC date shift them a day."
        )
    return CalendarOutput(
        events=len(inputs.events),
        naive_timestamps=c["naive"],
        weekend=c["weekend"],
        holiday=c["holiday"],
        outside_session=c["outside_session"],
        after_early_close=c["after_early_close"],
        utc_date_differs=c["utc_date"],
        issues=issues,
        warnings=warnings,
    )


class FreshnessInput(CalcInput):
    update_times: list[AwareDatetime] = Field(min_length=2, max_length=2_000_000)
    expected_interval_seconds: float = Field(gt=0)
    tolerance: float = Field(
        default=1.5, ge=1, description="A gap counts as missed above this multiple"
    )
    now: AwareDatetime | None = None


class Gap(CalcRecord):
    after: AwareDatetime
    seconds: float


class FreshnessOutput(CalcOutput):
    updates: int
    median_interval_seconds: float
    longest_gap_seconds: float
    gaps_over_tolerance: int
    estimated_missed_updates: int
    current_age_seconds: float | None
    stale_now: bool | None
    worst_gaps: list[Gap]

    @computed_field
    @property
    def data_age_minutes(self) -> float | None:
        return None if self.current_age_seconds is None else self.current_age_seconds / 60


@calc("data.freshness_history")
def freshness_history(inputs: FreshnessInput) -> FreshnessOutput:
    """Update history of a feed: gaps, missed updates and how stale it is now."""
    ts = sorted(inputs.update_times)
    gaps = np.array([(b - a).total_seconds() for a, b in itertools.pairwise(ts)])
    lim = inputs.expected_interval_seconds * inputs.tolerance
    over = gaps > lim
    missed = int(sum(max(0, round(g / inputs.expected_interval_seconds) - 1) for g in gaps[over]))
    order = np.argsort(-gaps)[:10]
    age = (inputs.now - ts[-1]).total_seconds() if inputs.now else None
    stale = None if age is None else age > lim
    warnings = []
    if stale:
        warnings.append("The feed is stale now.")
    if over.any():
        warnings.append(
            f"{int(over.sum())} gaps exceeded {inputs.tolerance:g}x the expected interval."
        )
    return FreshnessOutput(
        updates=len(ts),
        median_interval_seconds=float(np.median(gaps)),
        longest_gap_seconds=float(gaps.max()),
        gaps_over_tolerance=int(over.sum()),
        estimated_missed_updates=missed,
        current_age_seconds=age,
        stale_now=stale,
        worst_gaps=[Gap(after=ts[k], seconds=float(gaps[k])) for k in order if gaps[k] > lim],
        warnings=warnings,
    )


class VintageInput(CalcInput):
    periods: list[str] = Field(min_length=2, max_length=1_000_000)
    first_release: list[float | None]
    latest: list[float | None]

    @model_validator(mode="after")
    def _same(self) -> VintageInput:
        if not len(self.periods) == len(self.first_release) == len(self.latest):
            raise ValueError("periods, first_release and latest must be the same length")
        return self


class VintageOutput(CalcOutput):
    compared: int
    mean_revision: float
    mean_abs_revision: float
    max_abs_revision: float
    share_revised_up: float
    revision_t_stat: float | None
    """t-statistic of the mean revision; a large one means first releases are biased."""
    sign_changes: int
    """Periods where the first release and latest value have opposite signs."""
    sign_change_share: float
    """sign_changes / compared. Pass values minus a rule's threshold to get the share of
    periods where the rule's signal flips between vintages."""
    largest_revision_period: str

    @computed_field
    @property
    def series_revised(self) -> bool:
        return bool(self.max_abs_revision) and self.max_abs_revision > 0


@calc("data.vintage_comparison")
def vintage_comparison(inputs: VintageInput) -> VintageOutput:
    """First-release values against today's revised values (for example from ALFRED vintages)."""
    rows = [
        (p, a, b)
        for p, a, b in zip(inputs.periods, inputs.first_release, inputs.latest, strict=True)
        if a is not None and b is not None
    ]
    if len(rows) < 2:
        raise CalcError("need at least two periods with both values")
    rev = np.array([b - a for _, a, b in rows])
    t = None
    if rev.std(ddof=1) > 0:
        t = float(rev.mean() / (rev.std(ddof=1) / math.sqrt(rev.size)))
    k = int(np.argmax(np.abs(rev)))
    signs = sum(1 for _, a, b in rows if a * b < 0)
    warnings = []
    if t is not None and abs(t) > 2:
        warnings.append("Revisions lean one way: a backtest on revised data is not what was known.")
    if signs:
        warnings.append(f"{signs} periods changed sign after revision.")
    return VintageOutput(
        compared=len(rows),
        mean_revision=float(rev.mean()),
        mean_abs_revision=float(np.abs(rev).mean()),
        max_abs_revision=float(np.abs(rev).max()),
        share_revised_up=float((rev > 0).mean()),
        revision_t_stat=t,
        sign_changes=signs,
        sign_change_share=signs / len(rows),
        largest_revision_period=rows[k][0],
        warnings=warnings,
    )


class RecomputeInput(CalcInput):
    values: list[float | None] = Field(min_length=1, max_length=2_000_000)
    reported_total: float | None = None
    reported_mean: float | None = None
    reported_count: int | None = None
    reported_median: float | None = None
    tolerance: float = Field(default=1e-6, ge=0, description="Relative tolerance")


class RecomputeCheck(CalcRecord):
    statistic: str
    reported: float
    recomputed: float | None
    difference: float | None
    matches: bool


class RecomputeOutput(CalcOutput):
    checks: list[RecomputeCheck]
    all_match: bool
    missing_values: int


@calc("data.table_recompute")
def table_recompute(inputs: RecomputeInput) -> RecomputeOutput:
    """Recompute a table's total, mean, count or median from its rows and compare with the shown."""
    x = np.array([v for v in inputs.values if v is not None], dtype=float)
    rec = {
        "total": float(x.sum()) if x.size else 0.0,
        "mean": float(x.mean()) if x.size else None,
        "count": float(x.size),
        "median": float(np.median(x)) if x.size else None,
    }
    checks = []
    for name, rep in (
        ("total", inputs.reported_total),
        ("mean", inputs.reported_mean),
        ("count", inputs.reported_count),
        ("median", inputs.reported_median),
    ):
        if rep is None:
            continue
        r = rec[name]
        diff = None if r is None else float(rep) - r
        ok = r is not None and abs(float(rep) - r) <= inputs.tolerance * max(1.0, abs(r))
        checks.append(
            RecomputeCheck(
                statistic=name, reported=float(rep), recomputed=r, difference=diff, matches=ok
            )
        )
    if not checks:
        raise CalcError("give at least one reported statistic")
    miss = len(inputs.values) - int(x.size)
    warnings = []
    if not all(c.matches for c in checks):
        warnings.append("A shown figure does not match the rows it summarises.")
    return RecomputeOutput(
        checks=checks,
        all_match=all(c.matches for c in checks),
        missing_values=miss,
        warnings=warnings,
    )
