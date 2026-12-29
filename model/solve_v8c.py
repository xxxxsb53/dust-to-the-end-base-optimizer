# -*- coding: utf-8 -*-
"""v8 求解器 C：定向搬迁 + 贪心修复
定向搬迁 = 把"矿脉"挪到四面都是铁房的位置、把"仓库"挪到四面都是住宅的位置，
这类一次要动好几格的结构性改进是单格贪心做不到的。
用法：python3 solve_v8c.py <init.txt> <seconds> <outprefix>
"""
import sys, json, random, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, \
    CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8

init, seconds, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
TYPES = [IRON, POW, LIV, REST, WH, WORK, DORM, EMPTY]
FIXED = (BASE, VEIN, TRADE, CTRL, REP, MED, GUARD)
HOMES = (LIV, WORK, DORM)
g = [list(row) for row in open(init).read().split()]


def fit(grid):
    p, v, _ = score8(grid, True)
    return p - v


def nb4(r, c):
    out = []
    if r > 0: out.append((r - 1, c))
    if r < R - 1: out.append((r + 1, c))
    if c > 0: out.append((r, c - 1))
    if c < C - 1: out.append((r, c + 1))
    return out


def free_cells(grid):
    return [(r, c) for r in range(R) for c in range(C) if grid[r][c] not in FIXED]


def greedy(grid, limit=None):
    cells = free_cells(grid) if limit is None else limit
    cur = fit(grid)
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


def relocate(grid, src_type, want_neighbors):
    """把 src_type 的每一格试搬到任意位置，只保留严格变好的搬法"""
    cur = fit(grid)
    improved = False
    spots = [(r, c) for r in range(R) for c in range(C) if grid[r][c] == src_type]
    for (r0, c0) in spots:
        bestv, bmove = cur + 1e-6, None
        for (r, c) in [(r, c) for r in range(R) for c in range(C)]:
            if (r, c) == (r0, c0) or grid[r][c] in (BASE, src_type):
                continue
            gain_now = sum(1 for x, y in nb4(r0, c0) if grid[x][y] in want_neighbors)
            gain_new = sum(1 for x, y in nb4(r, c) if grid[x][y] in want_neighbors)
            if gain_new <= gain_now:
                continue
            other = grid[r][c]
            grid[r0][c0], grid[r][c] = other, src_type
            val = fit(grid)
            if val > bestv:
                bestv, bmove = val, (r, c)
            grid[r][c], grid[r0][c0] = other, src_type     # 还原
        if bmove:
            r, c = bmove
            other = grid[r][c]
            grid[r0][c0], grid[r][c] = other, src_type
            cur = bestv
            improved = True
    return cur, improved


best_g = [row[:] for row in g]
best = greedy(g)
print(f"起 {best:,.1f}", flush=True)
t0 = time.time()
cycle = 0
while time.time() - t0 < seconds:
    cycle += 1
    v1, a = relocate(best_g, VEIN, (IRON,))          # 矿脉塞进铁房堆
    v2, b = relocate(best_g, WH, HOMES)              # 仓库塞进住宅堆
    if v1 > best or v2 > best:
        best = greedy(best_g)
        print(f"  cycle{cycle} 定向 -> {best:,.1f}", flush=True)
    else:
        # 卡住：扰动后重来
        g2 = [row[:] for row in best_g]
        for _ in range(random.randint(4, 8)):
            cells = [(r, c) for r in range(R) for c in range(C) if g2[r][c] not in (BASE,)]
            (r1, c1), (r2, c2) = random.choice(cells), random.choice(cells)
            g2[r1][c1], g2[r2][c2] = g2[r2][c2], g2[r1][c1]
        val = greedy(g2)
        if val > best:
            best, best_g = val, [row[:] for row in g2]
            print(f"  cycle{cycle} 扰动 -> {best:,.1f}", flush=True)

p, v, d = score8(best_g, True)
open(out + ".txt", "w").write("\n".join("".join(r) for r in best_g) + "\n")
json.dump({"viol": v, "prod": p, "detail": d, "cycle": cycle}, open(out + ".json", "w"),
          ensure_ascii=False, indent=1)
print(f"[{out}] viol={v:.0f} prod={p:,.1f} 铁={d['iron']} 电={d['elec']} 幸={d['hap']} "
      f"补给={d['sup']}/{d['sup_need']} 载重={d['carry']:.0f} 人口={d['pop']}(需{d['need']}) "
      f"仓={d['wh']} 起={d['rest']} 居={d['liv']} 棚={d['work']}")
