# -*- coding: utf-8 -*-
"""把 8 号存档的主矿从金矿改成铁矿：基地 ID 3007 -> 3002，并把现有矿房/矿脉统一改成铁。
仅改动定长记录里的 4 字节字段，先在 .bak 备份。"""
import os, shutil, struct

SAVE = r"C:\Users\博\AppData\LocalLow\ZJoy\Dust to the End\BinarySaveData_8"
BAK = SAVE + ".bak_before_iron"

d = bytearray(open(SAVE, "rb").read())
base_off = 81978
cur = struct.unpack_from("<i", d, base_off)[0]
print("基地 ID @%d = %d" % (base_off, cur))
if cur != 3007:
    raise SystemExit("基地 ID 不是 3007（金矿），已终止")

# 定位房间记录：destroyTime 常量步长 40 的链
pat = bytes.fromhex("ff3f37f47528ca2b")
pos = []
i = d.find(pat)
while i != -1:
    pos.append(i); i = d.find(pat, i + 1)
st = set(pos)
best = []
for s in pos:
    chain = [s]; c = s
    while c + 40 in st:
        c += 40; chain.append(c)
    if len(chain) > len(best): best = chain
first = best[0] - 16
rooms = []
for k in range(len(best)):
    o = first + 40 * k
    rid, x, y, lv = struct.unpack_from("<4i", d, o)
    rooms.append((o, rid, x, y, lv))
print("房间记录 %d 条，起点 %d" % (len(rooms), first))

if not os.path.exists(BAK):
    shutil.copy2(SAVE, BAK)
    print("已备份 ->", BAK)

struct.pack_into("<i", d, base_off, 3002)
chg = 0
for o, rid, x, y, lv in rooms:
    if rid == 200:              # 铜矿脉 -> 铁矿脉 202
        struct.pack_into("<i", d, o, 202); chg += 1
    elif rid in (10, 11):       # 铜/金矿房 -> 铁矿房 12
        struct.pack_into("<i", d, o, 12); chg += 1
print("基地 ID 3007 -> 3002；房间类型改动 %d 条" % chg)
open(SAVE, "wb").write(d)

# 校验
b2 = open(SAVE, "rb").read()
print("读回基地 ID =", struct.unpack_from("<i", b2, base_off)[0])
cnt = {}
for k in range(len(best)):
    rid = struct.unpack_from("<i", b2, first + 40 * k)[0]
    cnt[rid] = cnt.get(rid, 0) + 1
print("读回房间构成:", dict(sorted(cnt.items())))
