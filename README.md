# 《尘末》基地布局拓扑优化器与存档改写工具

**Dust to the End · Base Layout Optimizer & Save Editor**

把「基地怎么摆最赚」从经验题变成工程题：规则由配置表 + 反汇编逆向确证，布局由评分器 + 退火搜索求解，结果可直接写进存档，并带 15 项回读校验和回滚备份。

---

## 结果先看

| 方案 | 构成（156 格满格） | 月产量 | 货值 | 说明 |
|---|---|---|---|---|
| v3 | 28 铁房 / 43 电力室 / 28 宿舍 / 37 餐厅 / 9 仓库 / 1 交易所 | **8960 件** | 779,520 | 达成解析上界 **100%** |
| v4 | 24 铁房 / 41 电力室 / 26 宿舍 / 36 餐厅 / 7 仓库 / 5 交易所 / 7 禁闭室 | **7850 件** | 682,950 | 上界 8180，达成 96.0%；安全 103 |
| **v8** | 22 铁房 / 41 电力室 / 29 起居 / 31 餐厅 / 16 仓库 / 5 交易所 / 2 控制 / 维修·医务·警卫·基地各 1 / 6 矿脉 | **19,084 件** | **1,660,273** | **零余量**：只取需求表硬下限、载重 ≥ 月产量、仓库不设上限、幸福含 +5 |

v4 的构成来自「交易所满配 5 座 + 安全值 ≥100」的追加需求：交易所每座 −5 安全、−5 电、占 1 人，禁闭室每座 +4 安全但会对其相邻所有房间 −1 幸福，因此 7 座禁闭室必须集中摆放。

```
v4 布局（13 行 × 12 列，游戏内为 13 列 × 12 行，写入时 x=行号、y=13−列号）
JXJJTTTCNJDJ
TVTXRRRDDRDD
MTRDDDDDRTRD
DRTRDDDRTVTR
RTVTRDRTVTRD
DRTRDDDRTRDD
DDRDWBXXRWWW
WWXWRJJRTREE
EEERTRRTVTRE
EERTVTRRTREE
EEERTREEREEE
EEEEREEEEEEE
EEEEEEEEEEEE
```
`T` 铁房12 · `V` 矿脉202 · `B` 基地0 · `E` 电力室4 · `R` 餐厅2 · `D` 宿舍8 · `W` 仓库7 · `X` 交易所22 · `J` 禁闭室20 · `C` 控制室21 · `M` 维修车间23 · `N` 医务室3

### v8：零余量口径下的当前最优（19,084 件/月）

口径按需求表逐条取硬下限，不再乘任何安全系数：补给、出勤、载重三个 margin 全部 1.00；**载重必须 ≥ 月产量**（绑定约束，不是软罚）；仓库数量不设上限；幸福 +5（性别平衡实机对账值）保留，幸福不封顶、仅 <0 归零。

```
v8 布局（13 行 × 12 列，写入存档时 x=行号、y=13−列号）
XXXXXCCMNGWB
WRRRWRRRRRTR
LWLTLRLTLRLR
WLWLTLWLWLRL
RTLWLRLWLRLR
TRTLWLTLWLWL
RTRTRWLWLWLR
RRLRLRTRTLTR
RTRTRTLTVTVT
EVTVTVTVEEEE
EEEEEEEEEEEE
EEEEEEEEEEEE
EEEEEEEEEEEE
```
`E` 电力41 · `T` 铁房22 · `L` 起居29 · `R` 餐厅31 · `W` 仓库16 · `V` 矿脉6 · `X` 交易5 · `C` 控制2 · `M` 维修1 · `N` 医务1 · `G` 警卫1 · `B` 基地1（`D` 宿舍 0 间）

指标分解：满 156 格、违规 0；raw 6,840 = 22×260 + 70×16（铁房贴脉）；幸福 279 = 65（基地 60 + 性别 5）+ 2×29 + 3×30（铁-起）+ 2×34（铁-起/居）− 2×1；出勤率 1.00（人口 121 = 需工 110 + 占岗 10，可用 111）；载重 19,150 = 300 + 100×22 + 600×16 + 150×47（仓库贴住宅 47 处）；电力刚好 0；补给 485/484。
月产 19,083.6 → 19,084 件，×87 = 1,660,273。
追高结论：退火 / 贪心 ILS / 定向搬迁 / 计数守恒换位退火 / 长时退火 / 成套配比等 9 类方法十余组均止步于此；理论上限约 21,700，剩余空间要靠「16 座仓库全部贴满 4 户」与「幸福再 +38」，两者抢同一批邻接位。详见 `docs/08-v8布局报告_19084.md`。

---

## 游戏机制（逆向结论，全部可验证）

