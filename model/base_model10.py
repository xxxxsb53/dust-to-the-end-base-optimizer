# -*- coding: utf-8 -*-
"""v6 评分器（base_model10）——依据「3-拓扑规则」最新确证版本重写
"""
import random, math, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, \
    CTRL, REP, MED, TRADE, nb

WORK = "S"                                   # 工棚（房型9）
GUARD = "G"                                  # 警卫室（房型5）
JAIL = "J"                                   # 禁闭室（已取消，仅用于统计违规）

N_GUARD, N_CTRL, N_TRADE = 1, 2, 5
N_BASE, N_VEIN, N_REP, N_MED = 1, 6, 1, 1

# ---- 等级 0 配置值 ----
IRON_PROD, VEIN_BONUS = 260, 70
IRON_ELEC, IRON_CARRY, IRON_NEED = 6, 100, 5
BASE_E, BASE_HAP, BASE_SUP, BASE_CARRY, BASE_POP = 5, 60, 10, 300, 5
POW_E, HURT = 6, 2
LIV_POP, LIV_E, LIV_SELF, LIV_GIVE = 4, 1, 2, 3
REST_SUP, REST_E, REST_GIVE, REST_HAP = 13, 1, 2, 2
DORM_POP, DORM_E, DORM_HAP = 5, 1, 1
WORK_POP, WORK_E, WORK_HAP = 7, 0, -4
WH_CARRY, WH_E, WH_IRON_ELEC, WH_HOME = 600, 1, 1, 150
UTIL_E = {CTRL: 5, REP: 5, MED: 2}
GUARD_E, GUARD_STAFF = 2, 1
TRADE_E = 5
PRICE, CAP = 87, 156
SUP_PER_PERSON = 4

# 电力室 -2 幸福 的 EffectConnectRoom = 1,2,3,5,6,7,8,9,20..26（不含 10-19 工厂）
HURT_BY_POW = {LIV, REST, DORM, WORK, WH, CTRL, REP, MED, TRADE, GUARD}
# 餐厅/仓库 的 "给住宅" 效果对象 = 1 起居 / 9 工棚 / 8 宿舍
HOMES = (LIV, WORK, DORM)


def cnt(g, t):
    return sum(row.count(t) for row in g)


