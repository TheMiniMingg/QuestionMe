# Desk dashboard

The screen our two-person desk keeps open all day: one of us trades from New
York, the other from Shanghai. It shows our watchlist, our positions and a
small rates panel.

- `poller.py` runs every minute from cron and writes the latest quotes to
  `cache/quotes.json`.
- `app.py` (Flask) serves the page; the page reloads itself every 30 seconds.

Status as of 2026-11-30: we will start showing the dashboard to two new
partners next week.
