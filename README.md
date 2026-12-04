# BTC Ledger trading bot
[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/adheyusuf230801-ship-it/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-codex/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/adheyusuf230801-ship-it/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-codex/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

An original, deterministic trend and momentum entry for the make.fun
“BTC Ledger: Trade 14 Assets, Keep the Most BTC” bounty. Python 3.13,
standard library only.

Run with newline-delimited candle JSON on stdin:

```sh
echo '{"asset":"ETH","t":900000,"open":"35000000000","high":"35100000000","low":"34900000000","close":"35050000000","volume":"0"}' | python3 main.py
```

The grading invocation is `python3 -P -s /bot/main.py`.
Protocol `agent-fun/btc-ledger/v1` supplies ETH, SOL, and RAY candles in order
every 15 minutes. Prices are integer pBTC strings. The bot returns exactly
one flushed JSON hold, buy, or sell decision per line. Buys spend 30% of total
equity; sells request 100%. Orders execute at the next candle's open and pay
0.3% per fill. Starting equity is 1 BTC; scoring rewards final BTC and shallow
drawdown. A filled trade is required to qualify.

See [STRATEGY.md](STRATEGY.md) for signal parameters and ledger details.

Syntax check: `python3 -m py_compile main.py`.

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
