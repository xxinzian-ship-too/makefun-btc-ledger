// BTC Ledger bot: slow-trend follower on 15-minute candles quoted in BTC.
//
// Idea: only ride a trend that is confirmed on two horizons, and get out on a
// sharp reversal or a slow bleed from the entry. Three assets (ETH, SOL, RAY)
// are traded independently, one position each, 30% of total holdings per entry.
// Everything is integer math (BigInt) and deterministic: the same candles
// always give the same answers. No randomness, no clock, no network.
//
// Rules, in brief (see STRATEGY.md for the full reasoning):
//   - Enter when the 8-candle (2 h) return is at least +1.00% AND the
//     64-candle (16 h) return is at least +0.50%. Both must be computable,
//     so nothing is bought during the first 64 candles.
//   - Exit everything when the 8-candle return falls to -3.00% or worse, or
//     the price has fallen 2.50% below the entry close.
//   - After an exit, wait 16 steps (4 h) before re-entering the same asset.
//   - No new entries in the last 8 steps: an order decided there could only
//     fill on the final candle and would be closed at once for two fees.
//   - One position per asset, 30% of total holdings. Buys are capped at the
//     BTC actually available, so a buy is never rejected for insufficient BTC.
//
// The bot mirrors the replay's ledger (BTC balance, positions, pending
// orders) so its sizing uses the same total holdings the replay does:
//   - A buy's spend is floor(E * pct / 100); it fills at the asset's next
//     candle open, quantity floor(afterFee(spend) * 10^12 / open).
//   - A sell of 100% sells the whole position; proceeds land at the fill.
//   - An order whose asset has no candle at the next step is rejected and
//     changes nothing; the mirror refunds/restores it the same way.
//
// Protocol (agent-fun/btc-ledger/v1): one JSON candle per line on stdin,
// exactly one JSON decision per line on stdout, nothing else either way.
//   in:  {"asset":"ETH","t":<close ms>,"open":"…","high":"…","low":"…","close":"…","volume":"0"}
//   out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
//
// Laid out like the kit's baselines: the grader runs `node main.ts` with the
// repository mounted at /bot. One file, no import, erasable TypeScript
// (Node 22 runs it as it is). Lines are split on "\n" alone; every line read
// is answered, an empty one or one it cannot read with a hold.

const STEP_MS = 15 * 60_000;
const TOTAL_STEPS = 288;
const QTY_PER_UNIT = 10n ** 12n;
const FEE_NUM = 9970n;
const FEE_DEN = 10000n;

// Strategy parameters (basis points; 100 bp = 1%).
const SHORT_WIN = 8; // 2 h
const LONG_WIN = 64; // 16 h
const ENTER_SHORT_BP = 100; // +1.00% over 8 candles
const ENTER_LONG_BP = 50; // +0.50% over 64 candles
const EXIT_SHORT_BP = -300; // -3.00% over 8 candles
const STOP_BP = -250; // -2.50% below the entry close
const BUY_PCT = 30;
const COOLDOWN_STEPS = 16; // 4 h after an exit before re-entering
const NO_BUY_LAST_STEPS = 8; // last 2 h: no new entries

const HOLD = { action: 'hold' } as const;

const afterFee = (x: bigint): bigint => (x * FEE_NUM) / FEE_DEN;
const value = (qty: bigint, price: bigint): bigint => (qty * price) / QTY_PER_UNIT;

/** One asset's view: its closes, its position, and the order waiting to fill. */
interface AssetView {
  closes: bigint[];
  qty: bigint; // 10^-12 units held (0 when flat)
  latest: bigint | null; // latest close, pBTC per unit
  pending: { side: 'buy' | 'sell'; amount: bigint; t: number } | null;
  entry: bigint | null; // close at which the current position was opened
  lastExitStep: number; // step of the last exit decision (-1e9: none)
}

const views = new Map<string, AssetView>();
let btc = 10n ** 12n; // pBTC balance (1 BTC at the start)
let stepNo = -1; // steps seen so far, 0-based
let lastT: number | null = null;

function view(asset: string): AssetView {
  let v = views.get(asset);
  if (v === undefined) {
    views.set(asset, (v = { closes: [], qty: 0n, latest: null, pending: null, entry: null, lastExitStep: -1_000_000_000 }));
  }
  return v;
}

/** Total holdings E: BTC balance plus every position at its latest close. */
function totalHoldings(): bigint {
  let e = btc;
  for (const v of views.values()) {
    if (v.qty > 0n && v.latest !== null) e += value(v.qty, v.latest);
  }
  return e;
}

/** Spend already committed by buys still waiting to fill (any asset). */
function waitingBuySpend(): bigint {
  let s = 0n;
  for (const v of views.values()) {
    if (v.pending !== null && v.pending.side === 'buy') s += v.pending.amount;
  }
  return s;
}

