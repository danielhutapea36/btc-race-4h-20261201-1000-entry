"""A long-only cbBTC/USDC scalper for make.fun's btc-race-4h-20261201-1000.

One 1-minute bar arrives per batch and every order fills at the next bar's
open, so the bot only ever reacts to closed bars. It keeps a short memory of
the closes and opens it has seen, and it holds at most one position at a
time. All arithmetic on prices is integer basis-point math; there is no
randomness, no clock and no network, so replaying the same bars gives the
same orders every time.

How it trades
-------------
The dev window (1,440 one-minute bars) rises about 290 bps end to end, but
its first half is choppy and its second half carries the rally, and a
full-size round trip costs roughly 26 bps in fee, slippage and pool impact
while a typical 1-minute move is only a few bps. So the bot trades small,
lets winners run while the trend lasts, and cuts losers fast:

* Breakout entry: the close prints above every close of the previous 12
  bars. It buys $100.
* Dip entry: the close has dropped at least 15 bps over the last 5 bars and
  the bar itself closed above its own open, so the bounce is already under
  way. It buys $100.
* Add: while holding, each fresh 12-bar high at least 5 bars after the
  previous buy adds $100, until the position is worth $1,000.

Exits sell the whole position, whichever fires first: the position is worth
15 bps less than it cost, it has given back 100 bps from the highest value
it reached since the position opened, or 90 bars have passed since the last
fill that built the position. A sell the replay refuses (the next open
moved past the slippage cap) is sent again on the next bar while the exit
reason still holds. Every order caps slippage at 200 bps from the close
the decision was taken on.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# A breakout needs the close above every close of this many prior bars.
BREAKOUT_BARS = 12
# Every entry and every add is this many USDC.
ORDER_USDC = 100
# A dip entry needs the close down this far over this many bars, and the
# bar to have closed above its own open.
DIP_BARS = 5
DIP_BPS = 15
# Adds: at least this many bars apart, until the position is worth this
# many USDC.
ADD_GAP_BARS = 5
POSITION_CAP_USDC = 1000
# Exits: stop under cost, give-back from the peak, bars since last fill.
STOP_BPS = 15
GIVEBACK_BPS = 100
HOLD_LIMIT_BARS = 90
# Slippage cap on every order, in bps from the close it was decided on.
SLIPPAGE_CAP_BPS = 200

USDC_UNIT = 1_000_000  # quote units per USDC (quote_scale 6)
MIN_ORDER = 100 * USDC_UNIT


def move_bps(new, old):
    """How far new moved from old, in whole basis points (floored)."""
    return (new - old) * 10_000 // old if old > 0 else 0


class Book:
    """The bot's memory: bars seen and the open position's shape."""

    def __init__(self):
        self.closes = []
        self.opens = []
        self.in_position = False
        self.last_fill_bar = -1  # bar index of the latest buy that filled
        self.last_add_bar = -10**9  # bar index of the latest buy it sent
        self.high_water = 0  # highest position value since opening, quote units

    def absorb(self, state, batch):
        """Fold this batch's fills into the position record.

        A buy that filled (re)starts the hold clock at this bar; a batch
        that leaves no position behind closes the record out.
        """
        bar_now = len(self.closes) - 1
        for fill in batch.get("fills", []):
            if fill.get("symbol") != SYMBOL:
                continue
            if fill.get("status") == "filled" and fill.get("side") == "buy":
                self.last_fill_bar = bar_now
        held = state.positions.get(SYMBOL)
        if held is not None and not self.in_position:
            self.in_position = True
            self.high_water = state.value(SYMBOL, held.qty)
        elif held is None and self.in_position:
            self.in_position = False
            self.last_fill_bar = -1
            self.last_add_bar = -10**9
            self.high_water = 0

    def buy_order(self, state, usdc):
        """A buy of usdc USDC, clipped to cash, or None when too small."""
        size = min(usdc * USDC_UNIT, state.cash)
        if size < MIN_ORDER:
            return None
        return {
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": size,
            "max_slippage_bps": SLIPPAGE_CAP_BPS,
        }

    def sell_order(self, held):
        return {
            "side": "sell",
            "symbol": SYMBOL,
            "qty": held.qty,
            "max_slippage_bps": SLIPPAGE_CAP_BPS,
        }

    def fresh_high(self):
        """True when this close tops every close of the breakout window."""
        if len(self.closes) <= BREAKOUT_BARS:
            return False
        return self.closes[-1] > max(self.closes[-BREAKOUT_BARS - 1 : -1])

    def orders(self, state):
        """The orders for this batch: at most one, or none."""
        close = state.close(SYMBOL)
        if close is None or state.warming_up:
            return []
        bar_now = len(self.closes) - 1
        held = state.positions.get(SYMBOL)
        if held is not None:
            return self._while_holding(state, held, bar_now)
        return self._while_flat(state, bar_now)

    def _while_holding(self, state, held, bar_now):
        value = state.value(SYMBOL, held.qty)
        if value > self.high_water:
            self.high_water = value
        below_cost = move_bps(value, held.cost)
        off_peak = move_bps(self.high_water - value, self.high_water)
        if (
            below_cost <= -STOP_BPS
            or off_peak >= GIVEBACK_BPS
            or bar_now - self.last_fill_bar >= HOLD_LIMIT_BARS
        ):
            return [self.sell_order(held)]
        if (
            self.fresh_high()
            and bar_now - self.last_add_bar >= ADD_GAP_BARS
            and value < POSITION_CAP_USDC * USDC_UNIT
        ):
            # Add at most ORDER_USDC, and never past the position cap.
            room_usdc = (POSITION_CAP_USDC * USDC_UNIT - value) // USDC_UNIT
            order = self.buy_order(state, min(ORDER_USDC, room_usdc))
            if order is not None:
                self.last_add_bar = bar_now
                return [order]
        return []

    def _while_flat(self, state, bar_now):
        if self.fresh_high():
            order = self.buy_order(state, ORDER_USDC)
            if order is not None:
                self.last_add_bar = bar_now
                return [order]
            return []
        if len(self.closes) > DIP_BARS:
            start = self.closes[-DIP_BARS - 1]
            now = self.closes[-1]
            fell_enough = (now - start) * 10_000 <= -DIP_BPS * start
            bouncing = now > self.opens[-1]
            if fell_enough and bouncing:
                order = self.buy_order(state, ORDER_USDC)
                if order is not None:
                    self.last_add_bar = bar_now
                    return [order]
        return []


BOOK = Book()


def on_batch(state, batch):
    """Answer one batch with the orders decided on its bar.

    The bar is recorded first, then the batch's fills, then the decision is
    made on the close the batch carries. A batch with no bar for the symbol
    records nothing: the previous close must not be counted twice, and no
    decision is taken on a stale close.
    """
    if not any(b.get("symbol") == SYMBOL for b in batch.get("bars", [])):
        return []
    bar = state.latest.get(SYMBOL)
    if bar is not None:
        BOOK.closes.append(int(bar["c"]))
        BOOK.opens.append(int(bar["o"]))
    BOOK.absorb(state, batch)
    return BOOK.orders(state)


makefun_bars.run(on_batch)