def score10(g, detail=False):
    iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == IRON]
    n_iron = len(iron)
    n_liv, n_dorm, n_work = cnt(g, LIV), cnt(g, DORM), cnt(g, WORK)
    n_rest, n_wh, n_pow = cnt(g, REST), cnt(g, WH), cnt(g, POW)
    n_guard, n_ctrl, n_trade = cnt(g, GUARD), cnt(g, CTRL), cnt(g, TRADE)

    # ① 人口（= 各住宅房 AddMaxPeopleNum 之和 + 基地 5）
    pop = BASE_POP + LIV_POP * n_liv + DORM_POP * n_dorm + WORK_POP * n_work

    # ② 电力：仓库给铁房 +1 电 / 间（通道3）
    elec = (BASE_E + POW_E * n_pow - IRON_ELEC * n_iron - LIV_E * n_liv - DORM_E * n_dorm
            - WORK_E * n_work - REST_E * n_rest - WH_E * n_wh - TRADE_E * n_trade
            - GUARD_E * n_guard)
    for t, e in UTIL_E.items():
        elec -= e * cnt(g, t)

    # ③ 幸福：无上限，只有 <0 归零
    hap = BASE_HAP + LIV_SELF * n_liv + WORK_HAP * n_work
    for r, c in iron:
        for rr, cc in nb(r, c):
            u = g[rr][cc]
            if u == LIV:
                hap += LIV_GIVE
            elif u == REST:
                hap += REST_HAP
            elif u == DORM:
                hap += DORM_HAP
    for r in range(R):
        for c in range(C):
            if g[r][c] in HURT_BY_POW:
                hap -= HURT * sum(1 for rr, cc in nb(r, c) if g[rr][cc] == POW)

    # ④ 补给：餐厅自身 13 + 给住宅/工具房/宿舍 +2
    sup = BASE_SUP + REST_SUP * n_rest
    for r in range(R):
        for c in range(C):
            if g[r][c] == REST:
                sup += REST_GIVE * sum(1 for rr, cc in nb(r, c) if g[rr][cc] in HOMES)
    sup_need = SUP_PER_PERSON * pop
    hap += min(0, sup - sup_need)          # 缺口 1 点 = 幸福 -1
    hap = max(0, hap)

    # ⑤ 载重：仓库 +600、贴住宅 +150、铁房 +100
    carry = BASE_CARRY + IRON_CARRY * n_iron + WH_CARRY * n_wh
    for r in range(R):
        for c in range(C):
            if g[r][c] == WH:
                carry += WH_HOME * sum(1 for rr, cc in nb(r, c) if g[rr][cc] in HOMES)

    # ⑥ 出勤率：矿工 = 人口 − 占岗（控制/维修/医务/交易所/警卫室各 1 人）
    staff = n_ctrl + cnt(g, REP) + cnt(g, MED) + n_trade + GUARD_STAFF * n_guard
    avail = max(0, pop - staff)
    rate = min(1.0, avail / (IRON_NEED * n_iron)) if n_iron else 0.0

    raw = sum(IRON_PROD + VEIN_BONUS * sum(1 for rr, cc in nb(r, c) if g[rr][cc] == VEIN)
              for r, c in iron)
    prod = (raw * rate * hap / 100.0) if elec >= 0 else 0.0    # 电力为负 -> 全线停产

    if detail:
        return dict(prod=prod, raw=raw, rate=rate, hap=hap, elec=elec, sup=sup,
                    sup_need=sup_need, pop=pop, carry=carry, iron=n_iron, pow=n_pow,
                    liv=n_liv, dorm=n_dorm, work=n_work, rest=n_rest, wh=n_wh,
                    trade=n_trade, guard=n_guard, ctrl=n_ctrl, staff=staff, avail=avail)
    return prod


def viol10(g, detail=False):
    """硬约束违反量；返回 0 即完全可行。"""
    d = score10(g, True)
    v = 0.0
    v += 1e5 * max(0, -d["elec"])                                   # C2 电力 >= 0
    v += 1e5 * max(0, d["sup_need"] - d["sup"])                     # C3 补给 >= 4×人口
    v += 1e5 * max(0, IRON_NEED * d["iron"] + d["staff"] - d["pop"])  # C4 人口 >= 需工+占岗
    v += 1e5 * max(0, d["prod"] - d["carry"])                        # C5 载重 >= 月产量（不足即停产）
    v += 1e5 * abs(d["guard"] - N_GUARD)                             # C6a 警卫室 = 1
    v += 1e5 * abs(d["ctrl"] - N_CTRL)                               # C6b 控制室 = 2
    v += 1e5 * abs(d["trade"] - N_TRADE)                             # C6c 交易所 = 5
    v += 1e5 * max(0, N_REP - cnt(g, REP)) + 1e5 * max(0, N_MED - cnt(g, MED))
    v += 1e5 * abs(cnt(g, BASE) - N_BASE) + 1e5 * abs(cnt(g, VEIN) - N_VEIN)
    v += 1e5 * cnt(g, JAIL)                                          # C6d 禁闭室不得出现
    v += 1e5 * max(0, d["ctrl"] - 5)                                 # MaxNum：控制室 <= 5
    v += 1e6 * max(0, sum(1 for row in g for ch in row if ch != EMPTY) - CAP)  # C1 格数
    if detail:
        return v, d
    return v


def fit10(g):
    return score10(g) - viol10(g)


FIXED = {BASE, VEIN}
MOVABLE = [IRON, POW, LIV, REST, DORM, WH, WORK, TRADE, GUARD]


