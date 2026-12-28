# -*- coding: utf-8 -*-
"""v4 求解：从 v3 最优解出发，先贪心塞进 5 交易所 + 禁闭室，再做块/互换退火，最后复核全部约束。"""
import random, math
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE
from base_model8 import (J, N_X, score4, viol4, fit4, anneal4, cnt, J_SAFE)

V3 = """TTTTTTTCNDDD
TVTRRRRDDRDD
MTRDDDDDRTRD
DRTRDDDRTVTR
RTVTRDRTVTRD
DRTRDDDRTRDD
DDRDWBWWRWWW
WWXWREERTREE
EEERTRRTVTRE
EERTVTRRTREE
EEERTREEREEE
EEEEREEEEEEE
EEEEEEEEEEEE"""

def parse(s):
    g = [list(x) for x in s.strip().split("\n")]
    assert len(g) == R and all(len(r) == C for r in g), (len(g), [len(r) for r in g])
    return g

def show(g):
    for row in g:
        print("".join(row))

def greedy_insert(g):
    """贪心：把票号不足的交易所/禁闭室塞进代价最小的格"""
    g = [row[:] for row in g]
    cand_order = [WH, REST, POW, DORM, LIV]
    for _ in range(60):
        d = score4(g, True)
        need_x = N_X - d["trade"]
        if need_x <= 0 and d["safety"] >= 100:
            break
        best = None
        for r in range(R):
            for c in range(C):
                if g[r][c] in (BASE, VEIN, CTRL, REP, MED):
                    continue
                for t in ([TRADE] if need_x > 0 else []) + ([J] if d["safety"] < 100 else []):
                    if g[r][c] == t:
                        continue
                    old = g[r][c]
                    g[r][c] = t
                    v = fit4(g)
                    g[r][c] = old
                    if best is None or v > best[0]:
                        best = (v, r, c, t)
        if best is None:
            break
        _, r, c, t = best
        g[r][c] = t
    return g

def verify(g, tag=""):
    d = score4(g, True)
    v = viol4(g)
    tiles = sum(1 for row in g for ch in row if ch != EMPTY)
    checks = [
        ("16x13 内且 12 列", len(g) == R and all(len(r) == C for r in g)),
        ("格数=156", tiles == 156),
        ("电力>=0", d["elec"] >= 0),
        ("补给够", d["sup"] >= d["sup_need"]),
        ("人口够需工", d["pop"] >= 5*d["iron"] + d["staff"]),
        ("幸福=100", d["hap"] == 100),
        ("容量>=月产", d["carry"] >= d["prod"]),
        ("安全>=100", d["safety"] >= 100),
        ("基地1 矿脉6", cnt(g, BASE) == 1 and cnt(g, VEIN) == 6),
        ("控制/维修/医务各1", cnt(g, CTRL) == 1 and cnt(g, REP) == 1 and cnt(g, MED) == 1),
        ("交易所=5", cnt(g, TRADE) == N_X),
    ]
    ok = all(x[1] for x in checks) and v < 1
    print("== %s | 月产 %.0f 件 | 罚 %.1f | %s" % (tag, d["prod"], v, "全约束通过" if ok else "有违规"))
    if not ok:
        print("   未通过:", [n for n, f in checks if not f])
    return d, ok

if __name__ == "__main__":
    g0 = parse(V3)
    d0, _ = verify(g0, "v3 基线（1 交易所 0 禁闭室）")
    print("   安全 %d（基地100 − 交易所5）" % d0["safety"])

    g = greedy_insert(g0)
    d, _ = verify(g, "贪心插入后")
    print("   构成：", {k: v for k, v in {"铁": d["iron"], "电": d["pow"], "宿": d["dorm"],
                                       "餐": d["rest"], "仓": d["wh"], "交易": d["trade"],
                                       "禁闭": d["jail"], "起居": d["liv"]}.items()})

    best = (score4(g), g)
    for seed in (1, 2, 3):
        (v, gg), it = anneal4(g, seconds=110, seed=seed)
        dd, ok = verify(gg, "退火 seed%d（%d 次动作）" % (seed, it))
        if ok and score4(gg) > best[0]:
            best = (score4(gg), gg)

    d, ok = verify(best[1], "最终解")
    print("构成：铁%d 电%d 宿%d 餐%d 仓%d 起居%d 交易%d 禁闭%d | 共 %d 格" %
          (d["iron"], d["pow"], d["dorm"], d["rest"], d["wh"], d["liv"],
           d["trade"], d["jail"], 156))
    print("电 供%d 余%+d | 补给 %d/%d | 人口 %d（需工 %d + 职员 %d）| 幸福 %d | 安全 %d | 容量 %d" %
          (5+6*d["pow"], d["elec"], d["sup"], d["sup_need"], d["pop"],
           5*d["iron"], d["staff"], d["hap"], d["safety"], d["carry"]))
    print("月产 %.0f 件 | 货值 %.0f | 格均 %.1f" % (d["prod"], d["prod"]*87, d["prod"]/156))
    show(best[1])
    with open("v4_grid.txt", "w", encoding="utf-8") as f:
        f.write("\n".join("".join(r) for r in best[1]))

