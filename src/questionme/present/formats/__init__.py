"""Built-in question formats. Importing this package registers them."""

from questionme.present.formats import (  # noqa: F401  (registration side effects)
    chart,
    code,
    comparison,
    diagram,
    table,
    timeline,
    worked,
)
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    get_handler,
    handlers,
    register,
    unregister,
)

__all__ = [
    "FormatHandler",
    "RequestModel",
    "Resolved",
    "SpecModel",
    "get_handler",
    "handlers",
    "register",
    "unregister",
]
