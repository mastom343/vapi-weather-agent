#!/usr/bin/env python3
"""vapi-weather-agent: a tiny autonomous agent that pays for live data.

The agent buys current weather for one or more cities from a paid
x402 endpoint listed on vAPI Call (SkyCast, $0.001 USDC per call on
Base), then turns the raw readings into a short briefing with a
practical recommendation. Payment is handled by the vapi-network CLI,
which signs the x402 exact-scheme USDC payment from the agent wallet
you linked to your vAPI account. No API keys, no subscriptions: the
agent pays per call, only for what it uses, and every payment leaves
a verifiable Base mainnet transaction.

Usage:
    python3 agent.py [city ...]

Configuration (environment, see .env.example):
    CITIES    comma-separated default cities (default: Makassar)
    MAX_USD   hard per-call spending cap passed to the CLI (default: 0.01)
    VAPI_BIN  path to the vapi CLI binary (default: vapi)

Prerequisites: `npm install -g vapi-network`, then `vapi setup` and
`vapi login` so an agent wallet is linked and funded with a little
USDC on Base. See README.md.
"""

import json
import os
import re
import subprocess
import sys

WEATHER_URL = "https://skycast.clawca.sh/weather"
TX_RE = re.compile(r"0x[0-9a-fA-F]{64}")


def pay_for_weather(city: str, max_usd: str, vapi_bin: str) -> dict:
    """Call the paid weather endpoint through vAPI and return the result.

    The CLI negotiates the x402 payment: it reads the 402 offer, signs
    a USDC payment on Base from the linked agent wallet (respecting the
    wallet's per-call and per-day caps), retries with the payment
    header, and prints the API response plus a payment receipt as JSON.
    """
    url = f"{WEATHER_URL}?city={city.replace(' ', '%20')}"
    cmd = [vapi_bin, "pay", url, "--method", "GET", "--max", max_usd, "--json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(
            f"vapi pay failed for {city!r} (exit {proc.returncode}): "
            f"{proc.stderr.strip() or proc.stdout.strip()}"
        )
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"raw": proc.stdout.strip()}


def find_tx_hash(payload: object) -> str | None:
    """Best-effort extraction of the Base payment tx hash from a receipt."""
    match = TX_RE.search(json.dumps(payload))
    return match.group(0) if match else None


def extract_reading(payload: dict) -> dict:
    """Pull the weather reading out of the CLI's response envelope."""
    for key in ("response", "result", "data", "body"):
        value = payload.get(key)
        if isinstance(value, dict) and value:
            return value
    return payload


def recommend(reading: dict) -> str:
    """One practical line of advice from a weather reading."""
    text = json.dumps(reading).lower()
    temp = None
    for key in ("temperature", "temp", "temperature_c", "temp_c"):
        if isinstance(reading.get(key), (int, float)):
            temp = float(reading[key])
            break
    if any(word in text for word in ("rain", "drizzle", "shower", "storm")):
        return "Rain in the picture: carry an umbrella and expect wet roads."
    if temp is not None and temp >= 32:
        return "Hot out there: hydrate and avoid midday exertion."
    if temp is not None and temp <= 18:
        return "Cool conditions: a light jacket should do."
    return "Conditions look friendly for being outdoors."


def main(argv: list[str]) -> int:
    cities = argv[1:] or [
        c.strip()
        for c in os.environ.get("CITIES", "Makassar").split(",")
        if c.strip()
    ]
    max_usd = os.environ.get("MAX_USD", "0.01")
    vapi_bin = os.environ.get("VAPI_BIN", "vapi")

    print("vapi-weather-agent: buying live weather via vAPI Call (x402, Base USDC)")
    print(f"Per-call cap: ${max_usd} | Cities: {', '.join(cities)}\n")

    for city in cities:
        payload = pay_for_weather(city, max_usd, vapi_bin)
        reading = extract_reading(payload)
        tx = find_tx_hash(payload)
        print(f"== {city} ==")
        print(json.dumps(reading, indent=2)[:800])
        print(f"Advice: {recommend(reading)}")
        if tx:
            print(f"Payment tx: https://basescan.org/tx/{tx}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
