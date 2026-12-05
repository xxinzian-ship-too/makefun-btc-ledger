"""Round 2: slower trend variants + robustness on halves and reversed window."""
from backtest import *
from sweep import trend_bot, reversed_steps


def half_steps(steps, first=True):
    return steps[:144] if first else steps[144:]


if __name__ == "__main__":
    steps = load_steps()
    rev = reversed_steps(steps)
    first, second = half_steps(steps, True), half_steps(steps, False)

    cands = []
    for s_win in (8, 16, 32):
        for s_entry in (30, 60, 100):
            for l_win in (32, 48, 96):
                for l_entry in (0, 100):
                    for s_exit in (60, 100, 200):
                        for stop_bp in (None, 300):
                            for size in (30, 40, 50):
                                for eln in (True, False):
                                    kw = dict(s_win=s_win, s_entry=s_entry, l_win=l_win,
                                              l_entry=l_entry, s_exit=s_exit, stop_bp=stop_bp,
                                              size=size, exit_on_long_neg=eln)
                                    r = run_bot(trend_bot(**kw), steps)
                                    cands.append((r["score_btc"], kw, r))
    cands.sort(key=lambda x: x[0], reverse=True)
    print("top 12 on full practice window, with half/reversed robustness:")
    for score, kw, r in cands[:12]:
        rf = run_bot(trend_bot(**kw), first)
        rs = run_bot(trend_bot(**kw), second)
        rr = run_bot(trend_bot(**kw), rev)
        print("full %.4f (final %.4f dd %.2f%% tr %d) | 1st-half %.4f | 2nd-half %.4f | reversed %.4f | %s"
              % (score, r["final_btc"], r["drawdown_ppm"] / 1e4, r["trades"],
                 rf["score_btc"], rs["score_btc"], rr["score_btc"], kw))
    print("\nbuy-and-hold 33% reference: full 1.0544 | reversed:", end=" ")
    print(run_bot(__import__("backtest").buy_hold_all(33), rev)["score_btc"])
