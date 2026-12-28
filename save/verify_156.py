# -*- coding: utf-8 -*-
"""校验 156 间房是否写对，并把文件截回固定 1MB。"""
import struct
SAVE = r"C:\Users\博\AppData\LocalLow\ZJoy\Dust to the End\BinarySaveData_8"
d = bytearray(open(SAVE, "rb").read())
print("写入后长度", len(d))

# 数据末位（最后一个非零字节）
last = max(i for i in range(len(d)) if d[i] != 0)
print("最后非零字节 @", last)
if len(d) > 1048576:
    del d[1048576:]
    print("已截回", len(d))
    open(SAVE, "wb").write(d)

b = open(SAVE, "rb").read()
print("基地 ID =", struct.unpack_from("<i", b, 81978)[0])

# 数组头 / 长度 / 引用
i = b.find(bytes.fromhex("0747130000000100"))
print("数组头 @", i, "长度 =", struct.unpack_from("<i", b, i + 10)[0])
refs_start = b.find(bytes.fromhex("09c81e0000"), i)
n_refs = 0
p = refs_start
ids = []
while b[p] == 0x09:
    ids.append(int.from_bytes(b[p + 1:p + 5], "little"))
    p += 5
    n_refs += 1
    if n_refs > 200:
        break
print("引用条数", n_refs, "首", hex(ids[0]), "末", hex(ids[-1]))
print("引用之后 8 字节:", b[p:p + 8].hex(" "))
print("List._size =", struct.unpack_from("<i", b, 134626)[0])

# 房间记录：从首间（完整）到 EnemyTeamInfo
DESTROY = bytes.fromhex("ff3f37f47528ca2b")
pos = []
k = b.find(DESTROY)
while k != -1:
    pos.append(k)
    k = b.find(DESTROY, k + 1)
st = set(pos)
best = []
for s in pos:
    chain = [s]
    c = s
    while c + 40 in st:
        c += 40
        chain.append(c)
    if len(chain) > len(best):
        best = chain
first_vals = best[0] - 16
rooms = []
for idx in range(len(best)):
    o = first_vals + 40 * idx
    rooms.append(struct.unpack_from("<4i", b, o))
print("房间数", len(rooms))
from collections import Counter
print("构成", dict(sorted(Counter(r[0] for r in rooms).items())))
coords = [(r[1], r[2]) for r in rooms]
print("坐标唯一", len(set(coords)) == len(coords), "x 范围", min(c[0] for c in coords), max(c[0] for c in coords),
      "y 范围", min(c[1] for c in coords), max(c[1] for c in coords))
print("基地房", [r for r in rooms if r[0] == 0])
print("矿脉", [r for r in rooms if r[0] == 202])
print("等级非零", [r for r in rooms if r[3] != 0][:5])
