"""New articles mentioning watchlist stocks, with full text from the publisher's page."""
import requests

FEED = "https://newsapi.example.com/v1/search"


def new_articles(watchlist):
    hits = requests.get(FEED, params={"q": " OR ".join(watchlist)}, timeout=10).json()
    out = []
    for item in hits["articles"]:
        page = requests.get(item["url"], timeout=10).text
        out.append(type("Article", (), {"title": item["title"], "full_text": page}))
    return out
