# btc-ledger-bot

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/xxinzian-ship-too/makefun-btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/xxinzian-ship-too/makefun-btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A slow-trend trading bot for make.fun's "BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty. It reads 15-minute candles quoted in BTC (ETH, SOL, RAY) on stdin and answers each with hold, buy or sell, starting from 1 BTC of paper money. It only rides a trend confirmed on two horizons (2 h and 16 h) and exits on a sharp reversal or a slow bleed from its entry, so it keeps most of an uptrend while sitting in BTC through a downtrend.

See [STRATEGY.md](STRATEGY.md) for how it decides.

## Run it

```sh
node main.ts
```

`main.ts` is a single file with no dependencies and no imports; it runs on Node 22 as it is. It reads one JSON candle per line on stdin and writes exactly one JSON decision per line on stdout (see the `agent-fun/btc-ledger/v1` protocol in the kit), then exits at end of input.

---

<sub>Entered on [make.fun](https://make.fun/?ref=e1ep60xs&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