# ---------------- 优化器 ----------------
def _rect(r, c, h, w):
    if r + h > R or c + w > C:
        return None
    return [(r + i, c + j) for i in range(h) for j in range(w)]


def anneal10(g0, seconds=60, seed=0, T0=240.0):
    random.seed(seed)
    g = [row[:] for row in g0]
    cur = fit10(g)
    best = (cur, [row[:] for row in g])
    t0, it = time.time(), 0
    while time.time() - t0 < seconds:
        it += 1
        T = max(0.8, T0 * (1 - (time.time() - t0) / seconds))
        p = random.random()
        undo = []
        if p < 0.45:                                   # 单格互换
            (r1, c1), (r2, c2) = ((random.randrange(R), random.randrange(C)) for _ in range(2))
            if (r1, c1) == (r2, c2) or g[r1][c1] in FIXED or g[r2][c2] in FIXED:
                continue
            a, b = g[r1][c1], g[r2][c2]
            g[r1][c1], g[r2][c2] = b, a
            undo = [(r1, c1, a), (r2, c2, b)]
        elif p < 0.62:                                 # 单格赋值
            r, c = random.randrange(R), random.randrange(C)
            if g[r][c] in FIXED:
                continue
            old = g[r][c]
            new = random.choice(MOVABLE + [EMPTY])
            if new == old:
                continue
            g[r][c] = new
            undo = [(r, c, old)]
        elif p < 0.88:                                 # 矩形块整体平移（跨越不可行中间态）
            h, w = random.choice([(1, 2), (1, 3), (2, 1), (3, 1), (2, 2), (2, 3), (3, 2), (3, 3)])
            cells = _rect(random.randrange(R), random.randrange(C), h, w)
            if not cells or any(g[r][c] in FIXED for r, c in cells):
                continue
            dr, dc = random.choice([(0, 1), (1, 0), (0, -1), (-1, 0)])
            dst = [(r + dr, c + dc) for r, c in cells]
            if any(not (0 <= r < R and 0 <= c < C) or g[r][c] in FIXED for r, c in dst):
                continue
            block = [g[r][c] for r, c in cells]
            src = [(r, c, g[r][c]) for r, c in cells]
            dst_old = [(r, c, g[r][c]) for r, c in dst]
            for (r, c), ch in zip(cells, [EMPTY] * len(cells)):
                g[r][c] = ch
            for (r, c), ch in zip(dst, block):
                g[r][c] = ch
            undo = [t for t in dst_old] + src
        else:                                          # 缺口驱动捆包：放铁房 + 按当前缺口补配套
            r, c = random.randrange(R), random.randrange(C)
            if g[r][c] != EMPTY:
                continue
            placed = [(r, c, EMPTY)]
            g[r][c] = IRON
            for _ in range(4):
                d = score10(g, True)
                if d["elec"] < 6:
                    want = POW
                elif d["pop"] - d["staff"] < IRON_NEED * d["iron"]:
                    want = LIV
                elif d["sup"] < d["sup_need"]:
                    want = REST
                elif d["carry"] < d["prod"]:
                    want = WH
                else:
                    break
                empties = [(rr, cc) for rr in range(R) for cc in range(C) if g[rr][cc] == EMPTY]
                if not empties:
                    break
                near = [(rr, cc) for rr in range(R) for cc in range(C)
                        if g[rr][cc] == EMPTY and any(g[x][y] in (IRON, want, POW, LIV, REST, WH, DORM)
                                                      for x, y in nb(rr, cc))]
                spot = random.choice(near) if near else random.choice(empties)
                placed.append((spot[0], spot[1], EMPTY))
                g[spot[0]][spot[1]] = want
            undo = placed
        v = fit10(g)
        if v >= cur or random.random() < math.exp((v - cur) / T):
            cur = v
            if v > best[0]:
                best = (v, [row[:] for row in g])
        else:
            for rr, cc, t in undo:
                g[rr][cc] = t
    return best, it
