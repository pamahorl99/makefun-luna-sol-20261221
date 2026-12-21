"""Hourly paper-trading bot: oversold-dip scalps plus a confirmed-uptrend sleeve.

Strategy (chosen by a parameter search on the kit's dev window, then sanity
checked on cold-start 72h slices of it; the final window is 72 forward hours):

- For every symbol in the universe, track hourly closes. Once 24 closes are
  known, compute the z-score of the latest close against that 24h window.
- Dip sleeve: when z < -1.1 (statistically oversold versus its own day),
  target 14% of equity in that symbol. Keep holding while the dislocation
  persists; exit once z recovers above -0.4. This buys sharp hourly dips and
  sells the snap-back, and stays in cash through a steady downtrend, which is
  how it beats buy-and-hold when the market falls.
- Trend sleeve: if a symbol is not in a dip trade but is in a confirmed
  uptrend (EMA5 above EMA24 and the 24h return above +3%), also target 14%.
  This keeps the bot invested alongside buy-and-hold in a strong rally
  instead of sitting in cash while the baseline runs away.
- Sizing is flat 14% per name (cap is 25%), total target scaled to at most
  92% of equity so a cash buffer remains: sell proceeds do not fund buys in
  the same reply, so rotations must be payable from cash on hand.
- A 1%-of-equity no-trade band avoids paying the 15 bps round-trip cost to
  chase tiny weight drift. Buys are scaled down pro-rata if they exceed the
  cash actually available; the remainder is picked up on later bars.

Deterministic: no clock, no randomness, no network, no environment reads.

Robustness notes: missing or degenerate inputs (a flat 24h window with zero
variance, a zero reference close, or a symbol seen in targets before any bar
arrives) degrade to "hold cash for that symbol" rather than raising, so a
single malformed bar can never abort the whole batch reply.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

WINDOW = 24          # hours of history for the z-score and momentum
Z_ENTER = -1.1       # buy the dip below this z-score
Z_EXIT = -0.4        # sell once the z-score recovers above this
WEIGHT = 0.14        # target fraction of equity per active symbol
MAX_TOTAL = 0.92     # never target more than this fraction invested
BAND = 0.01          # ignore weight changes smaller than this fraction of equity
TREND_MOM = 0.03     # 24h return needed to confirm an uptrend
BUY_SLIP_BPS = 250   # do not chase a buy that gaps far above the last close
SELL_SLIP_BPS = 500  # exits are more urgent than entries


class Bot:
    def __init__(self):
        self.closes = {}   # symbol -> list of closes (scaled ints, ratio-safe)
        self.ema_fast = {}
        self.ema_slow = {}
        self.in_dip = {}

    def _update(self, state, batch):
        for bar in batch["bars"]:
            sym = bar["symbol"]
            close = int(bar["c"])
            self.closes.setdefault(sym, []).append(close)
            if sym in self.ema_fast:
                self.ema_fast[sym] += (2.0 / 6.0) * (close - self.ema_fast[sym])
                self.ema_slow[sym] += (2.0 / 25.0) * (close - self.ema_slow[sym])
            else:
                self.ema_fast[sym] = float(close)
                self.ema_slow[sym] = float(close)
                self.in_dip[sym] = False

    def _target(self, sym):
        closes = self.closes.get(sym, [])
        if len(closes) < WINDOW:
            return 0.0
        window = closes[-WINDOW:]
        mean = sum(window) / WINDOW
        var = sum((c - mean) ** 2 for c in window) / WINDOW
        sd = math.sqrt(var)
        z = (closes[-1] - mean) / sd if sd > 0 else 0.0
        if self.in_dip.get(sym, False):
            if z > Z_EXIT:
                self.in_dip[sym] = False
        elif z < Z_ENTER:
            self.in_dip[sym] = True
        if self.in_dip.get(sym, False):
            return WEIGHT
        reference = closes[-WINDOW]
        momentum = closes[-1] / reference - 1.0 if reference > 0 else 0.0
        if self.ema_fast.get(sym, 0.0) > self.ema_slow.get(sym, 0.0) and momentum > TREND_MOM:
            return WEIGHT
        return 0.0

    def on_batch(self, state, batch):
        self._update(state, batch)
        if state.warming_up:
            return []
        equity = state.equity
        if equity <= 0:
            return []
        targets = {sym: self._target(sym) for sym in state.symbols}
        total = sum(targets.values())
        if total > MAX_TOTAL:
            scale = MAX_TOTAL / total
            targets = {sym: w * scale for sym, w in targets.items()}

        sells = []
        buys = []  # (symbol, notional)
        for sym in sorted(targets):
            held = state.positions.get(sym)
            held_value = state.value(sym, held.qty) if held else 0
            diff = int(targets[sym] * equity) - held_value
            if abs(diff) < BAND * equity:
                continue
            if diff > 0:
                room = state.weight_room(sym)
                notional = min(diff, room)
                if notional >= 1_000_000:  # harness minimum notional
                    buys.append((sym, notional))
            elif held and held.qty > 0:
                # Sell the fraction of the position that closes the gap.
                frac = min(1.0, -diff / held_value) if held_value > 0 else 1.0
                qty = int(held.qty * frac)
                if qty > 0:
                    sells.append({
                        "side": "sell",
                        "symbol": sym,
                        "qty": qty,
                        "max_slippage_bps": SELL_SLIP_BPS,
                    })

        # Sell proceeds cannot fund buys in the same reply, so buys must fit
        # in the cash on hand right now; scale pro-rata if they do not.
        spendable = int(state.cash * 0.99)
        total_buy = sum(amount for _, amount in buys)
        orders = list(sells)
        for sym, amount in buys:
            if total_buy > spendable and total_buy > 0:
                amount = amount * spendable // total_buy
            if amount >= 1_000_000:
                orders.append({
                    "side": "buy",
                    "symbol": sym,
                    "notional_quote_units": amount,
                    "max_slippage_bps": BUY_SLIP_BPS,
                })
        return orders[: state.hello["caps"]["max_orders_per_bar"]]


_bot = Bot()
makefun_bars.run(_bot.on_batch)
