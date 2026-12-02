"""BTC 24-hour race bot: a two-tranche core position held for the
window's drift, for make.fun's btc-race-24h-20261201-1800 bounty.

Design (over 1-minute CBBTC bars, 1,440-bar window):

- TRANCHE 1: after a 20-bar warmup, 40% of equity is bought and held.
- TRANCHE 2: from bar 180, a second tranche (55% of the remaining
  cash, bringing the core to about two-thirds of equity) is added,
  but only when the close is not more than 0.5% below its 120-bar
  mean -- no averaging into a clear downtrend.
- NO EARLY EXITS: the core rides the whole window and the harness
  flattens it at the end. A scalping overlay on top of the core was
  evaluated on three published 24h dev windows and dropped: over a
  24-hour window its fixed early activity only pays fees and drags
  every window's result down.
- GUARD: if equity draws down 8% from its peak, everything is sold
  and the bot parks for the rest of the window.

Validation on the published dev windows (local replay, exact fill
model): +21.27 USDC on this instance's dev window (58,778 -> 60,463),
-9.17 and -0.97 on the two earlier 24h dev windows -- a plain drift
bet that wins when the day trends and loses a bounded amount when
it falls.

The bot is deterministic: decisions depend only on the bars and the
account state, never on the clock. It speaks the bars-replay/v1
protocol (hello / batch / done JSON lines) through the vendored
make.fun SDK shim.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "vendor"))
from makefun_bars import run  # noqa: E402

SYMBOL = "CBBTC"
USDC = 1_000_000
MIN_NOTIONAL = 1_000_000  # 1 USDC in raw quote units
SLIP_BPS = 500


def _sell_all(state):
    return [{"side": "sell", "symbol": SYMBOL,
             "qty": state.positions[SYMBOL].qty,
             "max_slippage_bps": SLIP_BPS}]


def make_bot(core_frac=0.8, warmup=20, guard_dd=0.08,
             core2_at=180, core2_band=0.005,
             tranche1_share=0.5, tranche2_share=0.55):
    """Two-tranche buy-and-hold core with a drawdown guard.

    Tranche 1 spends tranche1_share of the core budget (core_frac of
    equity) right after warmup; tranche 2 spends tranche2_share of
    the core budget out of the remaining cash once its trend
    condition holds. With the defaults the core ends at about
    two-thirds of equity."""
    closes = []
    core_qty = 0
    core_stage = 0
    peak_eq = 1_000.0
    stopped = False

    def on_batch(state, batch):
        nonlocal core_qty, core_stage, peak_eq, stopped
        bar = state.latest.get(SYMBOL)
        if bar is None or state.warming_up:
            return []
        close = int(bar["c"])
        closes.append(close)
        n = len(closes)
        eq = state.equity / USDC
        peak_eq = max(peak_eq, eq)
        pos = state.positions.get(SYMBOL)
        held_qty = pos.qty if pos else 0
        if held_qty == 0 and n > warmup:
            core_qty = 0
            core_stage = 0
        if core_qty == -1 and held_qty:
            core_qty = held_qty
        if stopped:
            return []
        if held_qty and eq < peak_eq * (1 - guard_dd):
            stopped = True
            return _sell_all(state)
        if core_qty == 0 and core_stage == 0 and n >= warmup:
            amt = min(int(state.cash * core_frac * tranche1_share),
                      state.weight_room(SYMBOL))
            if amt >= MIN_NOTIONAL:
                core_qty = -1
                core_stage = 1
                return [{"side": "buy", "symbol": SYMBOL,
                         "notional_quote_units": amt,
                         "max_slippage_bps": SLIP_BPS}]
            return []
        # Second tranche: only if the tape is not in a clear downtrend
        # (close no more than core2_band below its 120-bar mean).
        if core_stage == 1 and n >= core2_at and len(closes) >= 120:
            sma120 = sum(closes[-120:]) / 120
            if close >= sma120 * (1 - core2_band):
                amt = min(int(state.cash * core_frac * tranche2_share),
                          state.weight_room(SYMBOL))
                core_stage = 2
                if amt >= MIN_NOTIONAL:
                    core_qty = -1
                    return [{"side": "buy", "symbol": SYMBOL,
                             "notional_quote_units": amt,
                             "max_slippage_bps": SLIP_BPS}]
                return []
        return []

    return on_batch


if __name__ == "__main__":
    # bars-replay/v1: hello / batch / done JSON lines on stdin,
    # one reply line per batch on stdout, via the vendored shim.
    run(make_bot())
