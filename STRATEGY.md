# Strategy

## The game

The bot starts with 1 BTC of paper money and trades ETH, SOL and RAY, each
quoted in BTC, on 15-minute candles. Every trade costs 0.3% and must be at
least 20% of total holdings; orders fill at the next candle's open. The
score is the final BTC times one minus the worst drawdown, so a strategy
that gains 8% but suffers a 10% drawdown scores worse than one that gains
5% with a 2% drawdown. Both halves of the score matter: capture the trend,
but never ride a deep hole.

## The idea

A slow, confirmed trend follower with a hard exit. Crypto trends persist
for hours to days at this horizon, but single candles are mostly noise
(the practice window's 15-minute log returns have a standard deviation of
about 0.3–0.5% per candle, with up closes only ~50% of the time). The
baseline's one-candle momentum rule trades 440 times in 288 steps and
loses 38% to fees and whipsaw. This bot trades rarely — 3 trades on the
whole practice window — and only when two horizons agree.

## Entry

For each asset independently, buy 30% of total holdings when **both**:

- the 8-candle (2 h) return is at least **+1.00%**, and
- the 64-candle (16 h) return is at least **+0.50%**.

The long window must be computable, so nothing is bought in the first 64
candles (16 h): early entries in the backtests were the main source of
losses in downtrends, where a noise bounce easily clears a short-window
threshold while the long window is still falling.

## Exit

Sell the whole position when **either**:

- the 8-candle return falls to **−3.00%** or worse (a sharp reversal), or
- the price has fallen **2.50% below the entry close** (a slow bleed).

## Risk controls

- **One position per asset, 30% of holdings.** Three assets at 30% leave
  10% in BTC. Buys are capped at the BTC actually available (net of buys
  still waiting to fill), so a buy is never rejected for insufficient BTC.
- **4-hour cooldown** after an exit before the same asset can be
  re-entered, so a dead-cat bounce does not trigger an immediate re-buy.
- **No new entries in the last 8 steps** (2 h): an order decided there
  could only fill on the final candle and would be closed at once for two
  fees.
- **Ledger mirror.** The bot tracks its own BTC balance, positions and
  pending orders exactly as the replay does (fills at the next candle's
  open, rejected when the asset has no candle at the next step), so its
  sizing uses the same total holdings the replay uses.

## What it is not

- No leverage, no shorting, no prediction of the next candle: the bot only
  follows the trend already visible in closed candles.
- No fitting to the practice window beyond choosing round thresholds: the
  parameters were picked for balance across the practice window, its two
  halves, the time-reversed window (a mirror-image downtrend) and
  return-shuffled copies, not for the best practice score alone.
- Deterministic: no randomness, no clock, no network. The same candles
  always give the same answers, so the two grading runs agree.

## Practice-window result (local grading, `grade-local --driver process`)

- Score **1.0466 BTC** (final 1.0657 BTC, worst drawdown 1.78%)
- 3 trades (one buy per asset), 0 rejected decisions
- Reference points on the same window: holding BTC only scores 1.0000;
  buying and holding 33% of each asset scores 1.0544 but falls to 0.8216
  on the time-reversed window, while this bot scores 0.9760 there.
