import sys, json, itertools, random
from base_model import R,C,EMPTY,IRON,VEIN,BASE,POW,LIV,REST,DORM,WH,CTRL,REP,MED,TRADE
from base_model10 import GUARD,WORK
from model_v8 import score8
init,out=sys.argv[1],sys.argv[2]
g=[list(r) for r in open(init).read().split()]
def fit(x):
    p,v,_=score8(x,True); return p-v
# 可整体落地的"房簇"模板（含自带的电/人/粮/仓配套）
PATS=[[[IRON,POW],[LIV,REST],[WH,LIV]],
      [[IRON,LIV],[POW,REST],[WH,LIV]],
      [[IRON,IRON],[LIV,POW],[REST,WH]],
      [[IRON,LIV],[REST,POW],[LIV,WH]],
      [[IRON,POW,LIV],[REST,WH,LIV]],
      [[IRON,LIV,LIV],[POW,REST,WH]]]
cur=fit(g)
for rnd in range(6):
    best,bm=cur+1e-9,None
    for pat in PATS:
        for flip in (False,True):
            pp=[row[::-1] for row in pat] if flip else pat
            h,w=len(pp),len(pp[0])
            for r0 in range(R-h+1):
                for c0 in range(C-w+1):
                    cells=[(r0+i,c0+j) for i in range(h) for j in range(w)]
                    if any(g[r][c]!=EMPTY for r,c in cells): continue
                    for i in range(h):
                        for j in range(w): g[r0+i][c0+j]=pp[i][j]
                    val=fit(g)
                    if val>best: best,bm=val,(cells,pp)
                    for (r,c) in cells: g[r][c]=EMPTY
    if bm is None: break
    cells,pp=bm
    for i in range(len(pp)):
        for j in range(len(pp[0])): g[cells[i*len(pp[0])+j][0]][cells[i*len(pp[0])+j][1]]=pp[i][j]
    cur=best
    p,v,d=score8(g,True)
    print(f"  加簇{rnd+1} -> {cur:,.1f} 铁={d['iron']} 仓={d['wh']} 居={d['liv']} 起={d['rest']} 幸={d['hap']} 载={d['carry']:.0f}",flush=True)
p,v,d=score8(g,True)
open(out+".txt","w").write("\n".join("".join(r) for r in g)+"\n")
json.dump({"viol":v,"prod":p,"detail":d},open(out+".json","w"),ensure_ascii=False,indent=1)
print(f"[{out}] viol={v:.0f} prod={p:,.1f} 铁={d['iron']} 电={d['elec']} 幸={d['hap']} 补给={d['sup']}/{d['sup_need']} 载重={d['carry']:.0f} 人口={d['pop']}(需{d['need']}) 仓={d['wh']} 起={d['rest']} 居={d['liv']}")
