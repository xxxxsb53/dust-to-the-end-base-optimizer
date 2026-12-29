# -*- coding: utf-8 -*-
"""v8 求解器 E：大邻域搜索（ruin & recreate）
做法：随机挖掉一块矩形窗口里的所有房，把窗口内格子随机排序后逐格贪心回填（多轮不同顺序取最好），
只在整个方案变好时接受。这种"局部重铺"能量一次调整十几格的相互邻接，是单格贪心和换位退火做不到的。
用法：python3 solve_v8e.py <init.txt> <seconds> <seed> <outprefix>
"""
import sys, json, random, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8

init, seconds, seed, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
random.seed(seed)
KEEP = (BASE,)                                  # 基地位置不动
FIXTYPES = (TRADE, CTRL, REP, MED, GUARD)       # 功能房位置不动
TYPES = [IRON, POW, LIV, REST, WH, DORM, WORK, EMPTY, VEIN]
g = [list(r) for r in open(init).read().split()]


def fit(x):
    p, v, _ = score8(x, True)
    return p - v


def soft(x):
    """回填时的平滑引导分：产量潜力 − 各项缺口（不乘 1e5，避免中途不可行时被罚分淹没）"""
    p, v, d = score8(x, True)
    gap = (max(0, -d["elec"]) + max(0, d["sup_need"] - d["sup"])
           + max(0, d["need"] - d["avail"]) + max(0, p - d["carry"]))
    return d["raw"] * max(d["hap"], 1) / 100.0 - gap


def recreate(g, cells, tries=14):
    """窗口内多轮随机顺序贪心回填，取最好"""
    base = [row[:] for row in g]
    vals = [base[r][c] for r, c in cells]
    best_val, best_vals = -1e18, None
    for _ in range(tries):
        order = cells[:]
        random.shuffle(order)
        for (r, c) in order:
            g[r][c] = EMPTY
        for (r, c) in order:
            local_best, local_t = -1e18, EMPTY
            for t in TYPES:
                g[r][c] = t
                val = soft(g)
                if val > local_best:
                    local_best, local_t = val, t
            g[r][c] = local_t
        val = soft(g)
        if val > best_val:
            best_val, best_vals = val, [g[r][c] for r, c in cells]
    for (r, c), t in zip(cells, best_vals):
        g[r][c] = t
    return best_val


cur = fit(g)
best = (cur, [row[:] for row in g])
print(f"起 {cur:,.1f}", flush=True)
t0 = time.time()
it = 0
shapes = [(3, 3), (3, 4), (4, 3), (4, 4), (2, 5), (5, 2), (2, 6), (3, 5)]
while time.time() - t0 < seconds:
    it += 1
    h, w = random.choice(shapes)
    r0 = random.randrange(R - h + 1)
    c0 = random.randrange(C - w + 1)
    cells = [(r0 + i, c0 + j) for i in range(h) for j in range(w)]
    if any(g[r][c] in KEEP or g[r][c] in FIXTYPES for r, c in cells):
        continue
    g = [row[:] for row in best[1]]
    recreate(g, cells)
    val = fit(g)          # 回填用的是平滑分，接受与否必须回到真实目标函数判定
    if val > best[0] + 1e-6:
        best = (val, [row[:] for row in g])
        p, v, d = score8(g, True)
        print(f"  it{it} {h}x{w} -> {val:,.1f} 铁={d['iron']} 仓={d['wh']} 居={d['liv']} "
              f"起={d['rest']} 幸={d['hap']} 载={d['carry']:.0f}", flush=True)
    else:
        g = [row[:] for row in best[1]]

p, v, d = score8(best[1], True)
open(out + ".txt", "w").write("\n".join("".join(r) for r in best[1]) + "\n")
json.dump({"viol": v, "prod": p, "detail": d, "it": it}, open(out + ".json", "w"),
          ensure_ascii=False, indent=1)
print(f"[{out}] viol={v:.0f} prod={p:,.1f} 铁={d['iron']} 电={d['elec']} 幸={d['hap']} "
      f"补给={d['sup']}/{d['sup_need']} 载重={d['carry']:.0f} 人口={d['pop']}(需{d['need']}) "
      f"仓={d['wh']} 起={d['rest']} 居={d['liv']}")
