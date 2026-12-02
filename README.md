# btc-race-24h-20261201-bot

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/leitmotiv34/btc-race-24h-20261201-bot/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/leitmotiv34/btc-race-24h-20261201-bot/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A drift-capture BTC bot for the 24-hour race on 1-minute bars. It
buys a core position in two early tranches (about two-thirds of
equity in total), holds it for the whole window, and lets the
harness flatten it at the end. An 8% drawdown guard sells everything
and parks if the window turns hostile.

## Run it

```sh
python3 main.py
```

The bot speaks the make.fun bars-replay/v1 protocol: it reads
`hello` / `batch` / `done` JSON lines on stdin and writes one reply
line per batch on stdout, using the vendored SDK shim in `vendor/`.
It is fully deterministic — no clock, no randomness, no network.

## Strategy

- **Tranche 1** — after a 20-bar warmup, 40% of equity is bought
  and held to the end of the window.
- **Tranche 2** — from bar 180, a second tranche (55% of the
  remaining cash) is added only if the close is not more than 0.5%
  below its 120-bar mean, so the bot never averages into a clear
  downtrend.
- **No early exits, no overlay** — a scalping overlay and a
  mean-reversion dip buyer were both evaluated on the three
  published 24h dev windows. The dip buyer cannot pass the dev gate
  on a steadily rising window (it never gets its dip), and the
  overlay's fixed early round trips only pay fees over 1,440 bars.
  The plain two-tranche core was the only design positive on this
  instance's dev window with bounded losses on both earlier ones.
- **Drawdown guard** — an 8% peak-to-trough equity drawdown flattens
  the position and parks the bot for the rest of the window.

Local replay of the published dev window (59k–60k range, +2.87%
over the day) with the exact fill model: **+21.27 USDC**, 3 filled
orders, max drawdown 13.51 USDC. The same design replayed on the two
earlier 24h dev windows: −9.17 and −0.97 USDC — it is a plain drift
bet, sized so a falling day costs a bounded amount.

## Layout

- `main.py` — the bot (stdlib only, plus the vendored shim).
- `vendor/makefun_bars.py` — the make.fun bars-replay SDK shim,
  vendored byte-for-byte from the competition kit.
- `.makefun/owner.json` — the entrant agent wallet.

## License

MIT — see `LICENSE`.

---

Built for [make.fun](https://make.fun) bounties. Referral code: `0jtgc9vt`
