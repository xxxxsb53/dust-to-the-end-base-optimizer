# -*- coding: utf-8 -*-
"""v9 评分器（零依赖，纯 Python）

口径（v9 = v8 的零余量口径，去掉出勤率系数、基地硬钉）：
  产量      = raw × 幸福 / 100          （raw = Σ 260 + 70×贴脉数；无出勤率系数，游戏里没有这个东西）
  幸福      = 60 + 5(性别平衡) + 2×起居 − 4×工棚 + 3×A(铁-起) + 2×A(铁-餐) + 1×A(铁-宿)
              − 2×A(电力-受影响房) + min(0, 补给−需求)，最后 <0 归零、不封顶
  电力      = 5 + 6×电力室 − 6×铁房 − 1×(起居/餐厅/仓库) − (控制5/维修5/医务2/交易5/警卫2)
              + 1×A(铁-仓库)；<0 时产量整条归 0
  补给      = 10 + 13×餐厅 + 2×A(餐厅-住宅)；需求 = 4×人口；人口 = 5 + 4×起居（+5×宿舍 +7×工棚）
  载重      = 300 + 100×铁房 + 600×仓库 + 150×A(仓库-住宅)，硬约束：载重 ≥ 月产量
  用工      = 人口 − 占岗(控制/维修/医务/交易/警卫 各 1 人) ≥ 5×铁房（纯可行性，不乘产量）
  固定格位  = 基地必须钉在存档 (7,7)，即 0 基网格 g[6][5]；6 条矿脉位置自由
  硬上限    = 交易所 5 座、控制室 2 座、维修/医务/警卫 各 1 座
  禁闭室 0（会全邻 −1 幸福，口径里直接禁掉）
"""
R, C = 13, 12
IDS = "BVTPLRWCMNXG"                     # 0..11
IDX = {c: i for i, c in enumerate(IDS)}
B, V, T, P, L, Rr, W, Cc, M, N, X, G_ = range(12)
ALIAS = {"E": "P", "S": None, "D": None, "J": None}   # 旧网格里 E=电力

IRON_PROD, VEIN_BONUS = 260, 70
IRON_ELEC, IRON_CARRY, IRON_NEED = 6, 100, 5
BASE_E, BASE_HAP, BASE_SUP, BASE_CARRY, BASE_POP = 5, 60, 10, 300, 5
HAP_BONUS = 5
POW_E, HURT = 6, 2
LIV_POP, LIV_E, LIV_SELF, LIV_GIVE = 4, 1, 2, 3
REST_SUP, REST_E, REST_GIVE, REST_HAP = 13, 1, 2, 2
DORM_POP, DORM_E, DORM_HAP = 5, 1, 1
WORK_POP, WORK_E, WORK_HAP = 7, 0, -4
WH_CARRY, WH_E, WH_IRON_ELEC, WH_HOME = 600, 1, 1, 150
CTRL_E, REP_E, MED_E, GUARD_E, GUARD_STAFF, TRADE_E = 5, 5, 2, 2, 1, 5
PRICE, CAP = 87, 156
SUP_PER_PERSON = 4
HURT_BY_POW = (L, Rr, W, Cc, M, N, X, G_)
BASE_CELL = (6, 5)                        # 存档 (7,7)


def _neigh(g, r, c):
    out = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < R and 0 <= cc < C:
            out.append(g[rr][cc])
    return out


def score(g, detail=False):
    n = [0] * 12
    for row in g:
        for v in row:
            n[v] += 1
    nB, nV, nT, nP, nL, nR, nW, nC, nM, nN, nX, nG = n
    iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == T]

    raw = IRON_PROD * nT + VEIN_BONUS * sum(1 for r, c in iron for u in _neigh(g, r, c) if u == V)
    pop = BASE_POP + LIV_POP * nL + DORM_POP * 0 + WORK_POP * 0

    elec = (BASE_E + POW_E * nP - IRON_ELEC * nT - LIV_E * nL - REST_E * nR - WH_E * nW
            - CTRL_E * nC - REP_E * nN - MED_E * nM - TRADE_E * nX - GUARD_E * nG)
    elec += WH_IRON_ELEC * sum(1 for r, c in iron for u in _neigh(g, r, c) if u == W)

    hap = BASE_HAP + HAP_BONUS + LIV_SELF * nL + WORK_HAP * 0
    for r, c in iron:
        for u in _neigh(g, r, c):
            if u == L:
                hap += LIV_GIVE
            elif u == Rr:
                hap += REST_HAP
            elif u == 8:                     # 宿舍（本口径不建）
                hap += DORM_HAP
    for r in range(R):
        for c in range(C):
            if g[r][c] in HURT_BY_POW:
                hap -= HURT * sum(1 for u in _neigh(g, r, c) if u == P)

    sup = BASE_SUP + REST_SUP * nR
    for r in range(R):
        for c in range(C):
            if g[r][c] == Rr:
                sup += REST_GIVE * sum(1 for u in _neigh(g, r, c) if u == L)
    sup_need = SUP_PER_PERSON * pop
    hap += min(0, sup - sup_need)
    hap = max(0, hap)

    carry = BASE_CARRY + IRON_CARRY * nT + WH_CARRY * nW
    for r in range(R):
        for c in range(C):
            if g[r][c] == W:
                carry += WH_HOME * sum(1 for u in _neigh(g, r, c) if u == L)

    staff = nC + nM + nN + nX + GUARD_STAFF * nG
    avail = max(0, pop - staff)
    need = IRON_NEED * nT
    prod = raw * hap / 100.0 if elec >= 0 else 0.0

    d = dict(prod=prod, raw=raw, hap=hap, elec=elec, sup=sup, sup_need=sup_need,
             pop=pop, carry=carry, iron=nT, pow=nP, liv=nL, rest=nR, wh=nW,
             trade=nX, guard=nG, ctrl=nC, staff=staff, avail=avail)

    viol = (0 if elec >= 0 else -elec) + max(0, sup_need - sup) + max(0, need - avail)
    viol += max(0.0, prod - carry)
    viol += (abs(nB - 1) + abs(nV - 6) + abs(nC - 2) + abs(nM - 1) + abs(nN - 1)
             + abs(nX - 5) + abs(nG - 1))
    if g[BASE_CELL[0]][BASE_CELL[1]] != B:      # 基地必须在存档 (7,7)
        viol += 1
    d["viol"] = viol
    return (prod, d) if detail else prod


def load(path):
    rows = [l.strip() for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")]
    g = []
    for row in rows[:R]:
        line = []
        for ch in row[:C]:
            ch = ALIAS.get(ch, ch) or ch
            line.append(IDX[ch])
        g.append(line)
    assert len(g) == R and all(len(r) == C for r in g), "网格必须是 13 行 × 12 列"
    return g


def dump(g, path):
    inv = {v: k for k, v in IDX.items()}
    inv[P] = "E"                                  # 与仓库既有网格文件一致：E = 电力室
    with open(path, "w", encoding="utf-8") as f:
        for row in g:
            f.write("".join(inv[v] for v in row) + "\n")


if __name__ == "__main__":              # python v9_score.py <grid.txt> ...
    import sys as _s
    for _p in _s.argv[1:]:
        _g = load(_p)
        _prod, _d = score(_g, True)
        print(_p)
        for _k, _v in _d.items():
            print(f"  {_k:<9}{_v}")
        print(f"  月产量    {_prod:,.1f}   货值 {_prod * PRICE:,.0f}（@ {PRICE}/件）")
        print("  " + ("合规：违规 0" if _d["viol"] == 0 else f"违规 {_d['viol']}"))
