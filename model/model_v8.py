# -*- coding: utf-8 -*-
"""v8 评分器：无余量版（严格按用户需求表 R1–R24 的下限）
改动 vs v7：
  1) 三个余量全部归零：SUP_MARGIN=1.0 / AVAIL_MARGIN=1.0 / CARRY_MARGIN=1.0
  2) 取消仓库数量人为上限（WH_MAX 移除），仓库只作为"买载重"的花格/花电手段
  3) 幸福 +5（性别平衡，实机对账值）保留
目标：只最大化 月产量 = raw × rate × hap/100，约束全部取等号边界。
"""

import os, random, math, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, \
    CTRL, REP, MED, TRADE, nb
import base_model10 as b10
from base_model10 import WORK, GUARD, JAIL, HOMES, HURT_BY_POW, cnt

HAP_BONUS = 5        # 性别平衡实机偏置（保留）
EPS = 1e-9           # 只用于吸收浮点误差，不是余量
CARRY_MODE = os.environ.get("D2E_CARRY", "bind")   # bind=载重必须装下月产量；soft=只覆盖库存峰值(按R16备注)

IRON_PROD, VEIN_BONUS = b10.IRON_PROD, b10.VEIN_BONUS
IRON_ELEC, IRON_CARRY, IRON_NEED = b10.IRON_ELEC, b10.IRON_CARRY, b10.IRON_NEED
BASE_E, BASE_HAP, BASE_SUP, BASE_CARRY, BASE_POP = b10.BASE_E, b10.BASE_HAP, b10.BASE_SUP, b10.BASE_CARRY, b10.BASE_POP
POW_E, HURT = b10.POW_E, b10.HURT
LIV_POP, LIV_E, LIV_SELF, LIV_GIVE = b10.LIV_POP, b10.LIV_E, b10.LIV_SELF, b10.LIV_GIVE
REST_SUP, REST_E, REST_GIVE, REST_HAP = b10.REST_SUP, b10.REST_E, b10.REST_GIVE, b10.REST_HAP
DORM_POP, DORM_E, DORM_HAP = b10.DORM_POP, b10.DORM_E, b10.DORM_HAP
WORK_POP, WORK_E, WORK_HAP = b10.WORK_POP, b10.WORK_E, b10.WORK_HAP
WH_CARRY, WH_E, WH_HOME = b10.WH_CARRY, b10.WH_E, b10.WH_HOME
UTIL_E = b10.UTIL_E
GUARD_E, GUARD_STAFF = b10.GUARD_E, b10.GUARD_STAFF
TRADE_E = b10.TRADE_E
PRICE, CAP = b10.PRICE, b10.CAP
SUP_PER_PERSON = b10.SUP_PER_PERSON
N_GUARD, N_CTRL, N_TRADE = b10.N_GUARD, b10.N_CTRL, b10.N_TRADE
N_BASE, N_VEIN, N_REP, N_MED = b10.N_BASE, b10.N_VEIN, b10.N_REP, b10.N_MED


