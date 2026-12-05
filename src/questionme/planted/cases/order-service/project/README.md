# Order gateway

Turns the strategy's target positions into broker orders, keeps a cash and
position ledger, and checks the ledger against the broker every minute.

Data as of 2026-11-19. About 300 fills a day. The broker's REST API sometimes
takes more than 5 seconds to answer during the open.
