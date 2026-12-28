# -*- coding: utf-8 -*-
"""尘末基地 12x13 布局评分器 + 优化器（v0.1）
规则全部来自 Assembly-CSharp.dll 反汇编与 BaseRoomConfig.csv，见「3-拓扑规则」页。
"""
import random, math, time, json

R, C = 13, 12          # 13 行 x 12 列 = 156 格
EMPTY, IRON, VEIN, BASE = ".", "T", "V", "B"
POW, LIV, REST, DORM, WH = "E", "L", "R", "D", "W"
CTRL, REP, MED, TRADE = "C", "M", "N", "X"
UTIL = (CTRL, REP, MED)

# ---- 配置（等级 0）----
IRON_PROD, IRON_NEED, IRON_ELEC, IRON_CARRY, VEIN_BONUS = 260, 5, 6, 100, 70
BASE_E, BASE_SAFE, BASE_HAP, BASE_SUP, BASE_CARRY, BASE_POP = 5, 100, 60, 10, 300, 5
POW_E = 6
LIV_POP, LIV_E, LIV_SELF, LIV_GIVE = 4, 1, 2, 3
REST_SUP, REST_E, REST_GIVE, REST_HAP = 13, 1, 2, 2
DORM_POP, DORM_E, DORM_HAP = 5, 1, 1
WH_CARRY, WH_E, WH_IRON, WH_HOME = 600, 1, 1, 150
UTIL_E = {CTRL: 5, REP: 5, MED: 2}
TRADE_E, TRADE_SAFE = 5, -5
SUP_PER_PERSON = 4
PRICE = 87
CAP_TILES = 156

def nb(r, c):
    if r > 0: yield r-1, c
    if r < R-1: yield r+1, c
    if c > 0: yield r, c-1
    if c < C-1: yield r, c+1

def score(g, detail=False):
    """返回 (月产量, 各项指标)。g 为 R x C 的字符矩阵。"""
    iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == IRON]
    n_iron = len(iron)
    n_liv = sum(row.count(LIV) for row in g)
    n_dorm = sum(row.count(DORM) for row in g)
    n_rest = sum(row.count(REST) for row in g)
    n_wh = sum(row.count(WH) for row in g)
    n_pow = sum(row.count(POW) for row in g)
    n_trade = sum(row.count(TRADE) for row in g)

    pop = BASE_POP + LIV_POP*n_liv + DORM_POP*n_dorm
    elec = BASE_E + POW_E*n_pow - IRON_ELEC*n_iron - LIV_E*n_liv - DORM_E*n_dorm \
           - REST_E*n_rest - WH_E*n_wh - TRADE_E*n_trade
    for t in UTIL:
        elec -= UTIL_E[t]*sum(row.count(t) for row in g)
    for row in g:
        for ch in row:
            if ch == POW: elec -= 0

    hap = BASE_HAP + LIV_SELF*n_liv
    for r, c in iron:
        for rr, cc in nb(r, c):
            u = g[rr][cc]
            if u == LIV: hap += LIV_GIVE
            elif u == REST: hap += REST_HAP
            elif u == DORM: hap += DORM_HAP
    # 电力室对住宅/餐厅/仓库/功能房 -2 幸福（对矿房无效）
    hurt = {LIV, REST, DORM, WH, CTRL, REP, MED, TRADE}
    for r in range(R):
        for c in range(C):
            if g[r][c] in hurt:
                hap -= 2*sum(1 for rr, cc in nb(r, c) if g[rr][cc] == POW)
    hap = max(0, min(100, hap))

    sup_need = SUP_PER_PERSON*pop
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

    # 控制室/维修/医务/交易所各占 1 人（NeedSlave=1），这 4 人要从人口里扣
    staff = sum(sum(row.count(t) for row in g) for t in (CTRL, REP, MED, TRADE))
    rate = min(1.0, max(0.0, pop - staff)/n_iron/5) if n_iron else 0.0
    raw = sum(IRON_PROD + VEIN_BONUS*sum(1 for rr, cc in nb(r, c) if g[rr][cc] == VEIN) for r, c in iron)
    prod = raw*rate*hap/100
    if prod > 0 and carry < prod:
        pass
    if detail:
        return dict(prod=prod, raw=raw, rate=rate, hap=hap, elec=elec, sup=sup, sup_need=sup_need,
                    pop=pop, carry=carry, iron=n_iron, liv=n_liv, dorm=n_dorm, rest=n_rest,
                    wh=n_wh, pow=n_pow, trade=n_trade, staff=staff)
    return prod