def score8(g, detail=False):
    """返回月产量（不违约时即最终产量）。口径与 v7 完全一致，只去掉余量。"""
    iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == IRON]
    n_iron = len(iron)
    n_liv, n_dorm, n_work = cnt(g, LIV), cnt(g, DORM), cnt(g, WORK)
    n_rest, n_wh, n_pow = cnt(g, REST), cnt(g, WH), cnt(g, POW)
    n_guard, n_ctrl, n_trade = cnt(g, GUARD), cnt(g, CTRL), cnt(g, TRADE)

    # ① 人口 = 基地 5 + 起居 4 + 宿舍 5 + 工棚 7
    pop = BASE_POP + LIV_POP * n_liv + DORM_POP * n_dorm + WORK_POP * n_work

    # ② 电力（<0 全停产）
    elec = (BASE_E + POW_E * n_pow - IRON_ELEC * n_iron - LIV_E * n_liv - DORM_E * n_dorm
            - WORK_E * n_work - REST_E * n_rest - WH_E * n_wh - TRADE_E * n_trade
            - GUARD_E * n_guard)
    for t, e in UTIL_E.items():
        elec -= e * cnt(g, t)
    # 仓库给贴邻铁房 +1 电（WH_IRON_ELEC，通道3；v6/v7 都漏了这条）
    for r, c in iron:
        elec += b10.WH_IRON_ELEC * sum(1 for rr, cc in nb(r, c) if g[rr][cc] == WH)

    # ③ 幸福（不封顶，<0 归零）
    hap = BASE_HAP + HAP_BONUS + LIV_SELF * n_liv + WORK_HAP * n_work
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

    # ④ 补给：欠账时幸福向下拖（只影响不可行态）
    sup = BASE_SUP + REST_SUP * n_rest
    for r in range(R):
        for c in range(C):
            if g[r][c] == REST:
                sup += REST_GIVE * sum(1 for rr, cc in nb(r, c) if g[rr][cc] in HOMES)
    sup_need = SUP_PER_PERSON * pop
    hap += min(0, sup - sup_need)
    hap = max(0, hap)

    # ⑤ 载重（无上限的仓库）
    carry = BASE_CARRY + IRON_CARRY * n_iron + WH_CARRY * n_wh
    for r in range(R):
        for c in range(C):
            if g[r][c] == WH:
                carry += WH_HOME * sum(1 for rr, cc in nb(r, c) if g[rr][cc] in HOMES)

    # ⑥ 出勤
    staff = n_ctrl + cnt(g, REP) + cnt(g, MED) + n_trade + GUARD_STAFF * n_guard
    avail = max(0, pop - staff)
    need = IRON_NEED * n_iron
    rate = min(1.0, avail / need) if n_iron else 0.0

    # ⑦ 产量
    raw = sum(IRON_PROD + VEIN_BONUS * sum(1 for rr, cc in nb(r, c) if g[rr][cc] == VEIN)
              for r, c in iron)
    prod = (raw * rate * hap / 100.0) if elec >= 0 else 0.0

    # ⑧ 硬约束（全部取下限/等式，无余量）
    v = 0.0
    v += 1e5 * max(0, -elec)                       # K2 电力 ≥ 0
    v += 1e5 * max(0, sup_need - sup)              # K3 补给 ≥ 4×人口
    v += 1e5 * max(0, need - avail)                # K4 人口−占岗 ≥ 5×铁房
    if CARRY_MODE == "bind":
        v += 1e5 * max(0, prod - carry - EPS)      # K5 载重 ≥ 月产量
    else:
        v += 0                                     # K5 取消：持续出货，载重只管峰值
    v += 1e5 * abs(n_guard - N_GUARD)              # K6 警卫 =1
    v += 1e5 * abs(n_ctrl - N_CTRL)                # K7 控制 =2
    v += 1e5 * abs(n_trade - N_TRADE)              # K8 交易所 =5
    v += 1e5 * max(0, N_REP - cnt(g, REP))         # K9 维修 ≥1
    v += 1e5 * max(0, N_MED - cnt(g, MED))         # K10 医务 ≥1
    v += 1e5 * abs(cnt(g, BASE) - N_BASE)          # K11 基地 =1
    v += 1e5 * abs(cnt(g, VEIN) - N_VEIN)          # K12 矿脉 =6
    v += 1e5 * cnt(g, JAIL)                        # 禁闭室 =0
    v += 1e5 * max(0, n_ctrl - 5)                  # 房型上限
    v += 1e6 * max(0, sum(1 for row in g for ch in row if ch != EMPTY) - CAP)  # K1 面积

    if detail:
        return prod, v, dict(prod=prod, raw=raw, rate=rate, hap=hap, elec=elec, sup=sup,
                             sup_need=sup_need, pop=pop, carry=carry, iron=n_iron,
                             need=need, avail=avail, staff=staff, wh=n_wh, pow=n_pow,
                             liv=n_liv, dorm=n_dorm, work=n_work, rest=n_rest,
                             trade=n_trade, guard=n_guard, ctrl=n_ctrl)
    return prod, v


def fit8(g):
    p, v, _ = score8(g, True)
    return p - v
