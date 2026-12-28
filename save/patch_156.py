# -*- coding: utf-8 -*-
"""把 156 间房的最优布局写入 BinarySaveData_8（从 .bak_before_156 重来）。

结构：
  房间列表 List<ShelterRoomInfo>：_items -> 数组 oid 0x1347
    数组头 0x07 @175810，长度 @175820，元素引用 @175845（34 条 + 空位 30）
    List._size @134626
  房间对象：首间为完整类记录，值 @387820（31 字节）；其后 33 间值 @387860 起，步长 40
    值布局：rid, x, y, level(各 int32), destroyTime(8), 09+物品List引用(5), bIntruded, bAttacked
  房间 m_RoomItems 指向空 List<ItemSaveBase>，22 字节/条，从 615253 起连续 34 条
"""
import os, shutil, struct
from collections import Counter

SAVE = r"C:\Users\博\AppData\LocalLow\ZJoy\Dust to the End\BinarySaveData_8"
BAK = SAVE + ".bak_before_156"

GRID = [
    "TTTTTTTCNDDD",
    "TVTRRRRDDRDD",
    "MTRDDDDDRTRD",
    "DRTRDDDRTVTR",
    "RTVTRDRTVTRD",
    "DRTRDDDRTRDD",
    "DDRDWBWWRWWW",
    "WWXWREERTREE",
    "EEERTRRTVTRE",
    "EERTVTRRTREE",
    "EEERTREEREEE",
    "EEEEREEEEEEE",
    "EEEEEEEEEEEE",
]
RID = {"T": 12, "V": 202, "B": 0, "E": 4, "L": 1, "R": 2, "D": 8, "W": 7,
       "C": 21, "M": 23, "N": 3, "X": 22}

rooms = []
for r, row in enumerate(GRID, start=1):
    assert len(row) == 12
    for c, ch in enumerate(row, start=1):
        rooms.append((RID[ch], r, 13 - c))   # 左右镜像：基地回到 x=7（与原存档一致）
assert len(rooms) == 156
rooms.sort(key=lambda t: (t[0] != 0, t[2], t[1]))
assert rooms[0] == (0, 7, 7)
print("构成", dict(sorted(Counter(r[0] for r in rooms).items())))

d = bytearray(open(BAK, "rb").read())          # 从“只改了铁矿基”的干净状态开始
assert struct.unpack_from("<i", d, 81978)[0] == 3002

DESTROY = bytes.fromhex("ff3f37f47528ca2b")
N_OLD = 34

# 1) 改写现有 34 间：rid / x / y / level=0
offs = [387820 + 40 * k for k in range(N_OLD)]
for o, (rid, x, y) in zip(offs, rooms[:N_OLD]):
    struct.pack_into("<4i", d, o, rid, x, y, 0)

# 2) List._size 34 -> 156
assert struct.unpack_from("<i", d, 134626)[0] == 34
struct.pack_into("<i", d, 134626, 156)

# 3) 数组长度 64 -> 156
assert struct.unpack_from("<i", d, 175820)[0] == 64
struct.pack_into("<i", d, 175820, 156)

# 4) 元素引用：34 条 + 空位 30 -> 156 条（净 +608）
ref_start = 175845
assert d[ref_start:ref_start + 5] == bytes.fromhex("09c81e0000")
assert d[ref_start + 170:ref_start + 172] == bytes.fromhex("0d1e")
NEW_ROOM_ID, NEW_LIST_ID = 0x00E00000, 0x00E10000
refs = bytearray()
for i in range(34):
    refs += b"\x09" + (0x1EC8 + i).to_bytes(4, "little")
for i in range(122):
    refs += b"\x09" + (NEW_ROOM_ID + i).to_bytes(4, "little")
d[ref_start:ref_start + 172] = refs
shift = len(refs) - 172

# 5) 追加 122 间房（插在 EnemyTeamInfo 之前）
room_end = 389171 + shift
assert d[389171 + shift:389171 + shift + 5] == bytes.fromhex("05ea1e0000")
block = bytearray()
for i, (rid, x, y) in enumerate(rooms[N_OLD:]):
    block += b"\x01" + (NEW_ROOM_ID + i).to_bytes(4, "little") + (0x1EC8).to_bytes(4, "little")
    block += struct.pack("<4i", rid, x, y, 0) + DESTROY
    block += b"\x09" + (NEW_LIST_ID + i).to_bytes(4, "little") + b"\x00\x00"
assert len(block) == 122 * 40
d[room_end:room_end] = block
shift2 = len(block)

# 6) 追加 122 个空物品 List（接在现有 34 条之后）
list_end = 615253 + 34 * 22 + shift + shift2
assert d[list_end - 1] == 0 and d[list_end] == 0x0f, d[list_end - 4:list_end + 4].hex(" ")
blk2 = bytearray()
for i in range(122):
    blk2 += b"\x01" + (NEW_LIST_ID + i).to_bytes(4, "little") + (9).to_bytes(4, "little")
    blk2 += b"\x09\xc2\x10\x00\x00" + b"\x00\x00\x00\x00" + b"\x00\x00\x00\x00"
assert len(blk2) == 122 * 22
d[list_end:list_end] = blk2

if len(d) > 1048576:
    del d[1048576:]
d += b"\x00" * (1048576 - len(d))
open(SAVE, "wb").write(d)
print("写入完成，长度", len(d), "内容末位", max(i for i in range(len(d)) if d[i]))

