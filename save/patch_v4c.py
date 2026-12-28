# -*- coding: utf-8 -*-
"""v4 写入（按基地房间定位）：先找到 base 房间值区 (0,7,7,0)，156 条记录以 40 步长紧随其后。
只改 rid/x/y/level，不动 _size、数组、引用区、物品列表。
"""
import struct, shutil, sys, os, re
from collections import Counter

SAVE = r"C:\Users\博\AppData\LocalLow\ZJoy\Dust to the End\BinarySaveData_8"
BAK = SAVE + ".bak_before_v4"
N = 156

GRID = [
    "JXJJTTTCNJDJ",
    "TVTXRRRDDRDD",
    "MTRDDDDDRTRD",
    "DRTRDDDRTVTR",
    "RTVTRDRTVTRD",
    "DRTRDDDRTRDD",
    "DDRDWBXXRWWW",
    "WWXWRJJRTREE",
    "EEERTRRTVTRE",
    "EERTVTRRTREE",
    "EEERTREEREEE",
    "EEEEREEEEEEE",
    "EEEEEEEEEEEE",
]
RID = {"T": 12, "V": 202, "B": 0, "E": 4, "R": 2, "D": 8, "W": 7,
       "C": 21, "M": 23, "N": 3, "X": 22, "J": 20}

rooms = []
for r, row in enumerate(GRID, start=1):
    assert len(row) == 12
    for c, ch in enumerate(row, start=1):
        rooms.append((RID[ch], r, 13 - c))
assert len(rooms) == 156
rooms.sort(key=lambda t: (t[0] != 0, t[2], t[1]))
assert rooms[0] == (0, 7, 7)

d = bytearray(open(SAVE, "rb").read())

# ---- 定位：第一个是基地房 (0,7,7,0)，其后每 40 字节一间 ----
anchor = [m.start() for m in re.finditer(re.escape(b"ShelterRoomInfo"), d)]
cands = [p for p in range(min(anchor) if anchor else 380000, min(len(d) - 6400, 400000))
         if d[p - 5] == 0x01 and struct.unpack_from("<4i", d, p) == (0, 7, 7, 0)]
if not cands:
    print("中止：找不到基地房间值区")
    sys.exit(1)
VAL = cands[0]
old = [struct.unpack_from("<4i", d, VAL + 40 * k) for k in range(N)]
bad = [k for k, (r, x, y, lv) in enumerate(old)
       if not (0 <= r <= 210 and 1 <= x <= 13 and 1 <= y <= 12 and lv <= 3)]
uniq = len(set((x, y) for _, x, y, _ in old))
print("房间值区起点 %d | 解码异常 %s | 坐标唯一 %d" % (VAL, bad[:5], uniq))
print("基地ID(81978)=%d _size(134626)=%d 数组长度(175820)=%d" %
      (struct.unpack_from("<i", d, 81978)[0],
       struct.unpack_from("<i", d, 134626)[0],
       struct.unpack_from("<i", d, 175820)[0]))
if bad or uniq != N:
    print("中止：现有房间区解码不符预期")
    sys.exit(1)
print("现状构成：", dict(sorted(Counter(r for r, *_ in old).items())))

if not os.path.exists(BAK):
    shutil.copy2(SAVE, BAK)
    print("已备份 →", BAK)

for k, (rid, x, y) in enumerate(rooms):
    struct.pack_into("<4i", d, VAL + 40 * k, rid, x, y, 0)
open(SAVE, "wb").write(bytes(d))
print("写入完成")

# ---- 回读校验 ----
d2 = open(SAVE, "rb").read()
got = [struct.unpack_from("<4i", d2, VAL + 40 * k) for k in range(N)]
coord = [(x, y) for _, x, y, _ in got]
cnt = Counter(r for r, *_ in got)
checks = [
    ("文件仍 1MB", len(d2) == 1048576),
    ("基地值区未移位", d2[VAL - 5] == 0x01 and struct.unpack_from("<4i", d2, VAL) == (0, 7, 7, 0)),
    ("基地ID 3002", struct.unpack_from("<i", d2, 81978)[0] == 3002),
    ("_size 156", struct.unpack_from("<i", d2, 134626)[0] == 156),
    ("数组长度 156", struct.unpack_from("<i", d2, 175820)[0] == 156),
    ("156 间", len(got) == N),
    ("坐标唯一", len(set(coord)) == N),
    ("铺满 x1-13/y1-12", set(x for x, _ in coord) == set(range(1, 14)) and set(y for _, y in coord) == set(range(1, 12))),
    ("level 全0", all(lv == 0 for *_, lv in got)),
    ("基地1 且(7,7)", cnt[0] == 1 and (7, 7) in coord),
    ("矿脉6", cnt[202] == 6),
    ("铁房24", cnt[12] == 24),
    ("电力41", cnt[4] == 41),
    ("宿舍26", cnt[8] == 26),
    ("餐厅36", cnt[2] == 36),
    ("仓库7", cnt[7] == 7),
    ("交易所5", cnt[22] == 5),
    ("禁闭室7", cnt[20] == 7),
    ("控制/维修/医务 各1", cnt[21] == 1 and cnt[23] == 1 and cnt[3] == 1),
]
ok = True
for name, f in checks:
    print(("  ✓ " if f else "  ✗ ") + name)
    ok = ok and f
print("构成：", dict(sorted(cnt.items())))
print("矿脉", sorted((x, y) for r, x, y, _ in got if r == 202))
print("交易所", sorted((x, y) for r, x, y, _ in got if r == 22))
print("禁闭室", sorted((x, y) for r, x, y, _ in got if r == 20))
print("总体：", "全部通过" if ok else "有失败项，用 .bak_before_v4 回滚")
