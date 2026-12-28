# -*- coding: utf-8 -*-
"""跑 v3（含块移动）：从 28 间铁房的构造解出发做块级搜索，并复核所有约束。"""
import random, math
from base_model import (R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH,
                        CTRL, REP, MED, TRADE, score, penalty, nb)
from base_model6 import build, rand_veins
from base_model7 import anneal_search, polish, counts

PVS = [(3, 9), (4, 7), (6, 1), (8, 4), (9, 2), (10, 9)]

def verify(g, tag=""):
    d = score(g, True)
    tiles = sum(1 for row in g for ch in row if ch != EMPTY)
    c = counts(g)
    checks = [
        ("12x13 内", len(g) == R and all(len(r) == C for r in g)),
        ("格数<=156", tiles <= 156),
        ("电力>=0", d["elec"] >= 0),
        ("补给够", d["sup"] >= d["sup_need"]),
        ("人口够需工", d["pop"] >= 5 * d["iron"] + d["staff"]),
        ("幸福=100", d["hap"] == 100),
        ("容量>=月产", d["carry"] >= d["prod"]),
        ("基地1", c.get(BASE, 0) == 1),
        ("矿脉6", c.get(VEIN, 0) == 6),
        ("控制1", c.get(CTRL, 0) == 1),
        ("维修1", c.get(REP, 0) == 1),
        ("医务1", c.get(MED, 0) == 1),
        ("交易所<=5", c.get(TRADE, 0) <= 5),
    ]
    ok = all(x[1] for x in checks)
    print("== %s 月产 %.0f 件 | 货值 %.0f | %s" % (tag, d["prod"], d["prod"] * 87, "全部约束通过" if ok else "有违规"))
    bad = [n for n, f in checks if not f]
    if bad:
        print("  违规:", bad)
    return d, ok

if __name__ == "__main__":
    random.seed(11)
    best = None
    for _ in range(400):
        pvs = rand_veins()
        if not pvs:
            continue
        for dorm in (27, 28):
            for rest in (37, 38, 39, 40):
                for powr in (42, 43, 44, 45):
                    for wh in (8, 9):
                        if 28 + dorm + rest + powr + wh + 11 > 156:
                            continue
                        g = build(pvs, 28, powr, rest, wh, dorm)
                        if not g or penalty(g) >= 1:
                            continue
                        s = score(g)
                        if best is None or s > best[0]:
                            best = (s, g, pvs, (dorm, rest, powr, wh))
    print("构造最好 %.0f 件，配比 宿%d 餐%d 电%d 仓%d" % (best[0], *best[3]))
    d0, ok0 = verify(best[1], "构造解")
    for row in best[1]:
        print("".join(row))

    for seed in (1, 2, 3):
        (v, g), it = anneal_search(best[1], seconds=45, seed=seed)
        g = polish(g)
        d, ok = verify(g, "块搜索 seed%d (%d 次动作)" % (seed, it))
        if best[0] < score(g):
            best = (score(g), g, PVS, None)

    d, ok = verify(best[1], "最终")
    print("构成：", {k: v for k, v in counts(best[1]).items() if k != EMPTY})
    print("格数", sum(1 for row in best[1] for ch in row if ch != EMPTY),
          "| 电余 %.0f | 补给 %d/%d | 人口 %d/需工 %d | 容量 %.0f" %
          (d["elec"], d["sup"], d["sup_need"], d["pop"], 5 * d["iron"], d["carry"]))
    print("格均 %.1f 件/格" % (d["prod"] / sum(1 for row in best[1] for ch in row if ch != EMPTY)))
    for row in best[1]:
        print("".join(row))
