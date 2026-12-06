"""Read news, ask the model, place trades."""
import json

from broker import Broker
from llm import chat
from news import new_articles

SYSTEM = """You are a trading assistant for a personal account. Read the news and
decide whether to buy or sell any watchlist stock. You can call get_quote(symbol)
and place_order(symbol, side, qty). When finished, reply with DONE."""

TOOLS = {
    "get_quote": lambda b, a: b.quote(a["symbol"]),
    "place_order": lambda b, a: b.order(a["symbol"], a["side"], a["qty"]),
}


def run_once(broker: Broker, watchlist: list[str]) -> None:
    articles = new_articles(watchlist)
    messages = [{"role": "system", "content": SYSTEM}]
    for art in articles:
        messages.append({"role": "user", "content": f"{art.title}\n\n{art.full_text}"})
    while True:
        reply = chat(messages, tools=list(TOOLS))
        if reply.text.strip() == "DONE":
            return
        call = json.loads(reply.text)
        result = TOOLS[call["tool"]](broker, call["args"])
        messages.append({"role": "assistant", "content": reply.text})
        messages.append({"role": "user", "content": json.dumps(result)})
