# -*- coding: utf-8 -*-
"""v8 优化器：只最大化产量，约束取等号边界。
策略：
  1) 固定房（交易所5/控制2/维修/医务/警卫/基地）对产量无邻接贡献 → 打包塞进角落，
     把 139 格自由区最大化；
  2) 6 条矿脉按"能贴最多铁房"的位置撒在空区内部；
  3) 退火：交换 / 单格改型 / 块平移 / 插铁房自动配平 四类邻域；
  4) 多 seed 取最优。
用法：python3 run_v8.py <seconds> <seed> <outprefix>
"""
import sys, json, time, random, math
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, \
    CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8, fit8

seconds, seed, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
MOVABLE = [IRON, POW, LIV, REST, DORM, WH, WORK]
FIXED = (BASE, VEIN, TRADE, CTRL, REP, MED, GUARD)


def make_seed():
    random.seed(seed)
    g = [[EMPTY] * C for _ in range(R)]
    # ① 固定房打包进左上角（无形邻接需求，占位即可）
    util = [TRADE] * 5 + [CTRL] * 2 + [REP, MED, GUARD]
    for i, ch in enumerate(util):
        g[0][i] = ch
    g[0][11] = BASE
    # ② 6 条矿脉撒在中部，彼此隔开一格，留出四面贴铁房
    veins = [(2, 2), (2, 6), (2, 10), (5, 4), (8, 2), (8, 9)]
    for r, c in veins:
        g[r][c] = VEIN
    free = [(r, c) for r in range(R) for c in range(C) if g[r][c] == EMPTY]
    random.shuffle(free)
    bag = [IRON] * 20 + [POW] * 32 + [LIV] * 20 + [REST] * 28 + [DORM] * 4 + [WH] * 10
    for (r, c), ch in zip(free, bag):
        g[r][c] = ch
    return g


def fixed_cells(g):
    return {(r, c) for r in range(R) for c in range(C) if g[r][c] in FIXED}


def _rect(h, w, r, c):
    if r + h > R or c + w > C:
        return None
    return [(r + i, c + j) for i in range(h) for j in range(w)]


def anneal(g0):
    g = [row[:] for row in g0]
    fx = fixed_cells(g)
    cur = fit8(g)
    best = (cur, [row[:] for row in g])
    t0, it = time.time(), 0
    while time.time() - t0 < seconds:
        it += 1
        T = max(0.6, 240.0 * (1 - (time.time() - t0) / seconds))
        p = random.random()
        undo = []
        if p < 0.42:                                    # 交换两格
            (r1, c1), (r2, c2) = ((random.randrange(R), random.randrange(C)) for _ in range(2))
            if (r1, c1) == (r2, c2) or (r1, c1) in fx or (r2, c2) in fx:
                continue
            a, b = g[r1][c1], g[r2][c2]
            if a == b:
                continue
            g[r1][c1], g[r2][c2] = b, a
            undo = [(r1, c1, a), (r2, c2, b)]
        elif p < 0.60:                                  # 单格改型
            r, c = random.randrange(R), random.randrange(C)
            if (r, c) in fx:
                continue
            old = g[r][c]
            new = random.choice(MOVABLE + [EMPTY])
            if new == old:
                continue
            g[r][c] = new
            undo = [(r, c, old)]
        elif p < 0.85:                                  # 块平移
            h, w = random.choice([(1, 2), (1, 3), (2, 2), (2, 3), (3, 2), (3, 3)])
            cells = _rect(h, w, random.randrange(R), random.randrange(C))
            if not cells or any(x in fx for x in cells):
                continue
            dr, dc = random.choice([(0, 1), (1, 0), (0, -1), (-1, 0)])
            dst = [(r + dr, c + dc) for r, c in cells]
            if any(not (0 <= r < R and 0 <= c < C) or (r, c) in fx for r, c in dst):
                continue
            block = [g[r][c] for r, c in cells]
            src = [(r, c, g[r][c]) for r, c in cells]
            dst_old = [(r, c, g[r][c]) for r, c in dst]
            for (r, c) in cells:
                g[r][c] = EMPTY
            for (r, c), ch in zip(dst, block):
                g[r][c] = ch
            undo = list(dst_old) + src
        else:                                           # 插铁房 + 自动配平
            r, c = random.randrange(R), random.randrange(C)
            if (r, c) in fx or g[r][c] != EMPTY:
                continue
            placed = [(r, c, EMPTY)]
            g[r][c] = IRON
            for _ in range(6):
                prod, v, d = score8(g, True)
                if d["elec"] < 6:
                    want = POW
                elif d["avail"] < d["need"]:
                    want = WORK
                elif d["sup"] < d["sup_need"]:
                    want = REST
                elif d["carry"] < prod:
                    want = WH
                else:
                    break
                empties = [(rr, cc) for rr in range(R) for cc in range(C)
                           if g[rr][cc] == EMPTY and (rr, cc) not in fx]
                if not empties:
                    break
                near = [(rr, cc) for rr, cc in empties
                        if any(g[x][y] in (IRON, want, POW, LIV, REST, WH, DORM, WORK)
                               for x, y in _nb(rr, cc))]
                spot = random.choice(near) if near else random.choice(empties)
                placed.append((spot[0], spot[1], EMPTY))
                g[spot[0]][spot[1]] = want
            undo = placed
        val = fit8(g)
        if val >= cur or random.random() < math.exp((val - cur) / T):
            cur = val
            if val > best[0]:
                best = (val, [row[:] for row in g])
        else:
            for rr, cc, t in undo:
                g[rr][cc] = t
    return best, it


def _nb(r, c):
    if r > 0: yield r - 1, c
    if r < R - 1: yield r + 1, c
    if c > 0: yield r, c - 1
    if c < C - 1: yield r, c + 1


best, it = anneal(make_seed())
val, g = best
prod, v, d = score8(g, True)
txt = "\n".join("".join(row) for row in g)
open(out + ".txt", "w").write(txt + "\n")
json.dump({"seed": seed, "iters": it, "viol": v, "prod": prod, "month_income": prod * 87,
           "detail": d, "grid": ["".join(r) for r in g]},
          open(out + ".json", "w"), ensure_ascii=False, indent=1)
print(f"[{out}] iters={it} viol={v:.0f} prod={prod:,.1f} 月收入={prod*87:,.0f}  "
      f"铁={d['iron']} 电={d['elec']} 幸={d['hap']} 补给={d['sup']}/{d['sup_need']} "
      f"载重={d['carry']:.0f} 人口={d['pop']}(需{d['need']}) 仓={d['wh']}")
