# -*- coding: utf-8 -*-
"""v8 求解器 D：配比层大邻域搜索 + 计数守恒换位退火
产量 = raw × hap/100，载重是硬顶，房型配比决定上限；单格贪心改不了配比，
所以在外层对配比做 ±k 宏移动，内层用换位退火重新排布。
用法：python3 solve_v8d.py <init.txt> <seconds> <seed> <outprefix>
"""
import sys, json, random, math, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8

init, seconds, seed, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
random.seed(seed)
LOCK = (BASE,)
FIXTYPES = (TRADE, CTRL, REP, MED, GUARD)
g0 = [list(r) for r in open(init).read().split()]


def fit(g):
    p, v, _ = score8(g, True)
    return p - v


def movable(g, r, c):
    return g[r][c] not in LOCK and g[r][c] not in FIXTYPES


def cells(g):
    return [(r, c) for r in range(R) for c in range(C) if movable(g, r, c)]


def swap_anneal(g_in, secs, T0=60.0):
    g = [row[:] for row in g_in]
    cs = cells(g)
    cur = fit(g)
    best = (cur, [row[:] for row in g])
    t0 = time.time()
    while time.time() - t0 < secs:
        T = max(0.3, T0 * (1 - (time.time() - t0) / secs))
        (r1, c1), (r2, c2) = random.choice(cs), random.choice(cs)
        if (r1, c1) == (r2, c2):
            continue
        a, b = g[r1][c1], g[r2][c2]
        if a == b:
            continue
        g[r1][c1], g[r2][c2] = b, a
        val = fit(g)
        if val >= cur or random.random() < math.exp((val - cur) / T):
            cur = val
            if val > best[0]:
                best = (val, [row[:] for row in g])
        else:
            g[r1][c1], g[r2][c2] = a, b
    return best


best_g = swap_anneal(g0, 30)
print(f"起 {best_g[0]:,.1f}", flush=True)
t0 = time.time()
it = 0
TYPES_ALL = [IRON, POW, LIV, REST, WH, WORK, DORM, EMPTY, VEIN]
while time.time() - t0 < seconds:
    it += 1
    g = [row[:] for row in best_g[1]]
    k = random.choice([1, 1, 2, 2, 3, 4])
    a, b = random.sample(TYPES_ALL, 2)
    src = [(r, c) for r in range(R) for c in range(C) if g[r][c] == a]
    dst = [(r, c) for r in range(R) for c in range(C) if g[r][c] == b and movable(g, r, c)]
    if not src or len(dst) < k:
        continue
    for (r, c) in random.sample(dst, k):
        g[r][c] = a
    keep = k
    for (r, c) in random.sample(src, min(k, len(src))):
        if keep <= 0:
            break
        if g[r][c] == a:
            g[r][c] = b
            keep -= 1
    val, gg = swap_anneal(g, 12)
    if val > best_g[0] + 1e-6:
        best_g = (val, gg)
        p, v, d = score8(gg, True)
        print(f"  it{it} 改配比 -> {val:,.1f} 铁={d['iron']} 仓={d['wh']} 居={d['liv']} "
              f"起={d['rest']} 幸={d['hap']} 载={d['carry']:.0f}", flush=True)

p, v, d = score8(best_g[1], True)
open(out + ".txt", "w").write("\n".join("".join(r) for r in best_g[1]) + "\n")
json.dump({"viol": v, "prod": p, "detail": d, "it": it}, open(out + ".json", "w"),
          ensure_ascii=False, indent=1)
print(f"[{out}] viol={v:.0f} prod={p:,.1f} 铁={d['iron']} 电={d['elec']} 幸={d['hap']} "
      f"补给={d['sup']}/{d['sup_need']} 载重={d['carry']:.0f} 人口={d['pop']}(需{d['need']}) "
      f"仓={d['wh']} 起={d['rest']} 居={d['liv']} 棚={d['work']}")
