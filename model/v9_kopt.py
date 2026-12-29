# -*- coding: utf-8 -*-
"""v9 精确邻域局部搜索：穷举「单格改型 / 两格交换 / 三格轮换」，反复取邻域最优直到不动。

用法:
    python model/v9_kopt.py <init.txt> <out.txt> [秒数] [--k4 采样数]

这就是把 19,220.4 推到 19,264.8 的那一步：退火 / ILS / GA 全部止步于 19,220.4，
而穷举两格交换一步就有 +6.4，再一步 +38.0 —— 随机搜索没采样到这些邻居而已。
"""
import sys, time, itertools, json, random
from v9_score import score, load, dump, R, C

BASE = (6, 5)


def cells_all():
    return [c for c in range(R * C) if divmod(c, C) != BASE]


def apply_move(g, mv):
    if mv[0] == "one":
        _, r, c, t = mv
        g[r][c] = t
    elif mv[0] == "swap":
        _, r1, c1, r2, c2 = mv
        g[r1][c1], g[r2][c2] = g[r2][c2], g[r1][c1]
    elif mv[0] == "rot3":
        _, r1, c1, r2, c2, r3, c3 = mv
        g[r1][c1], g[r2][c2], g[r3][c3] = g[r3][c3], g[r1][c1], g[r2][c2]
    elif mv[0] == "rand":
        _, pos, types = mv
        for (r, c), t in zip(pos, types):
            g[r][c] = t


def best_one(g, p0, cells):
    best = (p0, None)
    for a in cells:
        r, c = divmod(a, C)
        old = g[r][c]
        for t in range(12):
            if t == old:
                continue
            g[r][c] = t
            p, d = score(g, True)
            if d["viol"] == 0 and p > best[0] + 1e-9:
                best = (p, ("one", r, c, t))
            g[r][c] = old
    return best


def best_two(g, p0, cells):
    best = (p0, None)
    for i in range(len(cells)):
        r1, c1 = divmod(cells[i], C)
        for j in range(i + 1, len(cells)):
            r2, c2 = divmod(cells[j], C)
            if g[r1][c1] == g[r2][c2]:
                continue
            g[r1][c1], g[r2][c2] = g[r2][c2], g[r1][c1]
            p, d = score(g, True)
            if d["viol"] == 0 and p > best[0] + 1e-9:
                best = (p, ("swap", r1, c1, r2, c2))
            g[r1][c1], g[r2][c2] = g[r2][c2], g[r1][c1]
    return best


def best_three(g, p0, cells):
    best = (p0, None)
    types = [g[c // C][c % C] for c in cells]
    for i in range(len(cells)):
        for j in range(i + 1, len(cells)):
            if types[i] == types[j]:
                continue
            for k in range(j + 1, len(cells)):
                if types[k] == types[i] or types[k] == types[j]:
                    continue
                r1, c1 = divmod(cells[i], C)
                r2, c2 = divmod(cells[j], C)
                r3, c3 = divmod(cells[k], C)
                a, b, cc = g[r1][c1], g[r2][c2], g[r3][c3]
                for perm in ((cc, a, b), (b, cc, a)):
                    g[r1][c1], g[r2][c2], g[r3][c3] = perm
                    p, d = score(g, True)
                    if d["viol"] == 0 and p > best[0] + 1e-9:
                        best = (p, ("rot3", r1, c1, r2, c2, r3, c3))
                g[r1][c1], g[r2][c2], g[r3][c3] = a, b, cc
    return best


def best_k4_sample(g, p0, cells, n, rng):
    best = (p0, None)
    for _ in range(n):
        pick = rng.sample(cells, 4)
        vals = [g[c // C][c % C] for c in pick]
        if len(set(vals)) < 4:
            continue
        pos = [divmod(c, C) for c in pick]
        for s in range(1, 4):
            new = [vals[(i + s) % 4] for i in range(4)]
            for (r, c), t in zip(pos, new):
                g[r][c] = t
            p, d = score(g, True)
            if d["viol"] == 0 and p > best[0] + 1e-9:
                best = (p, ("rand", pos, list(new)))
            for (r, c), t in zip(pos, vals):
                g[r][c] = t
    return best


def main():
    init, outp = sys.argv[1], sys.argv[2]
    tlim = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 900.0
    k4 = 0
    if "--k4" in sys.argv:
        k4 = int(sys.argv[sys.argv.index("--k4") + 1])
    rng = random.Random(7)
    g = load(init)
    p, d = score(g, True)
    print(f"起点 {p:,.1f}  raw={d['raw']} 幸福={d['hap']} 载重={d['carry']} 违规={d['viol']}", flush=True)
    cells = cells_all()
    dl = time.time() + tlim
    while time.time() < dl:
        p, d = score(g, True)
        bp, mv = best_one(g, p, cells)
        if mv is None:
            bp, mv = best_two(g, p, cells)
        if mv is None:
            bp, mv = best_three(g, p, cells)
        if mv is None and k4:
            bp, mv = best_k4_sample(g, p, cells, k4, rng)
        if mv is None:
            print("单格/两格/三格邻域已无改进", flush=True)
            break
        apply_move(g, mv)
        p, d = score(g, True)
        print(f"{mv[0]:>5} → {p:,.1f}  raw={d['raw']} 幸福={d['hap']} 载重={d['carry']} "
              f"铁={d['iron']} 电={d['pow']} 起={d['liv']} 餐={d['rest']} 仓={d['wh']}", flush=True)
    p, d = score(g, True)
    dump(g, outp)
    json.dump(d, open(outp.rsplit(".", 1)[0] + ".json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"最终 {p:,.1f} → {outp}", flush=True)


if __name__ == "__main__":
    main()
