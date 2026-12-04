"""Tested calculation functions (workstream W5).

Code computes every number; the model only chooses calculations and reads results. Each
function is registered by name (``area.function``) with typed inputs and outputs::

    from questionme.calc import registry
    reg = registry()
    out = reg.get("stats.wilson_interval")({"successes": 7, "trials": 12})

Run them through :class:`questionme.sandbox.SubprocessSandbox` to get a ``CalcResult``
whose ``ref`` a question can cite. Packs name *capabilities*; see
:mod:`questionme.calc.capabilities`.
"""

from __future__ import annotations

from importlib.metadata import entry_points
from typing import Any

from questionme.calc import (  # noqa: F401 - importing registers the functions
    backtest,
    data_quality,
    equities,  # wave 3: fundamentals, valuation, flows, sectors, currency (W13)
    execution,
    fixed_income,
    linalg,
    macro,
    markets,  # wave 2: markets and decisions (W12)
    montecarlo,
    numerics,
    operations,  # wave 3: broker and tax, other markets, operations, UI (W13)
    optimize,
    option_numerics,
    options,
    policy,
    probability,
    rates,
    regimes,
    regression,
    risk,
    stats,
    timeseries,
    trades,  # real trades against their plans (brokers.check)
)
from questionme.calc._framework import CalcError, CalcInput, CalcOutput, TestedCalc, all_calcs
from questionme.calc.capabilities import CAPABILITIES, functions_for
from questionme.sandbox.base import CalcRegistry

#: Entry-point group through which installed packages (such as a private companion repo)
#: add their own tested calculations. Each entry point names a module; importing it
#: registers its ``@calc`` functions.
PLUGIN_GROUP = "questionme.calc"

__all__ = [
    "CAPABILITIES",
    "PLUGIN_GROUP",
    "CalcError",
    "CalcInput",
    "CalcOutput",
    "TestedCalc",
    "describe",
    "functions_for",
    "load_plugins",
    "registry",
]

_plugins_loaded = False


def load_plugins() -> list[str]:
    """Import calculation plugins from installed packages. Returns the modules loaded."""
    global _plugins_loaded
    names: list[str] = []
    if _plugins_loaded:
        return names
    for ep in entry_points(group=PLUGIN_GROUP):
        ep.load()
        names.append(ep.value)
    _plugins_loaded = True
    return names


def registry(*, plugins: bool = True) -> CalcRegistry:
    """A registry of every tested calculation (and installed plugins, unless disabled)."""
    if plugins:
        load_plugins()
    return CalcRegistry(all_calcs())


def describe() -> list[dict[str, Any]]:
    """Name, version, summary and schemas of every calculation, for tool listings."""
    return [c.describe() for c in sorted(all_calcs(), key=lambda c: c.name)]
