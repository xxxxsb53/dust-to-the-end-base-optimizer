# -*- coding: utf-8 -*-
"""v2.0：6 条铁矿脉、脉位任选。评分沿用 base_model，构造 + 脉位搜索 + 修补。"""
import random, math, json
from base_model import (R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH,
                        CTRL, REP, MED, TRADE, score, penalty, fitness, nb)

FIXED = {BASE, VEIN, CTRL, REP, MED}
N_VEIN = 6

def build(pvs, n_iron, n_pow, n_rest, n_wh=8, n_dorm=None, n_trade=1):
    g = [[EMPTY]*C for _ in range(R)]
    g[6][5] = BASE
    for r, c in pvs:
        if g[r][c] != EMPTY: return None
        g[r][c] = VEIN
    iron = []
    for r, c in pvs:                       # 先把所有邻脉格铺成铁房（吃满 +70）
        for rr, cc in nb(r, c):
            if g[rr][cc] == EMPTY:
                g[rr][cc] = IRON; iron.append((rr, cc))
    # 再补到 n_iron，尽量贴着已有铁房
    while len(iron) < n_iron:
        cand = [(r,c) for r in range(R) for c in range(C) if g[r][c]==EMPTY]
        if not cand: return None
        cand.sort(key=lambda p: min(abs(p[0]-x)+abs(p[1]-y) for x,y in iron))
        r,c = cand[0]; g[r][c]=IRON; iron.append((r,c))
    def place(t, n, key):
        k=0
        cells=[(r,c) for r in range(R) for c in range(C) if g[r][c]==EMPTY]
        cells.sort(key=key)
        for r,c in cells:
            if k>=n: break
            g[r][c]=t; k+=1
    place(CTRL,1,lambda p:(p,)); place(REP,1,lambda p:(p[::-1],)); place(MED,1,lambda p:(p[0],p[1]))
    if n_dorm is None:
        n_dorm = math.ceil(max(0, 5*n_iron-5)/5)
    place(REST, n_rest, lambda p: -(2*sum(1 for rr,cc in nb(*p) if g[rr][cc]==IRON)
                                   + sum(1 for rr,cc in nb(*p) if g[rr][cc]==DORM)))
    place(DORM, n_dorm, lambda p: -sum(1 for rr,cc in nb(*p) if g[rr][cc]==IRON))
    place(WH, n_wh, lambda p: -sum(1 for rr,cc in nb(*p) if g[rr][cc] in (DORM,)))
    place(TRADE, n_trade, lambda p:(p,))
    place(POW, n_pow, lambda p: (sum(1 for rr,cc in nb(*p) if g[rr][cc] in (REST,DORM,WH,CTRL,REP,MED,TRADE)),
                                 -min(p[0],p[1],R-1-p[0],C-1-p[1])))
    return g

def repair(g, rounds):
    cur = fitness(g)
    for _ in range(rounds):
        r, c = random.randrange(R), random.randrange(C)
        if g[r][c] in FIXED: continue
        if g[r][c] == TRADE and sum(row.count(TRADE) for row in g) <= 1: continue
        old = g[r][c]
        new = random.choice([EMPTY, IRON, POW, LIV, REST, DORM, WH])
        if new == old: continue
        g[r][c] = new
        v = fitness(g)
        if v >= cur: cur = v
        else: g[r][c] = old
    return g

def polish(g, rounds=12):
    cur = score(g)
    for _ in range(rounds):
        moved = False
        for r in range(R):
            for c in range(C):
                if g[r][c] in FIXED or g[r][c] == IRON: continue
                old = g[r][c]
                g[r][c] = IRON
                if penalty(g) < 1 and score(g) > cur:
                    cur = score(g); moved = True
                else:
                    g[r][c] = old
        if not moved: break
    return g

def rand_veins():
    """随机撒 6 条脉：互不相邻（避免浪费邻位），且四邻至少 2 格在界内"""
    tries = 0
    while tries < 400:
        tries += 1
        cells = []
        ok = True
        for _ in range(N_VEIN):
            for _ in range(50):
                r, c = random.randrange(1, R-1), random.randrange(1, C-1)
                if (r, c) == (6, 5): continue
                if any(abs(r-x)+abs(c-y) <= 1 for x, y in cells): continue
                cells.append((r, c)); break
            else:
                ok = False; break
        if ok and len(cells) == N_VEIN:
            return cells
    return None

def plan(n_iron, n_wh=8):
    dorm = math.ceil(max(0, 5*n_iron-5)/5)
    pop = 5+5*dorm
    rest = 1
    while 10+13.5*rest < 4*pop: rest += 1
    need_e = 6*n_iron+dorm+rest+n_wh+5+12
    powr = math.ceil(max(0, need_e-5)/6)
    return dorm, rest, powr, n_iron+dorm+rest+powr+n_wh+1+3+N_VEIN+1

if __name__ == "__main__":
    random.seed(2024)
    pool = []
    for _ in range(1200):
        pvs = rand_veins()
        if not pvs: continue
        for n_iron in (26, 27, 28, 29, 30):
            dorm, rest, powr, tiles = plan(n_iron)
            if tiles > 156: continue
            for er in (0, 2, 4):
                g = build(pvs, n_iron, powr, rest+er, 8)
                if not g: continue
                if penalty(g) >= 1: continue
                pool.append((score(g), g, pvs))
    pool.sort(key=lambda x: -x[0])
    print("可行候选 %d 个，最好 %.0f" % (len(pool), pool[0][0] if pool else 0))
    best = None
    for s0, g0, pvs in pool[:6]:
        g = repair([row[:] for row in g0], 30000)
        if penalty(g) < 1:
            g = polish(g)
            if best is None or score(g) > best[0]:
                best = (score(g), g, pvs)
    s, g, pvs = best
    d = score(g, True)
    print("矿脉:", sorted(pvs))
    print("月产量 %.0f | 货值 %.0f | 幸福%d 电%.0f 补给%d/%d 人口%d/需工%d 容量%d" %
          (d["prod"], d["prod"]*87, d["hap"], d["elec"], d["sup"], d["sup_need"],
           d["pop"], 5*d["iron"], d["carry"]))
    print("铁%d 电%d 宿舍%d 餐厅%d 仓库%d 交易%d 合计%d格" %
          (d["iron"], d["pow"], d["dorm"], d["rest"], d["wh"], d["trade"],
           sum(1 for row in g for ch in row if ch != EMPTY)))
    # 上界（6 脉 → 最多 24 次邻接）
    BUD = 156 - 7 - 3 - 1
    for N in range(24, 40):
        dorm = math.ceil((5*N-5)/5)
        rest = math.ceil((4*(5+5*dorm)-10)/13.5)
        powr = math.ceil(max(0, 6*N+dorm+rest-5)/6)
        prod = 24*330 + (N-24)*260
        wh = math.ceil(max(0, prod-(300+100*N))/750)
        if N+dorm+rest+powr+wh <= BUD: ubN = N; ub = prod
    print("解析上界：%d 间铁房 → %d 件/月；达成 %.1f%%" % (ubN, ub, d["prod"]/ub*100))
    for row in g: print("".join(row))