def penalty(g):
    d = score(g, True)
    viol = 0.0
    if d["elec"] < 0: viol += 2000*(-d["elec"])
    if d["sup"] < d["sup_need"]: viol += 2000*(d["sup_need"]-d["sup"])
    if d["pop"] < 5*d["iron"] + d["staff"]: viol += 2000*(5*d["iron"] + d["staff"] - d["pop"])
    if d["carry"] < d["prod"]: viol += 2*(d["prod"]-d["carry"])
    tiles = sum(1 for row in g for ch in row if ch != EMPTY)
    if tiles > CAP_TILES: viol += 2000*(tiles-CAP_TILES)
    return viol

def fitness(g):
    return score(g) - penalty(g)

# ---------- 初始解 ----------
def init_layout():
    g = [[EMPTY]*C for _ in range(R)]
    g[6][5] = BASE
    free = [(r, c) for r in range(R) for c in range(C) if g[r][c] == EMPTY]
    random.shuffle(free)
    for i, ch in enumerate([VEIN]*5 + [CTRL, REP, MED] +
                           [IRON]*26 + [POW]*26 + [LIV]*18 + [REST]*18 + [DORM]*10):
        if free:
            r, c = free.pop()
            g[r][c] = ch
    return g

# ---------- 模拟退火 ----------
TYPES = [EMPTY, IRON, POW, LIV, REST, DORM, WH, TRADE, CTRL, REP, MED]
LIMIT = {TRADE: 5, CTRL: 5, REP: 3, MED: 1, VEIN: 5, BASE: 1}

def count(g):
    d = {}
    for row in g:
        for ch in row:
            d[ch] = d.get(ch, 0) + 1
    return d

def anneal(seconds=90, seed=0):
    random.seed(seed)
    g = init_layout()
    cur = fitness(g)
    best = (cur, [row[:] for row in g])
    t0, it = time.time(), 0
    while time.time()-t0 < seconds:
        it += 1
        T = max(0.5, 400*(1-(time.time()-t0)/seconds))
        r, c = random.randrange(R), random.randrange(C)
        if g[r][c] in (BASE, VEIN) and random.random() < 0.8:
            continue
        old = g[r][c]
        new = random.choice(TYPES)
        if new == old: continue
        cnt = count(g)
        if new in LIMIT and cnt.get(new, 0)+1 > LIMIT[new]:
            continue
        g[r][c] = new
        val = fitness(g)
        if val >= cur or random.random() < math.exp((val-cur)/T):
            cur = val
            if val > best[0]:
                best = (val, [row[:] for row in g])
        else:
            g[r][c] = old
    return best, it

if __name__ == "__main__":
    best, it = anneal(seconds=75, seed=7)
    g = best[1]
    d = score(g, True)
    print("迭代 %d 次" % it)
    print("月产量 %.0f 件 | 货值 %.0f | 幸福 %d | 电力 %.0f | 补给 %d/%d | 人口 %d 需工 %d | 容量 %d" %
          (d["prod"], d["prod"]*PRICE, d["hap"], d["elec"], d["sup"], d["sup_need"],
           d["pop"], 5*d["iron"], d["carry"]))
    print("铁%d 电%d 起居%d 餐厅%d 宿舍%d 仓库%d 交易%d" %
          (d["iron"], d["pow"], d["liv"], d["rest"], d["dorm"], d["wh"], d["trade"]))
    for row in g:
        print("".join(row))
