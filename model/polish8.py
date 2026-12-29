import sys, json, random, math, time
from base_model import R, C, EMPTY, IRON, VEIN, BASE, POW, LIV, REST, DORM, WH, CTRL, REP, MED, TRADE
from base_model10 import GUARD, WORK
from model_v8 import score8
init, secs, seed, T0, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
random.seed(seed)
LOCK=(BASE,); FIXTYPES=(TRADE,CTRL,REP,MED,GUARD)
def fit(g):
    p,v,_=score8(g,True); return p-v
g=[list(r) for r in open(init).read().split()]
cs=[(r,c) for r in range(R) for c in range(C) if g[r][c] not in LOCK and g[r][c] not in FIXTYPES]
cur=fit(g); best=(cur,[row[:] for row in g]); t0=time.time()
while time.time()-t0<secs:
    T=max(0.2,T0*(1-(time.time()-t0)/secs))
    (r1,c1),(r2,c2)=random.choice(cs),random.choice(cs)
    a,b=g[r1][c1],g[r2][c2]
    if a==b: continue
    g[r1][c1],g[r2][c2]=b,a
    v=fit(g)
    if v>=cur or random.random()<math.exp((v-cur)/T):
        cur=v
        if v>best[0]: best=(v,[row[:] for row in g])
    else: g[r1][c1],g[r2][c2]=a,b
p,v,d=score8(best[1],True)
open(out+".txt","w").write("\n".join("".join(r) for r in best[1])+"\n")
json.dump({"viol":v,"prod":p,"detail":d},open(out+".json","w"),ensure_ascii=False,indent=1)
print(f"[{out}] viol={v:.0f} prod={p:,.1f} 铁={d['iron']} 电={d['elec']} 幸={d['hap']} 补给={d['sup']}/{d['sup_need']} 载重={d['carry']:.0f} 人口={d['pop']}(需{d['need']}) 仓={d['wh']} 起={d['rest']} 居={d['liv']}")
