"""Offline backtester replicating make.fun btc-ledger/v1 LedgerEngine exactly
(all integer math, BigInt semantics via Python ints).

Usage: import backtest; run(bot_fn) -> score dict.
A bot_fn receives (step, candle) and returns a decision dict, and is called in
replay order. Bots keep their own state in closures.
"""
import gzip, json, os

KIT = os.path.expanduser(
    "~/workspace/makefun/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-kit")
PBTC = 10 ** 12
START = PBTC
FEE_BPS = 30
BPS = 10000
STEP_MS = 15 * 60_000
UNIVERSE = ["ETH", "SOL", "RAY"]


def load_steps():
    def load(a):
        out = []
        with gzip.open(f"{KIT}/dataset/candles/{a}.ndjson.gz", "rt") as f:
            for line in f:
                out.append(json.loads(line))
        return out
    btc = load("BTC")
    assets = {a: load(a) for a in UNIVERSE}
    steps = []
    for i in range(288):
        step = []
        for a in UNIVERSE:
            r, b = assets[a][i], btc[i]
            assert r["t"] == b["t"]
            o = (int(r["o"]) * PBTC) // int(b["o"])
            c = (int(r["c"]) * PBTC) // int(b["c"])
            h = max(o, c, (int(r["h"]) * PBTC) // int(b["l"]))
            l = min(o, c, (int(r["l"]) * PBTC) // int(b["h"]))
            step.append({"asset": a, "t": r["t"], "o": o, "h": h, "l": l, "c": c})
        steps.append(step)
    return steps


def value(q, p):
    return (q * p) // PBTC


def after_fee(x):
    return (x * (BPS - FEE_BPS)) // BPS


class Engine:
    def __init__(self, steps):
        self.steps = steps
        self.btc = START
        self.qty = {a: 0 for a in UNIVERSE}
        self.latest = {}
        self.curve = [START]
        self.trades = 0
        self.fees = 0
        self.pending = []  # (asset, side, amount, step)
        self.rejected = {}

    def equity(self):
        e = self.btc
        for a, q in self.qty.items():
            if q > 0:
                e += value(q, self.latest[a])
        return e

    def run(self, decide):
        last = len(self.steps) - 1
        for k, step in enumerate(self.steps):
            self._fill(k, step)
            for cd in step:
                self.latest[cd["asset"]] = cd["c"]
                self._decide_one(k, cd, decide(k, cd), k == last)
            self.curve.append(self.equity())
        for p in self.pending:
            self._rej(p[0], "after_end")
        self.pending = []
        for a in UNIVERSE:
            q = self.qty[a]
            if q == 0:
                continue
            gross = value(q, self.latest[a])
            b = after_fee(gross)
            self.btc += b
            self.fees += gross - b
            self.qty[a] = 0
        self.curve.append(self.btc)

    def _rej(self, asset, reason):
        self.rejected[reason] = self.rejected.get(reason, 0) + 1

    def _decide_one(self, k, cd, d, is_last):
        if not isinstance(d, dict) or d.get("action") not in ("hold", "buy", "sell"):
            self._rej(cd["asset"], "malformed")
            return
        if d["action"] == "hold":
            return
        pct = d.get("pct")
        if not isinstance(pct, int) or pct < 20 or pct > 100:
            self._rej(cd["asset"], "malformed")
            return
        if is_last:
            self._rej(cd["asset"], "after_end")
            return
        want = (self.equity() * pct) // 100
        if d["action"] == "buy":
            waiting = sum(p[2] for p in self.pending if p[1] == "buy")
            if want > self.btc - waiting:
                self._rej(cd["asset"], "insufficient_btc")
                return
            self.pending.append((cd["asset"], "buy", want, k))
            return
        selling = sum(p[2] for p in self.pending if p[1] == "sell" and p[0] == cd["asset"])
        left = self.qty[cd["asset"]] - selling
        if left <= 0:
            self._rej(cd["asset"], "no_position")
            return
        q = (want * PBTC) // cd["c"]
        if q == 0:
            self._rej(cd["asset"], "zero_qty")
            return
        self.pending.append((cd["asset"], "sell", min(q, left), k))

    def _fill(self, k, step):
        opens = {cd["asset"]: cd["o"] for cd in step}
        for p in self.pending:
            asset, side, amount, _ = p
            op = opens.get(asset)
            if op is None:
                self._rej(asset, "no_candle")
                continue
            if side == "buy":
                q = (after_fee(amount) * PBTC) // op
                if q == 0:
                    self._rej(asset, "zero_qty")
                    continue
                self.btc -= amount
                self.qty[asset] += q
                self.fees += amount - after_fee(amount)
            else:
                gross = value(amount, op)
                b = after_fee(gross)
                self.btc += b
                self.qty[asset] -= amount
                self.fees += gross - b
            self.trades += 1
        self.pending = []


def score_of(curve, trades):
    peak = curve[0]
    num, den = 1, 1
    for e in curve:
        if e > peak:
            peak = e
        if e * den < num * peak:
            num, den = e, peak
    final = curve[-1]
    return {
        "score": (final * num) // den,
        "final": final,
        "drawdown_ppm": ((den - num) * 1_000_000) // den,
        "trades": trades,
        "score_btc": ((final * num) // den) / PBTC,
        "final_btc": final / PBTC,
    }


def run_bot(decide, steps=None):
    steps = steps or load_steps()
    eng = Engine(steps)
    eng.run(decide)
    s = score_of(eng.curve, eng.trades)
    s["fees_btc"] = eng.fees / PBTC
    s["rejected"] = eng.rejected
    return s


def hold_bot(step, cd):
    return {"action": "hold"}


def buy_hold_all(pct_each=30):
    """Buy pct_each% of E in each asset at the first line, then hold."""
    bought = set()

    def decide(step, cd):
        if cd["asset"] not in bought:
            bought.add(cd["asset"])
            return {"action": "buy", "pct": pct_each}
        return {"action": "hold"}

    return decide


if __name__ == "__main__":
    steps = load_steps()
    print("hold      :", run_bot(hold_bot, steps))
    for pct in (20, 30, 33):
        print(f"buyhold{ pct}:", run_bot(buy_hold_all(pct), steps))
