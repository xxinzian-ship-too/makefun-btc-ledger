"""Parameter sweep for the trend strategy, plus robustness checks."""
from backtest import *

STEP_MS = 15 * 60_000


def trend_bot(s_win=8, s_entry=60, l_win=32, l_entry=0,
              s_exit=60, stop_bp=None, tp_bp=None, trail_bp=None,
              size=30, size_scale=False, no_buy_last=8, exit_on_long_neg=True):
    """Per-asset binary trend bot. All returns in basis points, integer math."""
    hist = {}      # asset -> list of closes (BigInt)
    held = {}      # asset -> bool
    entry = {}     # asset -> entry close
    peak = {}      # asset -> peak close since entry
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
        is_held = held.get(a, False)
        step_no = len(step_seen) - 1  # steps are processed in order; distinct t count
        rs = ret_bp(closes, s_win)
        rl = ret_bp(closes, l_win)
        if rs is None:
            return {"action": "hold"}
        if not is_held:
            if step_no >= 288 - no_buy_last:
                return {"action": "hold"}
            if rs >= s_entry and (rl is None or rl >= l_entry):
                pct = size
                if size_scale:
                    pct = 20 if rs < 100 else (30 if rs < 200 else 40)
                held[a] = True
                entry[a] = cd["c"]
                peak[a] = cd["c"]
                return {"action": "buy", "pct": pct}
            return {"action": "hold"}
        # held: update peak, check exits
        if cd["c"] > peak[a]:
            peak[a] = cd["c"]
        if rs <= -s_exit:
            held[a] = False
            return {"action": "sell", "pct": 100}
        if exit_on_long_neg and rl is not None and rl < 0:
            held[a] = False
            return {"action": "sell", "pct": 100}
        if stop_bp is not None and (cd["c"] * 10000) // entry[a] - 10000 <= -stop_bp:
            held[a] = False
            return {"action": "sell", "pct": 100}
        if tp_bp is not None and (cd["c"] * 10000) // entry[a] - 10000 >= tp_bp:
            held[a] = False
            return {"action": "sell", "pct": 100}
        if trail_bp is not None and (cd["c"] * 10000) // peak[a] - 10000 <= -trail_bp:
            held[a] = False
            return {"action": "sell", "pct": 100}
        return {"action": "hold"}

    return decide


def reversed_steps(steps):
    """Same candles in reverse chronological order, re-timed to increasing t."""
    rev = []
    t0 = steps[0][0]["t"]
    flat = list(reversed(steps))
    for k, step in enumerate(flat):
        rev.append([{**cd, "t": t0 + k * STEP_MS} for cd in step])
    return rev


if __name__ == "__main__":
    steps = load_steps()
    results = []
    for s_win in (4, 8, 12, 16):
        for s_entry in (30, 60, 100, 150):
            for l_win in (24, 32, 48):
                for s_exit in (30, 60, 100):
                    for stop_bp in (None, 200, 300):
                        for size in (20, 30, 40):
                            r = run_bot(trend_bot(s_win=s_win, s_entry=s_entry,
                                                  l_win=l_win, s_exit=s_exit,
                                                  stop_bp=stop_bp, size=size), steps)
                            results.append((r["score_btc"], r["final_btc"],
                                            r["drawdown_ppm"] / 1e6, r["trades"],
                                            (s_win, s_entry, l_win, s_exit, stop_bp, size)))
    results.sort(key=lambda r: r[0], reverse=True)
    print("top 15 by score:")
    for r in results[:15]:
        print("score %.4f final %.4f dd %.2f%% trades %d params s_win=%d s_entry=%d l_win=%d s_exit=%d stop=%s size=%d"
              % (r[0], r[1], r[2] * 100, r[3], *r[4][:4], r[4][4], r[4][5]))
    print("\nbottom 3:")
    for r in results[-3:]:
        print("score %.4f final %.4f dd %.2f%% trades %d params %s" % (r[0], r[1], r[2] * 100, r[3], r[4]))
