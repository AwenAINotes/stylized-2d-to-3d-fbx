<div align="right">
  <a href="./README.md">English</a> | <strong>简体中文</strong>
</div>

<div align="center">

# Stylized 2D-to-3D FBX 管线（AI Agent 技能）

**100% 本地零算力费用：将 2D 游戏原画高保真还原为风格化 3D 外链贴图 FBX 游戏资产的完整 AI Agent 技能与 Blender/Python 工具箱。**

[![License: MIT](https://img.shields.io/badge/License-MIT-2563EB?style=flat-square)](./LICENSE)
[![Blender](https://img.shields.io/badge/Blender-4.2%20LTS-E87D0D?style=flat-square&logo=blender&logoColor=white)](https://www.blender.org/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Engine](https://img.shields.io/badge/Engines-RPG%20Developer%20Bakin%20%7C%20UE5%20%7C%20Unity%20%7C%20Godot-7C3AED?style=flat-square)](#支持的游戏引擎)
[![Author](https://img.shields.io/badge/X-@AwenAINotes-111111?style=flat-square&logo=x&logoColor=white)](https://x.com/AwenAINotes)

</div>

---

## 实测效果展示（2D 原画 vs 空白场景重导 3D FBX）

以下全部 3D 资产均通过本技能在 **100% 本地环境（无云端图生 3D GPU 费用）**下，基于 Blender 程序化硬表面建模 + 共享 2K [FreeStylized](https://freestylized.com/) 风格化外链 PBR 贴图生成，并通过**空白场景 FBX 自动重导与 Cycles 影棚渲染质检**（外链贴图缺失数 `missing_textures == 0`）。

### 建筑与栅栏
![建筑与栅栏 2D vs 3D 对比](./assets/showcase_buildings.jpg)

### 户外核心道具
![核心道具组 2D vs 3D 对比](./assets/showcase_props.jpg)

<details>
<summary><strong>室内家具与小道具（14 件资产完整对比 — 点击展开）</strong></summary>

![室内家具与道具 2D vs 3D 对比](./assets/showcase_interior_furniture.jpg)

</details>

---

## 外部报道与独立实测

- **[Gogashare](https://gogashare.com/en/news/stylized-2d-to-3d-fbx-local-skill-20261226/)** 实测了贴图生成、FBX 导出与空白场景重导流程：单个木箱导出仅 `22,764 bytes`，外链贴图缺失数为 `0`。
- **[GameSlash](https://gameslash.app/en/item/build-a-3d-house-from-2d-art-in-blender-and-check-the-fbx-for-missing-textures-5bf6cdf1)** 在 Blender 4.3.2 下独立验证了外链贴图缺失检测机制（贴图完整时缺失 `0`，移走一张贴图后准确检出缺失 `1`）。

---

## 为什么打造这套管线？

现有的开源图生 3D 模型（如 Hunyuan3D / TripoSR）在处理硬表面建筑与结构道具时，经常产出融化泥塑网格、糊面贴图、杂乱拓扑，且消耗云端算力。

本技能沉淀了一套确定性高、可直接进引擎落地的本地生产闭环：

```mermaid
flowchart LR
    A["1. 2D 原画审图<br/>尺寸与结构拆解"] --> B["2. FreeStylized 2K<br/>共享风格化 PBR 贴图库"]
    B --> C["3. Blender 4.2 CLI<br/>程序化硬表面精建 +<br/>世界米制盒投影 UV"]
    C --> D["4. 轻量化外链 FBX 导出<br/>相对路径贴图<br/>（含 Bakin .def 与着色器）"]
    D --> E["5. 空白场景自动重导<br/>影棚渲染 & 2D/3D 质检"]
    E -- "发现穿模/色偏" --> C
    E -- "质检通过 (missing=0)" --> F["可直接进引擎的游戏资产"]
```

### 核心工程特性
- **彻底告别泥塑网格**：内置硬表面程序化建模原语（带倒角长方体 `add_box`、圆木柱 `add_pole`、沿曲线圆管 `add_tube_along_curve`、中空车削器皿 `add_lathe_pot`、叠压立体筒瓦 `add_stepped_tile_row`），结构锐利、面数可控。
- **高像素密度 + 极小文件体积**：采用**世界米制三向盒投影 UV (`tile_m ≈ 0.8~1.5m`)** 配合 2K 无缝平铺外链贴图，近景锐度较单张 2K 烘焙图集提升 10 倍，且同场景全部模型共享同一份 `textures/` 目录。
- **纯标准外链 FBX**：仅用引擎通用的标准 `Principled BSDF`，`embed_textures=False`、`path_mode="RELATIVE"`，零 Blender 私有节点。
- **深度适配 RPG Developer Bakin**：
  - 自动输出无损 PNG 三件套（`_albedo.png`、`_normal.png` 以及按 `R=自发光 / G=粗糙度 / B=金属度 / A=高光` 打包的四通道 `_mask.png`），并内置实时引擎户外 sRGB 明度抬升校准，防止老木与青石在实时日光下发死黑。
  - 自动三角化、开启切线空间（`use_tspace=True`），并按官方 Unix LF 字节格式生成伴随 `.def` 材质定义文件。
  - 附带定制手绘风格化 PBR 着色器（[`Awen_stylized_pbr.cg`](./resources/bakin_shader/Awen_stylized_pbr.cg)）：支持柔光包裹漫反射、冷暖阴影不死黑、天空地面半球补光与柔和边缘轮廓光。
- **自动化闭环质检**：每个导出后的 `.fbx` 都会在彻底空白的 Blender 场景中重导校验外链贴图是否完整，自动影棚渲染并拼合总览表与 2D-vs-3D 对比图。

---

## v0.2 架构演进：4-Agent 工作流与 Grok 集成

`v0.1.0` 已交付上述本地单 Agent 技能与完整 Blender/Python 执行工具箱。在正在推进的 `v0.2` 中，我们将整条管线拆分为围绕单一不可变 [`asset_spec.json`](./examples/asset_spec.example.json)（[JSON Schema 契约](./schemas/asset_spec.schema.json)）协作的 **4-Agent 工作流**：

```mermaid
flowchart LR
    C["2D 游戏原画"] --> A1["1. Breakdown Agent<br/>结构与规格拆解"]
    A1 -- "单次写入" --> S[("不可变 asset_spec.json")]
    S -- "只读消费" --> A2["2. Texture Agent<br/>prepare_freestylized_textures.py"]
    S -- "只读消费" --> A3["3. Script Agent<br/>blender_pbr_fbx_kit.py"]
    A2 --> A3
    A3 --> A4["4. Executor / QC Agent<br/>verify_fbx_qc.py"]
    S -- "只读消费" --> A4
    A4 -- "质检不通过 (retry ≤ max_retries)" --> A3
    A4 -- "质检通过 (missing_textures=0)" --> OUT["可直接进引擎的 FBX 资产"]
```

| Agent 角色 | 核心职责 | `asset_spec.json` 权限 | 对应仓库模块与产物 |
| :--- | :--- | :--- | :--- |
| **1. Breakdown Agent** | 审视 2D 原画，确定米制尺寸、模块化部件、材质 Key 与 QC 阈值。 | **单次写入** | [`examples/asset_spec.example.json`](./examples/asset_spec.example.json)、[`schemas/asset_spec.schema.json`](./schemas/asset_spec.schema.json) |
| **2. Texture Agent** | 按调色盘生成共享外链 2K PBR 或 Bakin 四通道 RGBA 遮罩贴图集。 | **只读** | [`scripts/prepare_freestylized_textures.py`](./scripts/prepare_freestylized_textures.py)、[`examples/sample_palette.json`](./examples/sample_palette.json) |
| **3. Script Agent** | 编写 Blender 硬表面程序化建模脚本、世界米制盒投影 UV、外链 FBX 导出与 Bakin `.def`。 | **只读** | [`scripts/blender_pbr_fbx_kit.py`](./scripts/blender_pbr_fbx_kit.py)、[`resources/bakin_shader/`](./resources/bakin_shader/) |
| **4. Executor / QC Agent** | 后台运行导出、空白场景重导校验 `missing_textures == 0`、影棚渲染并将缺陷打回 Script Agent 迭代。 | **只读** | [`scripts/verify_fbx_qc.py`](./scripts/verify_fbx_qc.py) |

### Grok 如何驱动 v0.2

- **Grok Bot**：串联并调度 4 个 Agent 的工作流交接、状态校验与失败重试闭环。
- **Grok Build**：加速 `bpy` 程序化建模原语、引擎导出模块与自动化质检规则的快速迭代。
- **Grok API**：驱动 2D 原画视觉拆解生成通过 Schema 校验的 `asset_spec.json`、自动化 2D-vs-3D 质检反馈与批量资产生成实验。

所有架构演进笔记、实战踩坑与可复现工作流均持续公开发布在 [@AwenAINotes](https://x.com/AwenAINotes)，供更多独立游戏开发者参考。

### 开发路线图 (Roadmap)

- [x] **v0.1.0** — 100% 本地离线硬表面管线（`prepare_freestylized_textures.py`、`blender_pbr_fbx_kit.py`、`verify_fbx_qc.py`、Bakin `.def` 与定制 `.cg` 着色器、2D/3D 实测展示）
- [x] **v0.2-alpha** — 4-Agent 工作流架构设计、不可变 [`asset_spec.example.json`](./examples/asset_spec.example.json) 与 [`asset_spec.schema.json`](./schemas/asset_spec.schema.json) 契约
- [ ] **v0.2** — 支持 Schema 校验的 Breakdown / Texture / Script / Executor-QC 独立执行器
- [ ] **v0.2** — 接入 Grok Bot 编排与 Grok API 自动拆解及闭环 QC 反馈
- [ ] **v0.2** — 端到端可复现样例资产与面向独立游戏开发者的公开工作流笔记

---

## 支持的游戏引擎

| 目标模式 | 适配引擎 | 输出贴图规范 | 附加能力 |
| :--- | :--- | :--- | :--- |
| `--target standard` | Blender、UE5、Unity、Godot | `T_<Key>_BaseColor.jpg` / `_Normal.jpg` / `_Roughness.jpg` | 纯标准 `Principled BSDF`，相对外链路径 |
| `--target bakin` | **RPG Developer Bakin** | `T_<Key>_albedo.png` / `_normal.png` / 四通道 `_mask.png` | 自动三角化、`use_tspace=True`、`.def` 自动生成、定制 `.cg` 着色器 |

---

## 仓库目录结构

```text
stylized-2d-to-3d-fbx/
├── SKILL.md                                  # AI Agent 标准技能规范与执行流程
├── README.md                                 # 英文文档
├── README_CN.md                              # 简体中文文档
├── requirements.txt                          # 系统 Python 依赖（Pillow、NumPy）
├── examples/
│   ├── sample_palette.json                   # 经实战验收的风格化村落配色 JSON 示例
│   └── asset_spec.example.json               # 不可变 4-Agent asset_spec.json 示例规范
├── schemas/
│   └── asset_spec.schema.json                # asset_spec.json 的 JSON Schema 校验契约
├── scripts/
│   ├── prepare_freestylized_textures.py      # 共享 PBR / Bakin 四通道 Mask 贴图生成器
│   ├── blender_pbr_fbx_kit.py                # Blender 4.2 建模、世界 UV、FBX 与 Bakin .def 工具箱
│   └── verify_fbx_qc.py                      # 空白场景 FBX 重导渲染与 2D/3D 拼图质检工具
├── references/
│   ├── freestylized_catalog.md               # FreeStylized 2K 材质槽位目录与调色指南
│   └── modeling_and_qc_pitfalls.md           # 实战沉淀的建模、UV、Bakin .def 与质检避坑手册
├── resources/
│   └── bakin_shader/
│       ├── Awen_stylized_pbr.cg              # RPG Developer Bakin 定制风格化 PBR 着色器
│       └── Awen_stylized_pbr.txt             # 多语言着色器参数标签（中/日/英）
└── assets/                                   # 2D vs 3D 实测效果展示图
```

---

## 快速开始

### 1. 作为 AI Agent 技能安装（Antigravity / Claude Code / Cursor / Codex）

将本仓库直接克隆或复制到你的 AI 工具技能目录中：

```bash
# 以 Antigravity 为例
git clone https://github.com/AwenAINotes/stylized-2d-to-3d-fbx.git ~/.gemini/config/skills/stylized-2d-to-3d-fbx
```

安装完成后，只需把 2D 游戏原画交给 AI Agent，要求它使用 `stylized-2d-to-3d-fbx` 生成风格化 3D FBX 资产即可。

### 2. 环境依赖

- **Blender 4.2 LTS**（或更高 4.x 版本的命令行环境）
- **系统 Python 3.10+**（与 Blender 内置 Python 独立，用于 PIL/NumPy 图像处理）：
  ```bash
  pip install -r requirements.txt
  ```
- **FreeStylized 2K 材质母库**：前往 [freestylized.com](https://freestylized.com/) 免费下载所需的风格化 2K PBR 材质包并解压到 `./freestylized_packs/<slot>/`（9 套推荐基础槽位见 [`references/freestylized_catalog.md`](./references/freestylized_catalog.md)）。

### 3. 命令行独立使用

**第 1 步 — 生成共享外链 PBR 贴图库（系统 Python）：**

```bash
# 通用引擎模式（Blender / UE5 / Unity / Godot）
python scripts/prepare_freestylized_textures.py \
  --packs-dir ./freestylized_packs \
  --palette-json examples/sample_palette.json \
  --out-dir ./output/textures \
  --target standard

# RPG Developer Bakin 专用模式（无损 PNG + 四通道 RGBA Mask + 日光明度校准）
python scripts/prepare_freestylized_textures.py \
  --packs-dir ./freestylized_packs \
  --palette-json examples/sample_palette.json \
  --out-dir ./output/textures \
  --target bakin --bakin-res 1024
```

**第 2 步 — 在 Blender 后台执行建模与 FBX 导出：**

在你的建模脚本中导入 `scripts/blender_pbr_fbx_kit.py`，然后通过命令行运行：

```bash
blender --background --python your_asset_build_script.py --python-exit-code 1
```

**第 3 步 — 空白场景自动重导验收与 2D/3D 对比拼图：**

```bash
# 1. 空白场景重导所有 FBX 并渲染影棚验收图（Blender CLI）
blender --background --python scripts/verify_fbx_qc.py --python-exit-code 1 -- \
  --fbx-dir ./output --out-dir ./qc_renders

# 2. 拼合总览图与 2D-vs-3D 对比图（系统 Python）
python scripts/verify_fbx_qc.py --stitch-only \
  --out-dir ./qc_renders --ref-map ./ref_map.json --title "场景资产验收对比"
```

---

## RPG Developer Bakin 定制着色器使用说明

将 [`resources/bakin_shader/`](./resources/bakin_shader/) 目录下的 `Awen_stylized_pbr.cg` 与 `Awen_stylized_pbr.txt` 复制到你的 RPG Developer Bakin 着色器目录中。使用 `target="bakin"` 及 `write_bakin_def()` 导出的资产，在导入 Bakin 时会自动绑定该着色器（GUID：`a8f4e29c71b34d659e20c4f81b73d5a1`）以及反照率、法线和四通道遮罩贴图。

---

## 致谢与协议

- 基础风格化 PBR 材质来自 [freestylized.com](https://freestylized.com/)（本仓库不包含第三方贴图原包，请按指引自行前往官网免费下载）。
- 本项目基于 [MIT License](./LICENSE) 开源，由 **Awen**（[@AwenAINotes](https://x.com/AwenAINotes)）维护。
