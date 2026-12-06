"""Desk dashboard."""

import json

from flask import Flask, render_template

from fmt import change_cell, money

app = Flask(__name__)

POSITIONS = {"ZZAB": 1200, "ZZCD": -400, "ZZGH": 2500, "ZZMN": 800}


def load() -> dict:
    with open("cache/quotes.json") as f:
        return json.load(f)


@app.route("/")
def index():
    data = load()
    stocks = []
    for q in data["stocks"]:
        row = {"symbol": q["symbol"], "last": money(q["last"]), "change": change_cell(q["last"], q["prev_close"])}
        qty = POSITIONS.get(q["symbol"], 0)
        row["pnl_today"] = money(qty * (q["last"] - q["prev_close"]))
        row["pnl_cls"] = "up" if qty * (q["last"] - q["prev_close"]) >= 0 else "down"
        stocks.append(row)
    rates = [
        {"name": r["name"], "last": f"{r['last']:.2f}%", "change": change_cell(r["last"], r["prev_close"])}
        for r in data["rates"]
    ]
    return render_template("index.html", stocks=stocks, rates=rates)


if __name__ == "__main__":
    app.run(port=8050)
