# -*- coding: utf-8 -*-
"""成套配比实验：净改动一组房型数量（总数守恒），再用换位退火重排，看产量能不能上去"""
import sys, random, math, time
from base_model import R, C, EMPTY, IRON, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE, VEIN, BASE
from base_model10 import GUARD, WORK
from model_v8 import score8

init, secs, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
FIXTYPES = (TRADE, CTRL, REP, MED, GUARD)
LOCK = (BASE,)


def fit(x):
    p, v, _ = score8(x, True)
    return p - v


def anneal(g_in, secs, T0=50.0, seed=0):
    random.seed(seed)
    g = [row[:] for row in g_in]
    cs = [(r, c) for r in range(R) for c in range(C) if g[r][c] not in LOCK and g[r][c] not in FIXTYPES]
    cur = fit(g)
    best = (cur, [row[:] for row in g])
    t0 = time.time()
    while time.time() - t0 < secs:
        T = max(0.2, T0 * (1 - (time.time() - t0) / secs))
        (r1, c1), (r2, c2) = random.choice(cs), random.choice(cs)
        a, b = g[r1][c1], g[r2][c2]
        if a == b:
            continue
        g[r1][c1], g[r2][c2] = b, a
        v = fit(g)
        if v >= cur or random.random() < math.exp((v - cur) / T):
            cur = v
            if v > best[0]:
                best = (v, [row[:] for row in g])
        else:
            g[r1][c1], g[r2][c2] = a, b
    return best


g0 = [list(r) for r in open(init).read().split()]
p, v, d = score8(g0, True)
print("起点", round(p), {k: d[k] for k in ('iron', 'wh', 'liv', 'rest', 'pow')}, flush=True)

# 每组 = [(房型, 减几间), ...] + [(房型, 加几间), ...]，总数守恒
NETS = [
    ("+1铁(+1电,−1居,−1餐)", [(LIV, 1), (REST, 1)], [(IRON, 1), (POW, 1)]),
    ("+1铁(+1电,−1居,−1仓)", [(LIV, 1), (WH, 1)], [(IRON, 1), (POW, 1)]),
    ("+1铁(+1电,−1餐,−1仓)", [(REST, 1), (WH, 1)], [(IRON, 1), (POW, 1)]),
    ("+2铁(+2电,−2居,−1餐,−1仓)", [(LIV, 2), (REST, 1), (WH, 1)], [(IRON, 2), (POW, 2)]),
    ("−2餐 +1仓 +1居", [(REST, 2)], [(WH, 1), (LIV, 1)]),
]
res = []
for i, (name, dec, inc) in enumerate(NETS):
    g = [row[:] for row in g0]
    rnd = random.Random(200 + i)
    for t, k in dec:
        for _ in range(k):
            cells = [(r, c) for r in range(R) for c in range(C) if g[r][c] == t]
            if not cells:
                break
            r, c = rnd.choice(cells)
            g[r][c] = EMPTY
    for t, k in inc:
        for _ in range(k):
            empt = [(r, c) for r in range(R) for c in range(C) if g[r][c] == EMPTY]
            if not empt:
                break
            r, c = rnd.choice(empt)
            g[r][c] = t
    best = anneal(g, secs, 50.0, i)
    p2, v2, d2 = score8(best[1], True)
    print(f"  {name}: {best[0]:,.0f} (prod {p2:,.0f} viol {v2:.0f}) 铁={d2['iron']} 仓={d2['wh']} "
          f"居={d2['liv']} 起={d2['rest']} 幸={d2['hap']} 载={d2['carry']:.0f}", flush=True)
    res.append((best[0], best[1]))

bv, bg = max(res, key=lambda x: x[0])
open(out + ".txt", "w").write("\n".join("".join(r) for r in bg) + "\n")
p, v, d = score8(bg, True)
print(f"最佳 {bv:,.1f} prod={p:,.0f} viol={v:.0f}")
