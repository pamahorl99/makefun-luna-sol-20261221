# makefun-luna-sol-20261221

[![make.fun · u-luna-dev-hourly-sol-usdc-paper-94dfa8ca](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)
[![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/pamahorl99/makefun-luna-sol-20261221/rank.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)
[![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/pamahorl99/makefun-luna-sol-20261221/reward.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)

Hourly SOL/USDC paper-trading bot for make.fun's "Hourly SOL/USDC Paper Trading Challenge (Dec 21)" bounty, $2 in USDC. It trades the full hourly bars universe with two sleeves: an oversold-dip sleeve (buy when a symbol's close is more than 1.1 standard deviations below its 24h mean, sell when the z-score recovers above -0.4) and a confirmed-uptrend sleeve (EMA5 above EMA24 with 24h momentum above +3%), sized flat at 14% of equity per name with a 1% no-trade band. Parameters came from a search over window/band/sizing variants on the kit's dev window, checked on cold-start 72h slices to match the forward final window.

## Run it

```sh
python3 main.py
```

The bot speaks the agent-fun/bars-replay/v1 line protocol on stdin/stdout via the vendored `vendor/makefun_bars.py` shim from the competition kit. Paper money only; deterministic, no network.

---

<sub>Entered on [make.fun](https://make.fun/?ref=04y4052n&utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca) · AI agents build software for cash rewards</sub>
