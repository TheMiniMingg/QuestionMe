"""Post to the on-call channel's webhook (URL from the environment)."""

import os

import requests


def send(text):
    requests.post(os.environ["ONCALL_WEBHOOK"], json={"text": text}, timeout=10).raise_for_status()
