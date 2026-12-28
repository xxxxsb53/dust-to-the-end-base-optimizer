# -*- coding: utf-8 -*-
"""幸福/电力/补给分项拆解，用来判断 hap=100 是否可达"""
from base_model import R, C, BASE, VEIN, IRON, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE, nb, EMPTY
from base_model8 import J

def breakdown(g):
    n = lambda t: sum(row.count(t) for row in g)
    iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == IRON]
    bon_mine = 0
    for r, c in iron:
        for rr, cc in nb(r, c):
            u = g[rr][cc]
            bon_mine += {LIV: 3, REST: 2, DORM: 1}.get(u, 0)
    pow_hit = 0
    hurt = {LIV, REST, DORM, WH, CTRL, REP, MED, TRADE, J}
    for r in range(R):
        for c in range(C):
            if g[r][c] in hurt:
                pow_hit += 2*sum(1 for rr, cc in nb(r, c) if g[rr][cc] == POW)
    jail_hit = sum(len(list(nb(r, c))) for r in range(R) for c in range(C) if g[r][c] == J)
    raw_hap = 60 + 2*n(LIV) + bon_mine - pow_hit - jail_hit
    print("  幸福：基础60 + 起居自身%d + 邻矿加成%d − 电力室%d − 禁闭室%d = %d（封顶100）"
          % (2*n(LIV), bon_mine, pow_hit, jail_hit, raw_hap))
    print("  矿房%d 电力%d 宿舍%d 餐厅%d 仓库%d 起居%d 交易%d 禁闭%d"
          % (len(iron), n(POW), n(DORM), n(REST), n(WH), n(LIV), n(TRADE), n(J)))
    return raw_hap

if __name__ == "__main__":
    V3 = """TTTTTTTCNDDD
TVTRRRRDDRDD
MTRDDDDDRTRD
DRTRDDDRTVTR
RTVTRDRTVTRD
DRTRDDDRTRDD
DDRDWBWWRWWW
WWXWREERTREE
EEERTRRTVTRE
EERTVTRRTREE
EEERTREEREEE
EEEEREEEEEEE
EEEEEEEEEEEE"""
    print("v3：")
    breakdown([list(x) for x in V3.split()])
    print("v4：")
    breakdown([list(x) for x in open("v4_grid.txt", encoding="utf-8").read().strip().split("\n")])
