# -*- coding: utf-8 -*-
"""v3.0：加「块移动」的优化器。
动作三类：
  1) 单格替换
  2) 块改写（矩形块内整块重排，允许中间态不可行，只看改完后的整体状态）
  3) 原子「加 1 间铁房」捆包（铁房 + 电力室 + 宿舍 + 餐厅 一起落，绕开电负/补给不足的谷地）
"""
import random, math, time
from base_model import (R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH,
                        CTRL, REP, MED, TRADE, score, penalty, fitness, nb)

FIXED = {BASE, VEIN, CTRL, REP, MED}
TYPES = [EMPTY, IRON, POW, LIV, REST, DORM, WH]

def counts(g):
    d = {}
    for row in g:
        for ch in row:
            d[ch] = d.get(ch, 0) + 1
    return d

def deficit_types(g):
    """按当前缺口给出偏好类型序列"""
    d = score(g, True)
    pref = []
    if d["elec"] < 3: pref += [POW] * 6
    if d["sup"] < d["sup_need"] + 5: pref += [REST] * 6
    if d["pop"] < 5 * d["iron"]: pref += [DORM] * 5
    if d["hap"] < 100: pref += [LIV] * 3
    if d["carry"] < d["prod"] + 300: pref += [WH] * 2
    pref += [IRON] * 8 + [POW] * 3 + [REST] * 3 + [DORM] * 2 + [EMPTY] * 2
    return pref

def rect_cells(r, c, h, w):
    out = []
    for rr in range(r, min(R, r + h)):
        for cc in range(c, min(C, c + w)):
            out.append((rr, cc))
    return out

SIZES = [(1, 2), (1, 3), (1, 4), (1, 5), (2, 2), (2, 3), (3, 2), (3, 3), (2, 4)]

def block_move(g, cur):
    """矩形块整块重排：块内格子一起换，评估改完后的整体状态"""
    h, w = random.choice(SIZES)
    r = random.randrange(R - h + 1)
    c = random.randrange(C - w + 1)
    cells = rect_cells(r, c, h, w)
    if any(g[x][y] in FIXED for x, y in cells):
        return cur, False
    olds = [g[x][y] for x, y in cells]
    pref = deficit_types(g)
    bestv, bestasg = cur, None
    for _ in range(6):
        asg = [random.choice(pref) for _ in cells]
        for (x, y), t in zip(cells, asg):
            g[x][y] = t
        v = fitness(g)
        if v > bestv:
            bestv, bestasg = v, asg
        for (x, y), t in zip(cells, olds):
            g[x][y] = t
    if bestasg is None:
        return cur, False
    for (x, y), t in zip(cells, bestasg):
        g[x][y] = t
    return bestv, True

def bundle_move(g, cur):
    """原子捆包：选一格空位放铁房，再把周边格子改成电力室/宿舍/餐厅，一次成型"""
    empties = [(r, c) for r in range(R) for c in range(C) if g[r][c] == EMPTY]
    if not empties:
        return cur, False
    r, c = random.choice(empties)
    area = [(rr, cc) for rr in range(max(0, r - 2), min(R, r + 3))
            for cc in range(max(0, c - 2), min(C, c + 3))
            if g[rr][cc] in (EMPTY, IRON, POW, DORM, REST, LIV, WH)]
    if len(area) < 4:
        return cur, False
    olds = {p: g[p[0]][p[1]] for p in area}
    g[r][c] = IRON
    for _ in range(30):
        p = penalty(g)
        if p < 1:
            break
        d = score(g, True)
        if d["elec"] < 0:
            t = POW
        elif d["sup"] < d["sup_need"]:
            t = REST
        elif d["pop"] < 5 * d["iron"]:
            t = DORM
        elif d["carry"] < d["prod"]:
            t = WH
        elif d["hap"] < 100:
            t = LIV
        else:
            break
        cand = [q for q in area if g[q[0]][q[1]] not in FIXED and q != (r, c)]
        if not cand:
            break
        q = random.choice(cand)
        g[q[0]][q[1]] = t
    v = fitness(g)
    if v >= cur:
        return v, True
    for q, t in olds.items():
        g[q[0]][q[1]] = t
    return cur, False

def anneal_search(g0, seconds=90, seed=0, T0=300.0):
    random.seed(seed)
    g = [row[:] for row in g0]
    cur = fitness(g)
    best = (cur, [row[:] for row in g])
    t0 = time.time()
    it = 0
    while time.time() - t0 < seconds:
        it += 1
        T = max(1.0, T0 * (1 - (time.time() - t0) / seconds))
        x = random.random()
        olds = None
        if x < 0.30:                                   # 单格
            r, c = random.randrange(R), random.randrange(C)
            if g[r][c] in FIXED: continue
            if g[r][c] == TRADE and counts(g).get(TRADE, 0) <= 1: continue
            old = g[r][c]
            new = random.choice(TYPES + [TRADE])
            if new == old: continue
            g[r][c] = new
            olds = [(r, c, old)]
            v = fitness(g)
        elif x < 0.80:                                 # 块改写
            v, ok = block_move(g, cur)
            if not ok: continue
            olds = None
        else:                                          # 原子捆包
            v, ok = bundle_move(g, cur)
            if not ok: continue
            olds = None
        if olds is not None:
            if v >= cur or random.random() < math.exp((v - cur) / T):
                cur = v
            else:
                for rr, cc, t in olds:
                    g[rr][cc] = t
                continue
        cur = v if olds is not None else v
        if v > best[0]:
            best = (v, [row[:] for row in g])
    return best, it

def polish(g, rounds=8):
    """定向收尾：逐格试「换成铁房」，罚函数为 0 且产量上升才接受"""
    g = [row[:] for row in g]
    cur = score(g)
    for _ in range(rounds):
        moved = False
        for r in range(R):
            for c in range(C):
                if g[r][c] in FIXED or g[r][c] == EMPTY:
                    continue
                old = g[r][c]
                g[r][c] = IRON
                if penalty(g) < 1 and score(g) > cur:
                    cur = score(g)
                    moved = True
                else:
                    g[r][c] = old
        if not moved:
            break
    return g
