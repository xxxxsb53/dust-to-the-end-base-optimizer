# -*- coding: utf-8 -*-
"""v4 评分器/优化器：在 v3 口径上叠加本轮需求
  ① 交易所满配 5 座（rid 22：电5、需1人、安全 -5）
  ② 禁闭室（rid 20，Solitary Cell）：安全 +4、电0、无人；但对所有相邻房间 -1 幸福（EffectType1 / Num -1）
  ③ 硬约束：安全 ≥ 100
评分公式与 v3 完全一致（4 邻接、只有矿脉加产量、幸福为全局乘数、电负则归零）。
"""
import random, math, time, sys
from base_model import (R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH,
                        CTRL, REP, MED, TRADE, nb)

J = "J"                      # 禁闭室
IRON_PROD, VEIN_BONUS = 260, 70
IRON_ELEC, IRON_CARRY, IRON_NEED = 6, 100, 5
BASE_E, BASE_SAFE, BASE_HAP, BASE_SUP, BASE_CARRY, BASE_POP = 5, 100, 60, 10, 300, 5
POW_E = 6
LIV_POP, LIV_E, LIV_SELF, LIV_GIVE = 4, 1, 2, 3
REST_SUP, REST_E, REST_GIVE, REST_HAP = 13, 1, 2, 2
DORM_POP, DORM_E, DORM_HAP = 5, 1, 1
WH_CARRY, WH_E, WH_IRON, WH_HOME = 600, 1, 1, 150
UTIL_E = {CTRL: 5, REP: 5, MED: 2}
TRADE_E, TRADE_SAFE = 5, -5
J_SAFE, J_HAP = 4, -1
SUP_PER_PERSON, PRICE, CAP = 4, 87, 156
N_X = 5                      # 交易所满配

HURT_BY_POW = {LIV, REST, DORM, WH, CTRL, REP, MED, TRADE, J}

def cnt(g, t):
    return sum(row.count(t) for row in g)

def score4(g, detail=False):
    iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == IRON]
    n_iron = len(iron)
    n_liv, n_dorm, n_rest, n_wh = cnt(g, LIV), cnt(g, DORM), cnt(g, REST), cnt(g, WH)
    n_pow, n_tr, n_j = cnt(g, POW), cnt(g, TRADE), cnt(g, J)

    pop = BASE_POP + LIV_POP*n_liv + DORM_POP*n_dorm
    elec = (BASE_E + POW_E*n_pow - IRON_ELEC*n_iron - LIV_E*n_liv - DORM_E*n_dorm
            - REST_E*n_rest - WH_E*n_wh - TRADE_E*n_tr)
    for t in (CTRL, REP, MED):
        elec -= UTIL_E[t]*cnt(g, t)

    hap = BASE_HAP + LIV_SELF*n_liv
    for r, c in iron:
        for rr, cc in nb(r, c):
            u = g[rr][cc]
            if u == LIV: hap += LIV_GIVE
            elif u == REST: hap += REST_HAP
            elif u == DORM: hap += DORM_HAP
    for r in range(R):
        for c in range(C):
            if g[r][c] in HURT_BY_POW:
                hap -= 2*sum(1 for rr, cc in nb(r, c) if g[rr][cc] == POW)
            if g[r][c] == J:      # 禁闭室对每个相邻房间 -1 幸福
                hap -= J_HAP*sum(1 for _ in nb(r, c))*(-1)*0  # 占位，下方统一算
    # 禁闭室惩罚：每个 J 的每个邻格 -1（对全房型生效，含 J 自身与矿房）
    for r in range(R):
        for c in range(C):
            if g[r][c] == J:
                hap -= len(list(nb(r, c)))
    hap = max(0, min(100, hap))

    sup = BASE_SUP + REST_SUP*n_rest
    for r in range(R):
        for c in range(C):
            if g[r][c] == REST:
                sup += REST_GIVE*sum(1 for rr, cc in nb(r, c) if g[rr][cc] in (LIV, DORM, WH))

    carry = BASE_CARRY + IRON_CARRY*n_iron + WH_CARRY*n_wh
    for r in range(R):
        for c in range(C):
            if g[r][c] == WH:
                for rr, cc in nb(r, c):
                    if g[rr][cc] == IRON: carry += WH_IRON
                    elif g[rr][cc] in (LIV, DORM): carry += WH_HOME

    staff = cnt(g, CTRL) + cnt(g, REP) + cnt(g, MED) + n_tr
    rate = min(1.0, max(0.0, pop - staff)/n_iron/IRON_NEED) if n_iron else 0.0
    raw = sum(IRON_PROD + VEIN_BONUS*sum(1 for rr, cc in nb(r, c) if g[rr][cc] == VEIN)
              for r, c in iron)
    prod = raw*rate*hap/100 if elec >= 0 else 0.0
    safety = BASE_SAFE + J_SAFE*n_j + TRADE_SAFE*n_tr
    if detail:
        return dict(prod=prod, raw=raw, rate=rate, hap=hap, elec=elec, sup=sup,
                    sup_need=SUP_PER_PERSON*pop, pop=pop, carry=carry, safety=safety,
                    iron=n_iron, pow=n_pow, liv=n_liv, dorm=n_dorm, rest=n_rest,
                    wh=n_wh, trade=n_tr, jail=n_j, staff=staff)
    return prod

