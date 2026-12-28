# -*- coding: utf-8 -*-
"""在 data.unity3d 里找本地化文本，定位 Room_name20/22/24 等的中文名。"""
import UnityPy

env = UnityPy.load(r"C:\Program Files (x86)\Steam\steamapps\common\Dust to the End\d2e_Data\data.unity3d")
found = []
for obj in env.objects:
    if obj.type.name not in ("TextAsset", "MonoBehaviour"):
        continue
    try:
        d = obj.read()
        name = getattr(d, "m_Name", "") or getattr(d, "name", "")
        raw = getattr(d, "m_Script", None)
        if raw is None:
            raw = getattr(d, "script", None)
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        if not raw:
            continue
        if b"Room_name20" in raw or b"Room_name22" in raw:
            found.append((str(name), raw))
    except Exception:
        continue

print("命中对象", len(found), [f[0] for f in found][:6])
for name, raw in found[:2]:
    txt = raw.decode("utf-8", "ignore")
    for key in ("Room_name20", "Room_name22", "Room_name24", "Room_name23", "Room_name101"):
        i = txt.find(key)
        print(key, "->", txt[i:i + 120].replace("\n", " | ") if i >= 0 else "无")
    j = txt.find("禁闭")
    print("禁闭 ->", txt[j - 80:j + 80].replace("\n", " | ") if j >= 0 else "无")
