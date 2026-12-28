# -*- coding: utf-8 -*-
"""25 铁房配比是否可行：从 v4 解改配比后长退火，检验 hap=100 与电/补给/容量能否同时满足"""
import random
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE
from base_model8 import J, N_X, score4, viol4, fit4, anneal4, cnt

def load(p="v4_grid.txt"):
    return [list(x) for x in open(p, encoding="utf-8").read().strip().split("\n")]

def show(g):
    for row in g:
        print("".join(row))

def retarget(g, want, avoid=()):
    """把当前构成改成 want：多退少补，只动非固定格（优先从 avoid 里的类型拿）"""
    g = [row[:] for row in g]
    cur = {}
    for row in g:
        for ch in row:
            cur[ch] = cur.get(ch, 0) + 1
    for t, n in want.items():
        need = n - cur.get(t, 0)
        if need > 0:
            pool = [ch for ch in (WH, REST, POW, DORM, LIV) if cur.get(ch, 0) > 1]
            for _ in range(need):
                done = False
                for ch in pool:
                    for r in range(R):
                        for c in range(C):
                            if g[r][c] == ch and cur[ch] > 0:
                                g[r][c] = t; cur[ch] -= 1; cur[t] = cur.get(t, 0) + 1; done = True; break
                        if done: break
                    if done: break
        elif need < 0:
            k = 0
            for r in range(R):
                for c in range(C):
                    if k >= -need: break
                    if g[r][c] == t:
                        g[r][c] = REST; k += 1
    return g

def check(g, tag):
    d = score4(g, True)
    v = viol4(g)
    print("  %s: 月产 %.0f | 罚 %.1f | 铁%d 电%d 宿%d 餐%d 仓%d 起居%d | hap %d 电余%+.0f 补给%d/%d 容量%d"
          % (tag, d["prod"], v, d["iron"], d["pow"], d["dorm"], d["rest"], d["wh"], d["liv"],
             d["hap"], d["elec"], d["sup"], d["sup_need"], d["carry"]))
    return d, v

if __name__ == "__main__":
    g0 = load()
    d0, _ = check(g0, "v4 起点")
    plans = [
        ("T25 D26 R32 W9 E42", {IRON: 25, DORM: 26, REST: 32, WH: 9, POW: 42, LIV: 0}),
        ("T25 D26 R33 W9 E41", {IRON: 25, DORM: 26, REST: 33, WH: 9, POW: 41, LIV: 0}),
        ("T25 D26 R34 W9 E40", {IRON: 25, DORM: 26, REST: 34, WH: 9, POW: 40, LIV: 0}),
    ]
    best = (score4(g0), g0)
    for name, want in plans:
        g = retarget(g0, want)
        check(g, name + " 改配比")
        for seed in (2, 5):
            (v, gg), it = anneal4(g, seconds=55, seed=seed, T0=160.0)
            d, viol = check(gg, "%s seed%d（%d 动作）" % (name, seed, it))
            if viol < 1 and score4(gg) > best[0]:
                best = (score4(gg), gg)
    d, _ = check(best[1], "候选最好")
    print("最优 月产 %.0f" % best[0])
    show(best[1])
    open("v4b_grid.txt", "w", encoding="utf-8").write("\n".join("".join(r) for r in best[1]))

