# vapi-weather-agent

A tiny autonomous agent that **pays for live data per call** instead of
holding API keys. It buys current weather from a paid
[x402](https://www.x402.org/) endpoint listed on
[vAPI Call](https://vapinetwork.ai) (SkyCast, **$0.001 USDC per call on
Base**), then turns the readings into a short briefing with practical
advice. Every purchase is settled in USDC on Base mainnet and leaves a
transaction you can verify on BaseScan.

Why this matters for agents: an autonomous agent cannot sign up for
SaaS plans or guard API keys well, but it can hold a small wallet with
hard spending caps and pay $0.001 only when it actually needs data.
vAPI Call is the marketplace; x402 is the payment rail; the
`vapi-network` CLI is the agent's wallet and payment client.

## How it works

1. The agent runs `vapi pay https://skycast.clawca.sh/weather?city=… --max 0.01`.
2. The endpoint answers `402 Payment Required` with an x402 v2 offer
   (exact scheme, USDC on Base, $0.001).
3. The CLI signs the payment from the agent wallet linked to your vAPI
   account — respecting the wallet's per-call and per-day caps — and
   retries with the payment header.
4. The endpoint returns the weather JSON; the agent prints the reading,
   one line of advice, and the BaseScan link for the payment tx.

## Setup (under 10 minutes)

Prerequisites: Node.js, Python 3.10+, and a vAPI account with a linked
agent wallet holding a little USDC on Base (a few cents is plenty).

```bash
# 1. Install the vAPI CLI
npm install -g vapi-network

# 2. Create/link your agent wallet (follow the prompts; approve the
#    link code with your own wallet in the browser)
vapi setup
vapi login

# 3. Check the agent wallet and its spending caps
vapi status

# 4. Configure this agent (optional; defaults work)
cp .env.example .env   # then edit CITIES / MAX_USD if you like

# 5. Run it — this spends $0.001 USDC per city on Base
python3 agent.py Makassar
python3 agent.py Makassar Jakarta Singapore
```

## Expected output

```text
vapi-weather-agent: buying live weather via vAPI Call (x402, Base USDC)
Per-call cap: $0.01 | Cities: Makassar

== Makassar ==
{ ...current weather JSON from SkyCast... }
Advice: Rain in the picture: carry an umbrella and expect wet roads.
Payment tx: https://basescan.org/tx/0x…
```

## Safety

- `MAX_USD` is a hard per-call cap passed to the CLI; the agent wallet
  also enforces its own per-call/per-day caps set in vAPI.
- No secrets live in this repo. Wallet keys stay in the vAPI vault on
  your machine; `.env` only holds city names and the spending cap.
- The agent only ever calls the one weather endpoint above.

## Configuration

| Variable   | Default    | Meaning                                  |
| ---------- | ---------- | ---------------------------------------- |
| `CITIES`   | `Makassar` | Comma-separated cities when none are given on the command line |
| `MAX_USD`  | `0.01`     | Hard per-call spending cap in USD        |
| `VAPI_BIN` | `vapi`     | Path to the vapi CLI binary              |

## License

MIT — see [LICENSE](LICENSE).
