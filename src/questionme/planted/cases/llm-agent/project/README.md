# News trading agent

Every 5 minutes during market hours the agent reads new articles about the
stocks on my watchlist, asks a language model what to do, and places small
trades through my broker's API (normally 10-50 shares).

Data as of 2026-11-21. Watchlist: 25 large caps. Model: a hosted LLM, billed
per token.
