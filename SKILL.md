---
name: stylized-2d-to-3d-fbx
description: >-
  将 2D 游戏原画（建筑、核心道具、栅栏、模块化地表等）高保真还原为风格化 3D FBX 游戏资产的完整本地管线。
  当用户要求把 2D 概念图/重绘原图转成 3D 模型、制作风格化 PBR 建筑或道具 FBX、导出外链贴图（非内置）的 Blender/引擎通用模型、
  或基于 freestylized.com 材质库批量建模并做 2D-vs-3D 质检验收时启用本技能。
---

# 2D 原画转风格化 3D 外链 FBX 全流程技能

本技能沉淀了一套经过实战验证、**100% 本地零算力费用**的风格化游戏资产管线：
**2D 原画审图 → FreeStylized 2K 共享风格化 PBR 贴图库 → Blender 程序化硬表面精建 + 世界米制盒投影 UV → 外链贴图标准 FBX 导出 → 空白场景自动重导渲染与 2D/3D 对比质检**。

> [!IMPORTANT]
> **核心铁律（切勿违背）**
> 1. **禁止使用开源图生 3D（如 Hunyuan3D / TripoSR）处理硬表面建筑与结构道具**：会产出融化泥塑网格、糊面与镂空杂色，且浪费云端 GPU 点数。
> 2. **禁止把大型建筑烘焙成单张 2K 唯一贴图集**：会导致像素密度暴跌 10 倍、进引擎模糊。必须使用「**世界米制尺度三向盒投影 UV (`tile_m ≈ 0.8~1.5m`) + 2K 无缝平铺外链贴图**」。
> 3. **严禁使用写实扫描贴图冒充风格化美术**：材质基底统一来自 [freestylized.com](https://freestylized.com/)（免费商用手绘风格化 2K PBR）。
> 4. **FBX 交付标准**：`embed_textures=False`、`path_mode="RELATIVE"`、纯标准 `Principled BSDF`（零 Blender 私有节点），同场景全部 FBX 共用同级 `textures/` 目录。
> 5. **双 Python 环境分离**：PIL / NumPy 贴图与拼图脚本必须用**系统 Python** 运行；建模、UV、导出与 Cycles 渲染脚本用 **Blender CLI (`--background --python ... --python-exit-code 1`)** 运行。

---

## 环境默认路径（可按机器实际情况调整）

- **Blender 4.2 LTS**：`<path/to/blender>`
- **系统 Python (含 Pillow / NumPy)**：`python`
- **本地已缓存 FreeStylized 2K 材质母库（9 套）**：`<path/to/freestylized_packs>\`
- **本地影棚环境光 HDRI**：`<path/to/studio_env.hdr>`
- **本技能配套工具脚本与着色器资源**：
  - 共享 PBR 贴图生成器：[prepare_freestylized_textures.py](./scripts/prepare_freestylized_textures.py)
  - Blender 建模/UV/FBX/Bakin `.def` 工具库：[blender_pbr_fbx_kit.py](./scripts/blender_pbr_fbx_kit.py)
  - 空白场景回导与对比质检脚本：[verify_fbx_qc.py](./scripts/verify_fbx_qc.py)
  - RPG Developer Bakin 定制仙侠风格化 PBR 着色器：[xianjian_stylized_pbr.cg](./resources/bakin_shader/xianjian_stylized_pbr.cg) + [xianjian_stylized_pbr.txt](./resources/bakin_shader/xianjian_stylized_pbr.txt)（GUID：`A8F4E29C71B34D659E20C4F81B73D5A1`）

---

## 标准执行步骤

### 第 1 步：盘点与肉眼审图（原画拆解）
1. 列出目标场景目录下的全部 2D 原画文件（**严禁修改用户原始资产目录**，所有生成物统一输出到独立的 `pipeline/` 或目标输出目录）。
2. 对每个待制作资产，**必须先用 `read_file` 亲眼查看原画**（若有多视角参考图，先裁切/逐视角查看前/后/左/顶视图）。
3. 明确拆解每件资产的：
   - **真实米制尺寸与比例**（如单层民居宽 4.5m、桌案高 0.78m、水井外径 1.36m、模块化地砖 2m×2m）；
   - **核心辨识剪影细节**（屋顶曲线、压草木杆、门环、雕花窗棂、麻绳结、铁箍、内胆深度等）；
   - **子网格拆分方案**（按材质与可拆交互件划分，规范命名如 `SM_<Asset>_<Part>`）；
   - **所需色彩盘与材质槽位**。

### 第 2 步：构建场景共享 2K FreeStylized 贴图库
1. 查阅 [freestylized_catalog.md](./references/freestylized_catalog.md)，优先复用本地 `freestylized_packs/` 中已下载的 9 套 2K 材质包（木材、木板、灰泥/通用肌理、石砖、瓦片、茅草/竹编、布料、草地、泥土路）。
2. 若新场景出现现有 9 套未覆盖的新材质大类（如青铜器、织锦地毯、红漆砖等），通过 `browser` 子代理前往 `https://freestylized.com/` 免费下载 2K PBR ZIP 包并解压到 `freestylized_packs/<slot>/`。
3. 编写该场景的配色清单 JSON（定义每个材质键的 `slot`、`rgb`、`sat`、`ao`、`r_min`、`r_max`、`rot90`，以及可选 `metallic`/`emissive`/`specular`），按目标引擎运行系统 Python 生成共享外链贴图目录 `<export_dir>/textures/`：
   - **通用引擎模式（Blender / UE5 / Unity / Godot）**：
     ```powershell
     python "<skill_dir>\scripts\prepare_freestylized_textures.py" --packs-dir "<path/to/freestylized_packs>" --palette-json "<scene_palette.json>" --out-dir "<export_dir>\textures" --target standard
     ```
   - **RPG Developer Bakin 专用模式（自动输出无损 PNG 三件套 `*_albedo.png` / `*_normal.png` / RGBA 四通道打包 `*_mask.png`：R=自发光、G=粗糙度、B=金属度、A=高光，且适度增强底色缝隙 AO）**：
     ```powershell
     python "<skill_dir>\scripts\prepare_freestylized_textures.py" --packs-dir "<path/to/freestylized_packs>" --palette-json "<scene_palette.json>" --out-dir "<export_dir>\textures" --target bakin --bakin-res 1024
     ```
   - 书法匾额、对联、字画、特殊装饰纹样等独有平面图案，另用系统 Python + PIL 绘制 1K/2K 清晰 PNG 贴图（Bakin 模式下配 `_albedo.png` + 平法线 `_normal.png` + 高粗糙 `_mask.png`）并放入同一 `textures/` 目录，严禁用 AI 糊字。

### 第 3 步：Blender 程序化硬表面精建与标准 FBX 导出
1. 为当前场景编写模块化建模脚本（建筑与道具建议分开脚本），在脚本顶部将 `<skill_dir>/scripts` 加入 `sys.path` 并导入 `blender_pbr_fbx_kit`：
   - 调用 `make_pbr_mat(..., target="standard" | "bakin")` 构建 100% 引擎通用纯标准 `Principled BSDF`。
   - 使用 `add_box()`（带倒角）、`add_pole()`、`add_tube_along_curve()`、`add_lathe_pot()`、`add_stepped_tile_row()` 等原语拼装高还原度立体结构。
   - 使用 `finish_mesh(..., tile_m=..., rot90=...)` 自动重算法线、应用**世界米制盒投影 UV**（横梁/横板设 `rot90=True` 对齐横向木纹）。
   - 使用 `export_current_scene_fbx(export_dir, asset_name, target="standard" | "bakin")` 导出轻量化外链 `.fbx`（`target="bakin"` 会自动执行 **全网格三角化 + `use_tspace=True` 切线空间 + `use_space_transform=True`**，确保法线与 `a_n_rm` 着色器在 Bakin 完美生效）。
2. 建模避坑细则详见 [modeling_and_qc_pitfalls.md](./references/modeling_and_qc_pitfalls.md)（重点避免：**3D 立体瓦/石块叠加网格贴图冲突**、**屋顶望板穿出凹弧瓦面**、**压草杆陷进茅草层**、**帆布高频正弦条纹感**）。
3. 通过 Blender CLI 后台执行导出（务必加 `--python-exit-code 1`）：
   ```powershell
   & "<path/to/blender>" --background --python "<build_script.py>" --python-exit-code 1
   ```

### 第 4 步：空白场景自动重导验收 + 2D/3D 对比质检（强制闭环）
**任何模型在交付给用户之前，必须经过空白场景重导渲染与肉眼审图！**
1. 运行空白场景重导验证与影棚渲染（自动校验每个 `.fbx` 的外链贴图缺失数 `missing_textures == 0`）：
   ```powershell
   & "<path/to/blender>" --background --python "<skill_dir>\scripts\verify_fbx_qc.py" --python-exit-code 1 -- --fbx-dir "<export_dir>" --out-dir "<qc_out_dir>" --hdri "<path/to/studio_env.hdr>"
   ```
2. 使用系统 Python 拼合全景总览表与 2D-vs-3D 对比图（传入 `--ref-map <ref_map.json>`）：
   ```powershell
   python "<skill_dir>\scripts\verify_fbx_qc.py" --stitch-only --out-dir "<qc_out_dir>" --ref-map "<ref_map.json>" --title "<场景名称验收对比>"
   ```
3. **必须用 `read_file` 逐一查看生成的对比图与总览图**，重点核查：
   - 贴图是否全部正确加载（无洋红丢失、无黑面法线反转）；
   - 剪影比例与关键构件（屋顶、窗格、把手、绳结、器皿开口）是否与 2D 原画一致；
   - 整体色盘是否统一、不过饱和（古风老木应偏沉稳灰棕暖褐，避免生鲜橘黄）；
   - 发现任何穿模、埋入、锯齿、色偏，**先修复重导并重新渲染验收**，通过后再交付用户。

### 第 5 步：交付格式规范
向用户汇报时，提供：
1. 可点击的 `file:///` 对比图与总览图链接；
2. 统一 FBX 目录与共享 `textures/` 链接；
3. 汇总表（文件名、体积、网格数、面数、外链贴图缺失数=0）。