def viol4(g, detail=False):
    d = score4(g, True)
    v = 0.0
    v += 3000*max(0, -d["elec"])
    v += 3000*max(0, d["sup_need"]-d["sup"])
    v += 3000*max(0, IRON_NEED*d["iron"]+d["staff"]-d["pop"])
    v += 3000*max(0, 100-d["safety"])
    v += 3000*max(0, 100-d["hap"])      # 幸福必须拉满 100：它是全局产量乘数
    v += 3*max(0, d["prod"]-d["carry"])
    v += 3000*max(0, cnt(g, BASE)-1) + 3000*max(0, cnt(g, VEIN)-6)
    v += 3000*max(0, 1-cnt(g, CTRL)) + 3000*max(0, 1-cnt(g, REP)) + 3000*max(0, 1-cnt(g, MED))
    v += 3000*abs(cnt(g, TRADE)-N_X)
    tiles = sum(1 for row in g for ch in row if ch != EMPTY)
    v += 3000*max(0, tiles-CAP)
    if detail:
        return v, d
    return v

def fit4(g):
    return score4(g) - viol4(g)

FIXED = {BASE, VEIN}
MOVABLE = [IRON, POW, LIV, REST, DORM, WH, TRADE, J]

def anneal4(g0, seconds=60, seed=0, T0=250.0):
    random.seed(seed)
    g = [row[:] for row in g0]
    cur = fit4(g)
    best = (cur, [row[:] for row in g])
    t0, it = time.time(), 0
    while time.time()-t0 < seconds:
        it += 1
        T = max(0.8, T0*(1-(time.time()-t0)/seconds))
        if random.random() < 0.75:          # 两格互换（保持构成，只调位置）
            (r1, c1), (r2, c2) = ((random.randrange(R), random.randrange(C)) for _ in range(2))
            if (r1, c1) == (r2, c2) or g[r1][c1] in FIXED or g[r2][c2] in FIXED:
                continue
            g[r1][c1], g[r2][c2] = g[r2][c2], g[r1][c1]
            undo = [(r1, c1, g[r2][c2]), (r2, c2, g[r1][c1])]
        else:                                # 单格改型
            r, c = random.randrange(R), random.randrange(C)
            if g[r][c] in FIXED: continue
            old = g[r][c]
            new = random.choice(MOVABLE + [EMPTY])
            if new == old: continue
            g[r][c] = new
            undo = [(r, c, old)]
        v = fit4(g)
        if v >= cur or random.random() < math.exp((v-cur)/T):
            cur = v
            if v > best[0]:
                best = (v, [row[:] for row in g])
        else:
            if len(undo) == 2 and (random.random() < 2):   # 互换回滚
                g[undo[0][0]][undo[0][1]] = undo[0][2]
                g[undo[1][0]][undo[1][1]] = undo[1][2]
            else:
                for rr, cc, t in undo:
                    g[rr][cc] = t
    return best, it