/** Return over the last n closes, in basis points, or null without n+1 closes. */
function retBp(closes: bigint[], n: number): number | null {
  if (closes.length <= n) return null;
  const now = closes[closes.length - 1]!;
  const then = closes[closes.length - 1 - n]!;
  return Number((now * 10000n) / then - 10000n);
}

/**
 * The decision for one candle line. Settles this asset's pending order first
 * (it filled at this candle's open, or was rejected when this candle is later
 * than the very next step), then answers from the settled state.
 */
function decide(line: string): object {
  let c: { asset?: unknown; t?: unknown; open?: unknown; close?: unknown };
  try {
    c = JSON.parse(line);
  } catch {
    return HOLD;
  }
  if (c === null || typeof c !== 'object') return HOLD;
  const { asset, t, open, close } = c;
  if (
    typeof asset !== 'string' ||
    !Number.isSafeInteger(t) ||
    typeof open !== 'string' ||
    typeof close !== 'string' ||
    !/^[0-9]{1,20}$/.test(open) ||
    !/^[0-9]{1,20}$/.test(close)
  ) {
    return HOLD;
  }
  const tNum = t as number;
  if (lastT === null || tNum !== lastT) {
    stepNo += 1;
    lastT = tNum;
  }
  const v = view(asset as string);
  const o = BigInt(open);
  const k = BigInt(close);

  // Settle the order decided on this asset's previous line.
  if (v.pending !== null) {
    const p = v.pending;
    v.pending = null;
    if (tNum === p.t + STEP_MS) {
      if (p.side === 'buy') {
        const q = (afterFee(p.amount) * QTY_PER_UNIT) / o;
        if (q > 0n) {
          btc -= p.amount;
          v.qty += q;
        }
        // q == 0: rejected at the fill, takes no BTC.
      } else {
        const gross = value(p.amount, o);
        btc += afterFee(gross);
        v.qty -= p.amount;
      }
    }
    // t > p.t + STEP_MS: no candle at the next step, rejected, nothing changes.
  }

  v.closes.push(k);
  v.latest = k;

  const rs = retBp(v.closes, SHORT_WIN);
  const rl = retBp(v.closes, LONG_WIN);
  if (rs === null) return HOLD;

  if (v.qty === 0n && v.pending === null) {
    // Flat: consider entering.
    if (stepNo >= TOTAL_STEPS - NO_BUY_LAST_STEPS) return HOLD;
    if (stepNo - v.lastExitStep < COOLDOWN_STEPS) return HOLD;
    if (rs < ENTER_SHORT_BP) return HOLD;
    if (rl === null || rl < ENTER_LONG_BP) return HOLD;
    const e = totalHoldings();
    let pct = BUY_PCT;
    let spend = (e * BigInt(pct)) / 100n;
    const avail = btc - waitingBuySpend();
    if (spend > avail) {
      pct = Number((avail * 100n) / e);
      if (pct < 20) return HOLD;
      spend = (e * BigInt(pct)) / 100n;
    }
    v.pending = { side: 'buy', amount: spend, t: tNum };
    v.entry = k;
    return { action: 'buy', pct };
  }

  if (v.qty > 0n && v.pending === null) {
    // Holding: exit on a sharp short-window reversal or a slow bleed.
    let sell = rs <= EXIT_SHORT_BP;
    if (!sell && v.entry !== null) {
      const fromEntry = Number((k * 10000n) / v.entry - 10000n);
      sell = fromEntry <= STOP_BP;
    }
    if (!sell) return HOLD;
    // Sell the whole position: want is all of total holdings, capped at the
    // position itself, so a shrunken position always closes in full.
    const want = totalHoldings();
    let qty = (want * QTY_PER_UNIT) / k;
    if (qty > v.qty) qty = v.qty;
    if (qty === 0n) return HOLD;
    v.pending = { side: 'sell', amount: qty, t: tNum };
    v.lastExitStep = stepNo;
    v.entry = null;
    return { action: 'sell', pct: 100 };
  }

  return HOLD;
}

async function* stdinLines(): AsyncGenerator<string> {
  let rest: Buffer = Buffer.alloc(0);
  for await (const chunk of process.stdin as AsyncIterable<Buffer>) {
    rest = rest.length === 0 ? chunk : Buffer.concat([rest, chunk]);
    for (let nl = rest.indexOf(0x0a); nl !== -1; nl = rest.indexOf(0x0a)) {
      yield rest.subarray(0, nl).toString('utf8');
      rest = rest.subarray(nl + 1);
    }
  }
  if (rest.length > 0) yield rest.toString('utf8');
}

for await (const line of stdinLines()) {
  // Wait for the pipe to take the answer before reading on: one line out per line in, in lockstep.
  if (!process.stdout.write(`${JSON.stringify(decide(line))}\n`)) {
    await new Promise<void>((resolve) => process.stdout.once('drain', resolve));
  }
}
