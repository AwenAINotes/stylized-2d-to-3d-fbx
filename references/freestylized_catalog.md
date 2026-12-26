# FreeStylized 2K 风格化 PBR 材质库目录与调色基准

## 1. 本地已缓存的 9 套 FreeStylized 2K 材质包

默认位置：`./freestylized_packs/`
所有材质包均来自 [freestylized.com](https://freestylized.com/)（免费可商用），每套均包含 2K `baseColor`/`color`、`normal_gl`、`normal_dx`、`roughness`、`height`、`ambientOcclusion`。

| 本地槽位 (`slot`) | FreeStylized 原包名 | 风格特征 | 典型适用场景 |
| :--- | :--- | :--- | :--- |
| `wood` | **Wood 10** (`wood_10_2k`) | 连续竖向手绘粗木纹，无多余拼接缝 | 立柱、房梁、门框、木栏、独轮车辕、圆木杆、木家具骨架 |
| `wood_planks` | **Wood Planks 22** (`wood_planks_22_2k`) | 干净手绘拼板缝木纹（原图横板，`rot90=true` 转为竖板） | 竖木板墙、横木地板、木桌面板、货架板、门板 |
| `plaster` | **Plaster Wall 01** (`plaster_wall_01_2k`) | 温润带微裂与笔触感的万能风格化基底 | 白灰墙、**3D 立体青瓦表面**、**3D 立体独立砌石表面**、陶瓮釉面/红陶、锻铁 |
| `stone` | **Stone Bricks Wall 03** (`stone_bricks_wall_03_2k`) | 风化带苔藓手绘石砖缝 | 平面青石板铺地砖、平面石墙（勿直接贴在已建好 3D 独立石块上） |
| `roof` | **Roof Tiles 06** (`roof_tiles_06_2k`) | 风格化屋顶鱼鳞/叠瓦贴图 | 低模远景平屋面（近景主角建筑建议用真实 3D 立体瓦 + `plaster` 基底） |
| `thatch` | **Hay Roof 01** (`hay_roof_01_2k`) | 分层麦草/稻草编织手绘肌理 | 茅草屋顶、竹筐/竹匾编织纹、麻绳纹理、干草/干货填充 |
| `fabric` | **Fabric 03** (`fabric_03_2k`) | 粗纺亚麻布纹 | 遮阳篷帆布、粮袋、晾晒衣物、窗帘、床褥桌布、酒旗底布 |
| `grass` | **Grass 07** (`grass_07_2k`) | 手绘油画感庭院草地 | 草坪地砖、井边苔草叶、绿色蔬果/青豆 |
| `dirt` | **Ground With Rocks 01** (`ground_with_rocks_01_2k`) | 风格化碎石泥土路 | 村落土路地砖、菜畦土坡 |

> 如新场景需要额外风格化材质（例如金属雕花、花纹地毯、木雕屏风、水波纹、雪地等），可在 `https://freestylized.com/` 挑选对应 2K ZIP 包，解压到 `freestylized_packs/<new_slot>/` 即可被 `prepare_freestylized_textures.py` 自动识别。

---

## 2. 经实战验收的「古风仙侠村落」标准配色 JSON 范例

以下参数已通过 `示例村落庭院场景` 全套 13 件资产 2D-vs-3D 实景对比验证（可直接作为新场景的 `palette.json` 起点，按目标原画色温微调）：

```json
{
  "generate_window_paper": true,
  "variants": [
    {"key": "Wood_Warm",     "slot": "wood",        "rgb": [0.32, 0.26, 0.20], "sat": 0.58, "ao": 0.40, "r_min": 0.70, "r_max": 0.90},
    {"key": "Wood_Light",    "slot": "wood",        "rgb": [0.39, 0.33, 0.26], "sat": 0.52, "ao": 0.35, "r_min": 0.72, "r_max": 0.92},
    {"key": "Wood_Dark",     "slot": "wood",        "rgb": [0.22, 0.17, 0.13], "sat": 0.60, "ao": 0.44, "r_min": 0.70, "r_max": 0.92},
    {"key": "Wood_Planks_V", "slot": "wood_planks", "rgb": [0.31, 0.25, 0.19], "sat": 0.56, "ao": 0.42, "r_min": 0.72, "r_max": 0.92, "rot90": true},
    {"key": "Wood_Planks_H", "slot": "wood_planks", "rgb": [0.35, 0.29, 0.22], "sat": 0.55, "ao": 0.40, "r_min": 0.72, "r_max": 0.92},
    {"key": "Plaster_Warm",  "slot": "plaster",     "rgb": [0.76, 0.73, 0.66], "sat": 0.30, "ao": 0.28, "r_min": 0.80, "r_max": 0.95},
    {"key": "Stone_Ashlar",  "slot": "plaster",     "rgb": [0.42, 0.43, 0.40], "sat": 0.32, "ao": 0.46, "r_min": 0.76, "r_max": 0.94},
    {"key": "Stone_Mossy",   "slot": "plaster",     "rgb": [0.34, 0.36, 0.32], "sat": 0.38, "ao": 0.52, "r_min": 0.78, "r_max": 0.95},
    {"key": "Stone_Bricks",  "slot": "stone",       "rgb": [0.46, 0.46, 0.42], "sat": 0.50, "ao": 0.42, "r_min": 0.76, "r_max": 0.94},
    {"key": "Tile_WarmGrey", "slot": "plaster",     "rgb": [0.44, 0.42, 0.37], "sat": 0.35, "ao": 0.44, "r_min": 0.72, "r_max": 0.92},
    {"key": "Clay_Tile",     "slot": "plaster",     "rgb": [0.30, 0.34, 0.37], "sat": 0.35, "ao": 0.42, "r_min": 0.66, "r_max": 0.88},
    {"key": "Thatch_Straw",  "slot": "thatch",      "rgb": [0.48, 0.43, 0.32], "sat": 0.62, "ao": 0.44, "r_min": 0.82, "r_max": 0.96},
    {"key": "Basket_Weave",  "slot": "thatch",      "rgb": [0.46, 0.38, 0.27], "sat": 0.68, "ao": 0.40, "r_min": 0.78, "r_max": 0.94},
    {"key": "Rope_Hemp",     "slot": "thatch",      "rgb": [0.56, 0.49, 0.37], "sat": 0.52, "ao": 0.32, "r_min": 0.84, "r_max": 0.96},
    {"key": "Fabric_Linen",  "slot": "fabric",      "rgb": [0.58, 0.54, 0.46], "sat": 0.22, "ao": 0.34, "r_min": 0.85, "r_max": 0.97},
    {"key": "Fabric_Rose",   "slot": "fabric",      "rgb": [0.40, 0.31, 0.28], "sat": 0.42, "ao": 0.34, "r_min": 0.85, "r_max": 0.97},
    {"key": "Ceramic_Olive", "slot": "plaster",     "rgb": [0.20, 0.21, 0.17], "sat": 0.45, "ao": 0.38, "r_min": 0.28, "r_max": 0.48},
    {"key": "Ceramic_Terra", "slot": "plaster",     "rgb": [0.36, 0.27, 0.22], "sat": 0.50, "ao": 0.38, "r_min": 0.66, "r_max": 0.86},
    {"key": "Iron_Dark",     "slot": "plaster",     "rgb": [0.22, 0.22, 0.23], "sat": 0.12, "ao": 0.38, "r_min": 0.42, "r_max": 0.64},
    {"key": "Grass_Turf",    "slot": "grass",       "rgb": [0.28, 0.39, 0.16], "sat": 0.85, "ao": 0.34, "r_min": 0.78, "r_max": 0.95},
    {"key": "Dirt_Path",     "slot": "dirt",        "rgb": [0.42, 0.35, 0.27], "sat": 0.62, "ao": 0.38, "r_min": 0.82, "r_max": 0.96}
  ]
}
```

### 室内场景（如 `古风室内厢房`）调色速查建议
- **中式漆木家具/梁柱**：用 `wood` 基底，深红木/胡桃木建议 `rgb: [0.24, 0.15, 0.10]`, `sat: 0.70`, `r_min: 0.45, r_max: 0.68`（略带温润半哑光漆感）。
- **室内木地板**：用 `wood_planks` 基底，`rgb: [0.34, 0.25, 0.17]`, `r_min: 0.55, r_max: 0.78`。
- **床帐/被褥/桌布**：用 `fabric` 基底，调成暖米白/青灰/绛红，`r_min: 0.84, r_max: 0.97`。
- **青花瓷/茶壶/烛台**：瓷器用 `plaster` 基底压低粗糙度 (`r_min: 0.18, r_max: 0.35`)；铜烛台用 `plaster` 基底设 `metallic=0.85`, `r_min: 0.32, r_max: 0.52`。