- **只算 4 邻接**（上下左右，不含斜角）
- **产量** = `Σ(矿房基础产量 + 70×邻接矿脉数) × min(1, (人口−职员)/需工) × 幸福/100`
- **剩余电力 < 0 时产量直接归 0**（不是线性衰减）
- **效果可叠加、不去重**：一间矿房 4 邻接全是脉 → +4×70
- **幸福是全局乘数**：掉 1 点等于掉 1% 收入，所以必须拉满 100 并设成硬约束
- **上限字段 `MaxNum` 是硬约束**：交易所 5、控制室 5、禁闭室 9999
- **安全**：基地 +100，交易所 −5/座，禁闭室 +4/座

> 详细推导与证据文件见 `docs/00-AI复现手册.md` 与 `docs/02-游戏机制.md`。

---

## 快速开始

```bash
# 1) 求解（输出网格与全部指标，含解析上界对照）
python model/run8.py            # v4：5 交易所 + 7 禁闭室
python model/run7.py            # v3：1 交易所（历史上界解）

# v8：零余量口径（载重 ≥ 月产量）
export D2E_CARRY=bind                       # 默认即 bind；soft 只按库存峰值算载重
python model/run_v8.py 400 0 out/a.txt                 # 纯退火 <秒> <seed> <输出网格>
python model/solve_v8d.py data/layout_v8.txt 600 1 out/b.txt   # 配比层大邻域 + 计数守恒换位退火（本轮唯一有效突破手段）
python model/polish8.py out/b.txt 900 2 20 out/c.txt     # 长时换位退火精修 <init> <秒> <seed> <T0> <输出>
python model/draw_v8.py data/layout_v8.txt layout_v8.png  # 出中文布局图

# 2) 看某个布局的指标分解（幸福 / 电力 / 补给 逐项）
python tools/hap_breakdown.py

# 3) 写进存档（改前自动备份为 .bak_before_v4）
python save/patch_v4c.py
```

依赖：`python 3.10+`；提取本地化房名需要 `UnityPy`。

---

## 目录

```
docs/
  00-AI复现手册.md       ← 给「另一个 AI」的总流程（8 阶段 / 参数化 / 扩写配方）
  07-存档修改手册.md     ← 字节布局、操作流程、校验、回滚
  08-v8布局报告_19084.md ← v8 口径表、最优解构成推导、边际分析、9 类追高实验记录
  09-项目复盘.md         ← 项目复盘：决策链、翻车与代价、沉淀
  layout_v8_19084.png    ← v8 最优布局图
model/
  base_model.py          评分器 + 罚函数（全部字段）
  base_model6.py         6 矿脉构造 + 脉位搜索
  base_model7.py         块移动 + 原子捆包（跨越「中间态不可行」的谷地）
  base_model8.py         v4：交易所满配 + 禁闭室 + 安全硬约束
  base_model10.py        v6 评分器（规则注释最全，警卫/工棚/禁闭室 + 仓库贴铁房耗电）
  model_v8.py            ★ v8 评分器：零余量、仓库无上限、幸福含 +5、D2E_CARRY=bind/soft
  run_v8.py              纯退火求解（随机起步）
  solve_v8.py            贪心 + 扰动 ILS
  solve_v8b.py           +矿脉/仓库互换扰动
  solve_v8c.py           定向搬迁 + 贪心修复
  solve_v8d.py           配比层大邻域 + 计数守恒换位退火
  solve_v8e.py           局部重铺 ruin & recreate
  polish8.py             长时换位退火精修
  grow8.py               房簇整体落地
  exp8c.py               成套配比实验（证明 25/23 铁房不可行）
  draw_v8.py             网格 → 中文布局图（顺便打印 score8 指标）
  run7.py / run8.py      求解主流程
  run8b.py               配比可行性检验（25 铁房为什么到不了）
  verify_final.py        独立复核
save/
  patch_ironbase.py      基地 ID / 矿脉 ID 改写
  patch_156.py           房间数扩容 34 → 156（_size + 数组 + 引用区 + 物品列表）
  patch_v4c.py           156 间原地重排（自动定位，抗存盘移位）
  verify_156.py          回读校验
tools/
  extract_room_names.py  UnityPy 从 data.unity3d 提取 rid ↔ 中文名
  hap_breakdown.py       幸福/电力/补给分项拆解
data/
  layout_v4.txt          当前最优布局
  layout_v8.txt          v8 最优布局（19,084 件/月）
  layout_v8.json         v8 全部指标（prod/幸福/电力/载重/人口/配比）
  room_names.csv         rid ↔ 中文名 ↔ 关键参数
```

---

## 适用版本与免责声明

- 仅适用于**单机存档自用**；改前必须备份，改完进游戏核对面板数值。
- 存档偏移**不是固定的**：玩家每存一次盘，尾部区块长度变化会导致房间区整体平移。本仓库的脚本一律**自动定位**（找唯一的基地房 `(0,7,7,0)`），但游戏大版本更新后仍可能失效。
- 本仓库不含游戏本体资源、不含存档文件、不含配置表原件；`data/room_names.csv` 为复现所需的兼容性对照。

## License

MIT
