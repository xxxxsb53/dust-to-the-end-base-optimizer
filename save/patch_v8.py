# -*- coding: utf-8 -*-
"""把 v9（19,264.8 件/月，基地钉在存档 (7,7)、矿脉可自由摆放）写进存档 1。

做法与 patch_v4c.py 一致：只改 156 条 ShelterRoomInfo 的 rid/x/y/level，
不动 _size、数组、引用区、物品列表。永远从 .bak_before_v8 读起（幂等，可反复重写）。

用法:
    python save/patch_v8.py                                   # 默认存档 1
    set D2E_SAVE=...\\BinarySaveData_2 && python save/patch_v8.py
改存档不需要关游戏（本作没有自动存档），写完回游戏重开/读档即生效。
"""
import struct, shutil, os, sys
from collections import Counter

SAVE = os.environ.get(
    "D2E_SAVE",
    os.path.join(os.environ.get("USERPROFILE", ""),
                 r"AppData\LocalLow\ZJoy\Dust to the End\BinarySaveData_1"))
BAK = SAVE + ".bak_before_v8"
N = 156

GRID = [
    "CWNWXRRRLRRM",
    "WLWLRLTLRTRG",
    "XRLRLWLWLRLR",
    "RTRLWLTLWLTL",
    "RRLRLTVTLWLW",
    "RTWLTRTLRLWX",
    "XRLTRBRWLWLR",
    "CRTRTRTLWLWR",
    "RTVTVTRTLTLX",
    "EEEEEVTVTVTR",
    "EEEEEEEEEEEE",
    "EEEEEEEEEEEE",
    "EEEEEEEEEEEE",
]
RID = {"T": 12, "V": 202, "B": 0, "E": 4, "L": 1, "R": 2, "D": 8, "W": 7,
       "C": 21, "M": 23, "N": 3, "X": 22, "G": 5, "J": 20, "S": 9}
NAME = {0: "基地", 1: "起居", 2: "餐厅", 3: "医务", 4: "电力", 5: "警卫", 7: "仓库",
        8: "宿舍", 9: "工棚", 12: "铁房", 20: "禁闭", 21: "控制", 22: "交易",
        23: "维修", 202: "矿脉"}

rooms = []
for r, row in enumerate(GRID):
    assert len(row) == 12, row
    for c, ch in enumerate(row):
        rooms.append((RID[ch], r + 1, 12 - c))     # x=行+1, y=12-列
assert len(rooms) == 156
assert len(set((x, y) for _, x, y in rooms)) == 156
base = [(x, y) for rid, x, y in rooms if rid == 0]
assert base == [(7, 7)], base
print("目标构成:", {NAME.get(k, k): v for k, v in sorted(Counter(r[0] for r in rooms).items())})

# ---- 备份（只做一次）----
if not os.path.exists(BAK):
    shutil.copy2(SAVE, BAK)
    print("已备份 →", BAK)
assert os.path.getsize(BAK) == 1048576, os.path.getsize(BAK)
d = bytearray(open(BAK, "rb").read())


# ---- 定位 156 条记录的连续值区（40 字节步长）----
def ok(p):
    if p < 0 or p + 16 > len(d):
        return None
    rid, x, y, lv = struct.unpack_from("<4i", d, p)
    if 0 <= rid <= 210 and 1 <= x <= 13 and 1 <= y <= 12 and 0 <= lv <= 3:
        return (rid, x, y, lv)
    return None


VAL = None
p = 300000
while p < len(d) - 40 * 156:
    if ok(p):
        n = 1
        while ok(p + 40 * n):
            n += 1
        if n == N:
            VAL = p
            break
        p += 40 * n if n > 1 else 1
    else:
        p += 1
assert VAL is not None, "找不到 156 条连续房间记录"
old = [struct.unpack_from("<4i", d, VAL + 40 * k) for k in range(N)]
print("值区起点 %d | 现有构成 %s" % (VAL, {NAME.get(k, k): v for k, v in sorted(Counter(r for r, *_ in old).items())}))
assert len(set((x, y) for _, x, y, _ in old)) == N

# ---- 写入 ----
for k, (rid, x, y) in enumerate(rooms):
    struct.pack_into("<4i", d, VAL + 40 * k, rid, x, y, 0)
out = bytes(d)
assert len(out) <= 1048576
out = out + b"\x00" * (1048576 - len(out))
open(SAVE, "wb").write(out)
print("写入完成，字节数", len(out))

# ---- 回读校验 ----
d2 = open(SAVE, "rb").read()
got = [struct.unpack_from("<4i", d2, VAL + 40 * k) for k in range(N)]
coord = [(x, y) for _, x, y, _ in got]
cnt = Counter(r for r, *_ in got)
checks = [
    ("文件 1048576 字节", len(d2) == 1048576),
    ("156 条", len(got) == N),
    ("坐标唯一", len(set(coord)) == N),
    ("铺满 x1-13 / y1-12", set(x for x, _ in coord) == set(range(1, 14)) and set(y for _, y in coord) == set(range(1, 13))),
    ("基地 1 间且在 (7,7)", cnt[0] == 1 and (7, 7) in coord),
    ("铁房 22", cnt[12] == 22),
    ("电力 41", cnt[4] == 41),
    ("起居 29", cnt[1] == 29),
    ("餐厅 31", cnt[2] == 31),
    ("仓库 16", cnt[7] == 16),
    ("矿脉 6", cnt[202] == 6),
    ("交易所 5", cnt[22] == 5),
    ("控制 2", cnt[21] == 2),
    ("维修/医务/警卫 各 1", cnt[23] == 1 and cnt[3] == 1 and cnt[5] == 1),
    ("无宿舍/工棚/禁闭", cnt[8] == 0 and cnt[9] == 0 and cnt[20] == 0),
    ("level 全 0", all(lv == 0 for *_, lv in got)),
    ("基地ID 未动", struct.unpack_from("<i", d2, 81978)[0] == struct.unpack_from("<i", d, 81978)[0]),
]
okall = True
for name, f in checks:
    print(("  ✓ " if f else "  ✗ ") + name)
    okall = okall and f
print("构成:", {NAME.get(k, k): v for k, v in sorted(cnt.items())})
print("基地:", [(x, y) for r, x, y, _ in got if r == 0],
      " 矿脉:", sorted((x, y) for r, x, y, _ in got if r == 202))
print("总体:", "全部通过，回游戏读档即可" if okall else "有失败项，用 .bak_before_v8 回滚")
sys.exit(0 if okall else 1)
