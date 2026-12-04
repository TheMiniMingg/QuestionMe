"""Reading the user's own trades, read-only and only when the user turns it on.

* :mod:`~questionme.brokers.schema`: fills and instruments, the same for every broker.
* :mod:`~questionme.brokers.importers`: exports from Webull, Interactive Brokers, Schwab,
  Fidelity, Robinhood, E*TRADE, tastytrade, Alpaca, OFX/QFX statements, and any CSV with a
  mapping file.
* :mod:`~questionme.brokers.adapters`: read-only pulls from Webull's MCP server, Alpaca's API
  and IBKR's Flex Web Service.
* :mod:`~questionme.brokers.plans`: the plans, signals and journal notes trades are compared
  with (a plans file, or a plugin such as the private Mingstreet one).
* :mod:`~questionme.brokers.check`: the comparison, recorded as findings and questions.
* :mod:`~questionme.brokers.service`: on, off, import, sync, check and forget.

Nothing here reads anything until :class:`~questionme.brokers.settings.TradeSettings` says
the user turned it on (see ``docs/brokers.md``).
"""
