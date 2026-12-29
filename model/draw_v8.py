# -*- coding: utf-8 -*-
"""把 v7 网格画成布局图：python3 draw_v7.py <grid.txt> <out.png>
"""
import sys, io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.font_manager as fm
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8

inp, outp = sys.argv[1], sys.argv[2]
g = [list(ln.rstrip("\n")) for ln in io.open(inp, encoding="utf-8") if ln.strip()]

LABEL = {IRON: "铁房", POW: "电力", LIV: "起居", REST: "餐厅", DORM: "宿舍", WORK: "工棚",
         WH: "仓库", TRADE: "交易", CTRL: "控制", REP: "维修", MED: "医务", GUARD: "警卫",
         VEIN: "矿脉", BASE: "基地", EMPTY: ""}
COLOR = {IRON: "#c0504d", POW: "#f1c232", LIV: "#8fce00", REST: "#6fa8dc", DORM: "#b4a7d6",
         WORK: "#e69138", WH: "#a4c2f4", TRADE: "#93c47d", CTRL: "#674ea7", REP: "#3d85c6",
         MED: "#e06666", GUARD: "#999999", VEIN: "#38761d", BASE: "#000000", EMPTY: "#ffffff"}

# 中文字体
for f in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/arphic/uming.ttc"):
    try:
        fm.fontManager.addfont(f)
    except Exception:
        pass
zh = [f.name for f in fm.fontManager.ttflist if any(k in f.name for k in ("WenQuanYi", "Noto Sans CJK", "AR PL"))]
plt.rcParams["font.sans-serif"] = zh or ["DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

fig, ax = plt.subplots(figsize=(9.6, 10.4), dpi=140)
for r in range(R):
    for c in range(C):
        ch = g[r][c]
        ax.add_patch(Rectangle((c, R - 1 - r), 1, 1, facecolor=COLOR.get(ch, "#fff"),
                               edgecolor="#cccccc", linewidth=0.6))
        if ch != EMPTY:
            ax.text(c + 0.5, R - 1 - r + 0.5, LABEL.get(ch, ch), ha="center", va="center",
                    fontsize=8.5, color="white" if ch in (IRON, BASE, VEIN, CTRL) else "#222222")
ax.set_xlim(0, C)
ax.set_ylim(0, R)
ax.set_aspect("equal")
ax.set_xticks([i + 0.5 for i in range(C)])
ax.set_xticklabels(range(1, C + 1), fontsize=7)
ax.set_yticks([R - 1 - i + 0.5 for i in range(R)])
ax.set_yticklabels(range(1, R + 1), fontsize=7)
ax.grid(False)

p, _v, d = score8(g, True)
title = ("v8 基地布局（无余量，载重≥月产）   月产 %d 件   幸福 %d   电力 %.0f   载重 %.0f\n"
         "人口 %d（需工 %d＋占岗 %d）  补给 %d/%d  格数 %d"
         % (round(d["prod"]), d["hap"], d["elec"], d["carry"], d["pop"], d["need"], d["staff"],
            d["sup"], round(d["sup_need"]), sum(1 for row in g for ch in row if ch != EMPTY)))
ax.set_title(title, fontsize=10, pad=12)

handles = [Rectangle((0, 0), 1, 1, facecolor=COLOR[k]) for k in
           (IRON, POW, LIV, REST, DORM, WORK, WH, TRADE, CTRL, REP, MED, GUARD, VEIN, BASE)]
labels = [LABEL[k] for k in
          (IRON, POW, LIV, REST, DORM, WORK, WH, TRADE, CTRL, REP, MED, GUARD, VEIN, BASE)]
ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=7,
          fontsize=8, frameon=False)
plt.tight_layout()
plt.savefig(outp, bbox_inches="tight")
print("saved", outp)
