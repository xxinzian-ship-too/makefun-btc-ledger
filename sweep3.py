"""Round 3: cooldown after exit + trailing stop + long-entry threshold."""
from backtest import *
from sweep import reversed_steps

STEP_MS = 15 * 60_000


def trend_bot3(s_win=8, s_entry=30, l_win=48, l_entry=0,
               s_exit=200, stop_bp=None, trail_bp=None,
               size=30, cooldown=0, no_buy_last=8):
    hist = {}
    held = {}
    entry = {}
    peak = {}
    last_exit_step = {}
    step_seen = set()

    def ret_bp(closes, n):
        if len(closes) <= n:
            return None
        now, then = closes[-1], closes[-1 - n]
        return (now * 10000) // then - 10000

    def decide(step, cd):
        a = cd["asset"]
        step_seen.add(cd["t"])
        closes = hist.setdefault(a, [])
        closes.append(cd["c"])
        step_no = len(step_seen) - 1
        rs = ret_bp(closes, s_win)
        rl = ret_bp(closes, l_win)
        if rs is None:
            return {"action": "hold"}
        if not held.get(a, False):
            if step_no >= 288 - no_buy_last:
                return {"action": "hold"}
            if step_no - last_exit_step.get(a, -10 ** 9) < cooldown:
                return {"action": "hold"}
            if rs >= s_entry and (rl is None or rl >= l_entry):
                held[a] = True
                entry[a] = cd["c"]
                peak[a] = cd["c"]
                return {"action": "buy", "pct": size}
            return {"action": "hold"}
        if cd["c"] > peak[a]:
            peak[a] = cd["c"]
        sell = False
        if rs <= -s_exit:
            sell = True
        if stop_bp is not None and (cd["c"] * 10000) // entry[a] - 10000 <= -stop_bp:
            sell = True
        if trail_bp is not None and (cd["c"] * 10000) // peak[a] - 10000 <= -trail_bp:
            sell = True
        if sell:
            held[a] = False
            last_exit_step[a] = step_no
            return {"action": "sell", "pct": 100}
        return {"action": "hold"}

    return decide


if __name__ == "__main__":
    steps = load_steps()
    rev = reversed_steps(steps)
    cands = []
    for s_entry in (30, 60, 100):
        for l_entry in (0, 50, 100, 200):
            for s_exit in (150, 200, 300):
                for trail_bp in (None, 150, 250):
                    for stop_bp in (None, 250):
                        for cooldown in (0, 8, 16):
                            for size in (30, 40):
                                kw = dict(s_entry=s_entry, l_entry=l_entry, s_exit=s_exit,
                                          trail_bp=trail_bp, stop_bp=stop_bp,
                                          cooldown=cooldown, size=size)
                                r = run_bot(trend_bot3(**kw), steps)
                                cands.append((r["score_btc"], kw, r))
    cands.sort(key=lambda x: x[0], reverse=True)
    print("top 12 (full | 1st | 2nd | reversed):")
    for score, kw, r in cands[:12]:
        rf = run_bot(trend_bot3(**kw), steps[:144])
        rs = run_bot(trend_bot3(**kw), steps[144:])
        rr = run_bot(trend_bot3(**kw), rev)
        print("full %.4f (fin %.4f dd %.2f%% tr %d) | 1st %.4f | 2nd %.4f | rev %.4f | %s"
              % (score, r["final_btc"], r["drawdown_ppm"] / 1e4, r["trades"],
                 rf["score_btc"], rs["score_btc"], rr["score_btc"], kw))
    print("\nbest reversed among top-40 full:")
    best_rev = sorted(cands[:40], key=lambda x: run_bot(trend_bot3(**x[1]), rev)["score_btc"], reverse=True)[:5]
    for score, kw, r in best_rev:
        rr = run_bot(trend_bot3(**kw), rev)
        print("full %.4f rev %.4f (fin %.4f dd %.2f%% tr %d) | %s"
              % (score, rr["score_btc"], rr["final_btc"], rr["drawdown_ppm"] / 1e4, rr["trades"], kw))
