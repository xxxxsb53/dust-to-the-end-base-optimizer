# -*- coding: utf-8 -*-
"""v8 求解器 B2：迭代局部搜索 + 矿脉/仓库互换扰动（贪心 + 随机扰动）
比退火更适合这类"离散格子 + 邻接加成"的拼图：每次只改一格，只在严格变好时保留。
用法：python3 solve_v8.py <init_grid.txt> <seconds> <seed> <outprefix>
"""
import sys, json, random, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, \
    CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8

init, seconds, seed, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
TYPES = [IRON, POW, LIV, REST, WH, WORK, DORM, EMPTY]          # 可移动类型
FIXED = (BASE, VEIN, TRADE, CTRL, REP, MED, GUARD)
SWAPPABLE = (BASE, VEIN, TRADE, CTRL, REP, MED, GUARD, IRON, POW, LIV, REST, WH, DORM, EMPTY)
g = [list(row) for row in open(init).read().split()]


def fit(grid):
    p, v, _ = score8(grid, True)
    return p - v


def free_cells(grid):
    return [(r, c) for r in range(R) for c in range(C) if grid[r][c] not in FIXED]


def greedy(grid):
    """陡峭上升：反复找收益最大的一格改型，直到无改进"""
    cur = fit(grid)
    cells = free_cells(grid)
    while True:
        best, bmove = 1e-6, None
        for (r, c) in cells:
            old = grid[r][c]
            for t in TYPES:
                if t == old:
                    continue
                grid[r][c] = t
                val = fit(grid)
                if val - cur > best:
                    best, bmove = val - cur, (r, c, t)
            grid[r][c] = old
        if bmove is None:
            return cur
        r, c, t = bmove
        grid[r][c] = t
        cur = fit(grid)


random.seed(seed)
best_g = [row[:] for row in g]
best = greedy(g)
t0 = time.time()
it = 0
while time.time() - t0 < seconds:
    it += 1
    # 扰动：随机改 2–5 格
    g = [row[:] for row in best_g]
    for _ in range(random.randint(2, 4)):
        cells = free_cells(g)
        r, c = random.choice(cells)
        g[r][c] = random.choice(TYPES)
    for _ in range(random.randint(1, 3)):        # 互换扰动：把矿脉挪到铁房堆里、仓库挪到住宅堆里
        a = [p for p in [(r, c) for r in range(R) for c in range(C)] if g[p[0]][p[1]] in SWAPPABLE]
        (r1, c1), (r2, c2) = random.choice(a), random.choice(a)
        g[r1][c1], g[r2][c2] = g[r2][c2], g[r1][c1]
    val = greedy(g)
    if val > best:
        best = val
        best_g = [row[:] for row in g]
        print(f"  + iter{it} -> {best:,.1f}", flush=True)

p, v, d = score8(best_g, True)
open(out + ".txt", "w").write("\n".join("".join(r) for r in best_g) + "\n")
json.dump({"viol": v, "prod": p, "detail": d, "iters": it}, open(out + ".json", "w"),
          ensure_ascii=False, indent=1)
print(f"[{out}] iters={it} viol={v:.0f} prod={p:,.1f} 铁={d['iron']} 电={d['elec']} "
      f"幸={d['hap']} 补给={d['sup']}/{d['sup_need']} 载重={d['carry']:.0f} "
      f"人口={d['pop']}(需{d['need']}) 仓={d['wh']} 起={d['rest']} 居={d['liv']} 棚={d['work']}")
