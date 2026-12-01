# Strategy

A long-only 1-minute scalp bot for cbBTC/USDC, built against this
competition's dev window (1,440 one-minute bars, 1–2 Dec 2026). The window
rises about 290 bps end to end, but it is two different markets in one: the
first 720 bars are choppy and the last 720 carry the rally. A full-size
round trip costs about 26 bps in fee, slippage and pool impact while a
typical 1-minute move is only a few bps, so fast scalping cannot pay and
the bot instead trades small, rides the trend while it lasts, and cuts
losers quickly.

## How the parameters were chosen

A local replay reproducing the harness fill model exactly (4 bps fee, 2 bps
slippage, constant-product impact against each bar's open depth, fills at
the next bar's open) swept the strategy family over this dev window. The
slow trend-riding variants made the most money (up to about +$35) but only
traded ~27 times over 1,440 bars — about 5 over a 240-bar race window, far
under the 20-trade guardrail. The chosen parameters keep most of the profit
while trading often enough to have a realistic shot at the guardrail: 134
trades over the dev window scales to roughly 22 over a 240-bar race
window. The neighbourhood is a plateau rather than a spike: nearby
parameter sets score between about +$3 and +$7 with 120–150 trades, though
a trailing stop under 100 bps or a hold limit under 90 bars turns the
result negative, so those two sit just inside the safe side.

## Rules

All comparisons are integer arithmetic on closes; no randomness, no clock,
no network, so two runs on the same bars answer identically.

Entries (flat only, at most one open position, $100 each):

- **Breakout:** the close beats every close of the previous 12 bars.
- **Dip:** the close fell at least 15 bps over the last 5 bars *and* the
  bar closed above its own open (the bounce has started).

Adds (while holding):

- A fresh 12-bar high at least 5 bars after the last buy adds $100, up to
  a $1,000 position.

Exits (whole position, whichever comes first):

- Stop: position value 15 bps under its cost.
- Trailing give-back: position value 100 bps under the highest value since
  the position opened.
- Timeout: 90 bars since the last fill that built the position.

A sell the replay refuses (open past the slippage cap) is re-sent on the
next bar while its reason holds. Every order caps slippage at 200 bps from
the close it was decided on.

## Parameters

| Parameter | Value |
| --- | --- |
| Breakout lookback / entry size | 12 bars / $100 |
| Dip lookback / threshold / size | 5 bars / 15 bps / $100 |
| Add spacing / size / position cap | 5 bars / $100 / $1,000 |
| Stop / trailing give-back / hold limit | 15 bps / 100 bps / 90 bars |
| Max slippage per order | 200 bps |

## Local grade (dev window, 1,440 bars)

Run with the kit's grader
(`node cli/makefun.mjs grade-local --kit <kit> --bot <entry> --driver process`):

| Run | Net PnL | Trades | Max drawdown | Determinism |
| --- | --- | --- | --- | --- |
| v1 (as written) | +$6.190292 | 134 | 1.7542% | reproduced |
| v1 re-run | +$6.190292 | 134 | 1.7542% | identical action log |
| v2 (pyramid size cleanup) | +$6.190292 | 134 | 1.7542% | identical action log |

Fees paid: $7.52. Win rate 7.3%, Sharpe 0.0116, exposure 36.3%.
Guardrails met on dev. At 2x fees the net PnL would be −$1.33, so the
edge is thin against costs — it depends on catching moves bigger than the
round-trip cost, which is exactly what the breakout and dip entries are
for. The offline sweep predicted +$6.190292 / 134 trades before the first
grade-local run, and the grader matched it to the digit, which validates
the replay.

## Caveats

- **Trade pace is near the guardrail, not safely above it.** 134 trades
  over 1,440 dev bars scales to about 22 over the 240-bar race window,
  just above the 20-trade bar. If the race window is quieter than dev,
  the entry can miss the bar and rank below every entry that meets it.
- **The profit is concentrated.** Split-half checks show the first 720
  bars lose about $12 and the last 720 gain about $12: the edge is riding
  the late-window rally, not a steady per-trade edge. If the race window
  is choppy instead of trending, this bot is expected to lose a few
  dollars.
- Nothing here is fitted to dev-window prices, dates, or bar indices: the
  rules are generic breakout/dip/trailing-stop rules with round
  parameters.
