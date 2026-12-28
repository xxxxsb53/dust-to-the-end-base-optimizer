# -*- coding: utf-8 -*-
"""复核新解：脉位、每个矿房的脉加成、逐项约束。"""
from base_model import (R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH,
                        CTRL, REP, MED, TRADE, score, nb)

G = """TTTTTTTCNDDD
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
EEEEEEEEEEEE""".split("\n")
g = [list(r) for r in G]
assert len(g) == R and all(len(r) == C for r in g), (len(g), [len(r) for r in g])

d = score(g, True)
veins = sorted((r+1, c+1) for r in range(R) for c in range(C) if g[r][c] == VEIN)
iron = [(r, c) for r in range(R) for c in range(C) if g[r][c] == IRON]
print("脉（行,列 1 起）:", veins)
b = {}
for r, c in iron:
    k = sum(1 for rr, cc in nb(r, c) if g[rr][cc] == VEIN)
    b[k] = b.get(k, 0) + 1
print("矿房脉加成分布:", b, "合计加成点", sum(k*v for k, v in b.items()))
print("月产 %.0f 件 = 24*330 + 4*260 ? -> %.0f" % (d["prod"], 24*330+4*260))
print("电 %.0f | 补给 %d/%d | 人口 %d 需工 %d+%d | 容量 %.0f | 幸福 %d" %
      (d["elec"], d["sup"], d["sup_need"], d["pop"], 5*d["iron"], d["staff"], d["carry"], d["hap"]))
print("格数", 156, "| 空格", sum(1 for r in g for c in r if c == EMPTY))
print("构成:", {k: sum(r.count(k) for r in g) for k in "TCNDMVREWDXL"}
      if False else {k: sum(r.count(k) for r in g) for k in ["T","E","R","D","W","L","X","C","M","N","V","B"]})
