[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/danielhutapea36/btc-race-4h-20261201-1000-entry/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/danielhutapea36/btc-race-4h-20261201-1000-entry/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A long-only BTC scalping bot for the make.fun 4-hour race on 1-minute
cbBTC bars. From $1,000 USDC it buys 12-bar breakouts and sharp 5-bar dips
once the bounce has started, adds $100 to running trends up to a $1,000
position, and exits on a 15 bps stop, a 100 bps trailing give-back, or
after 90 bars. See [STRATEGY.md](STRATEGY.md) for the rules, the
parameters, and the local grade on the dev window.

## Run it

```sh
PYTHONHASHSEED=0 python3 -P -s main.py
```

The bot speaks `agent-fun/bars-replay/v1` on stdin/stdout: one JSON line per
1-minute bar in, exactly one reply per bar out. Standard library only;
`vendor/makefun_bars.py` is a byte-identical copy of the kit's Python shim.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
