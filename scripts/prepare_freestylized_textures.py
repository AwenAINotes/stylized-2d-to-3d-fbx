# -*- coding: utf-8 -*-
r"""
通用 FreeStylized 2K 风格化共享 PBR 贴图库生成器（系统 Python 运行，依赖 Pillow + NumPy）。

支持两种目标引擎输出模式：
  1. --target standard（默认，适配 Blender / UE5 / Unity / Godot）：
       T_<Key>_BaseColor.jpg / T_<Key>_Normal.jpg / T_<Key>_Roughness.jpg
  2. --target bakin（RPG Developer Bakin 原生 a_n_rm 着色器三件套，无损 PNG）：
       T_<Key>_albedo.png / T_<Key>_normal.png / T_<Key>_mask.png
       其中 _mask.png 严格按 Bakin RGBA 通道规范打包：
         R = Emissive（自发光） | G = Roughness（粗糙度） | B = Metallic（金属度） | A = Specular（高光强度）

用法示例：
  python prepare_freestylized_textures.py \
      --packs-dir "./freestylized_packs" \
      --palette-json "palette.json" \
      --out-dir "./output/textures" \
      --target bakin
"""

import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image


def find_map(slot_dir: Path, keywords: list) -> Path:
    for p in sorted(slot_dir.rglob("*.png")):
        low = p.name.lower()
        if any(k in low for k in keywords):
            return p
    raise FileNotFoundError(f"在 {slot_dir} 未找到匹配 {keywords} 的 PNG 贴图")


def save_bakin_mask(out_path: Path, rough_u8: np.ndarray, metallic: float = 0.0, emissive: float = 0.0, specular: float = 0.30):
    """按 RPG Developer Bakin a_n_rm 规范打包 RGBA 四通道 Mask Map：R=自发光, G=粗糙度, B=金属度, A=高光强度"""
    h, w = rough_u8.shape
    r_ch = np.full((h, w), int(np.clip(emissive * 255.0, 0, 255)), dtype=np.uint8)
    g_ch = rough_u8
    b_ch = np.full((h, w), int(np.clip(metallic * 255.0, 0, 255)), dtype=np.uint8)
    a_ch = np.full((h, w), int(np.clip(specular * 255.0, 0, 255)), dtype=np.uint8)
    rgba = np.stack([r_ch, g_ch, b_ch, a_ch], axis=-1)
    Image.fromarray(rgba, mode="RGBA").save(out_path, optimize=True)


def build_variant(
    packs_dir: Path,
    out_dir: Path,
    mat_key: str,
    slot: str,
    target_rgb: tuple,
    sat_s: float = 0.60,
    ao_mix: float = 0.38,
    r_min: float = 0.68,
    r_max: float = 0.90,
    rot90: bool = False,
    target: str = "standard",
    metallic: float = 0.0,
    emissive: float = 0.0,
    specular: float = 0.30,
    bakin_res: int = 1024,
    bakin_lift: float = 0.62,
):
    sdir = packs_dir / slot
    if not sdir.exists():
        raise FileNotFoundError(f"缺少 FreeStylized 材质槽位目录: {sdir}")

    p_bc = find_map(sdir, ["basecolor", "_color_"])
    p_nm = find_map(sdir, ["normal_gl"])
    p_rg = find_map(sdir, ["roughness"])
    p_ao = find_map(sdir, ["ambientocclusion", "ambient_occlusion"])

    im_bc = Image.open(p_bc).convert("RGB")
    im_nm = Image.open(p_nm).convert("RGB")
    im_rg = Image.open(p_rg).convert("L")
    im_ao = Image.open(p_ao).convert("L")

    if rot90:
        im_bc = im_bc.transpose(Image.Transpose.ROTATE_90)
        im_rg = im_rg.transpose(Image.Transpose.ROTATE_90)
        im_ao = im_ao.transpose(Image.Transpose.ROTATE_90)
        # 切线空间法线逆时针旋转 90° 时必须同步交换 R/G 通道，避免凹凸光照错位
        nm_arr = np.array(im_nm.transpose(Image.Transpose.ROTATE_90), dtype=np.uint8)
        r_ch, g_ch = nm_arr[:, :, 0].copy(), nm_arr[:, :, 1].copy()
        nm_arr[:, :, 0] = 255 - g_ch
        nm_arr[:, :, 1] = r_ch
        im_nm = Image.fromarray(nm_arr)

    if target == "bakin" and im_bc.size != (bakin_res, bakin_res):
        im_bc = im_bc.resize((bakin_res, bakin_res), Image.Resampling.LANCZOS)
        im_nm = im_nm.resize((bakin_res, bakin_res), Image.Resampling.LANCZOS)
        im_rg = im_rg.resize((bakin_res, bakin_res), Image.Resampling.LANCZOS)
        im_ao = im_ao.resize((bakin_res, bakin_res), Image.Resampling.LANCZOS)

    arr = np.array(im_bc, dtype=np.float32) / 255.0
    gray = arr.mean(axis=2, keepdims=True)
    arr = gray + (arr - gray) * sat_s
    cur_mean = np.maximum(arr.mean(axis=(0, 1), keepdims=True), 1e-3)
    # Bakin 实时户外日光（Sun≈1.0）下，必须把偏暗的离线影棚目标色抬升至实时 PBR 标准 sRGB 反射率区间（非金属 sRGB >= 95）
    if target == "bakin":
        tgt_vals = [float(np.clip(c ** bakin_lift, 0.0, 0.92)) for c in target_rgb]
        tgt = np.array(tgt_vals, dtype=np.float32).reshape(1, 1, 3)
        eff_ao = max(0.18, ao_mix * 0.72)  # 温和 AO，避免在实时引擎背光面发死黑
    else:
        tgt = np.array(target_rgb, dtype=np.float32).reshape(1, 1, 3)
        eff_ao = ao_mix
    arr = arr * (tgt / cur_mean)

    ao_arr = np.array(im_ao, dtype=np.float32) / 255.0
    arr = arr * ((1.0 - eff_ao) + eff_ao * ao_arr[:, :, None])
    bc_u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)

    r_arr = np.array(im_rg, dtype=np.float32) / 255.0
    r_arr = r_min + r_arr * (r_max - r_min)
    rg_u8 = np.clip(r_arr * 255.0, 0, 255).astype(np.uint8)

    if target == "bakin":
        Image.fromarray(bc_u8, mode="RGB").save(out_dir / f"T_{mat_key}_albedo.png", optimize=True)
        im_nm.save(out_dir / f"T_{mat_key}_normal.png", optimize=True)
        save_bakin_mask(out_dir / f"T_{mat_key}_mask.png", rg_u8, metallic=metallic, emissive=emissive, specular=specular)
        print(f"  [Bakin PNG {bakin_res}] {mat_key:18s} <- {slot} (M={metallic:.2f}, E={emissive:.2f}, S={specular:.2f})")
    else:
        Image.fromarray(bc_u8, mode="RGB").save(out_dir / f"T_{mat_key}_BaseColor.jpg", quality=95)
        im_nm.save(out_dir / f"T_{mat_key}_Normal.jpg", quality=94)
        Image.fromarray(rg_u8, mode="L").save(out_dir / f"T_{mat_key}_Roughness.jpg", quality=93)
        print(f"  [2K FreeStylized] {mat_key:18s} <- {slot} (rot90={rot90})")


def generate_window_paper(out_dir: Path, base_rgb=(212, 198, 168), seed=88, target="standard"):
    """生成 1K 暖白手绘宣纸/窗纸贴图"""
    rng = np.random.default_rng(seed)
    p_n = rng.normal(0, 8, (128, 128))
    p_n = (
        np.array(
            Image.fromarray(np.clip(p_n + 128, 0, 255).astype(np.uint8)).resize(
                (1024, 1024), Image.Resampling.BICUBIC
            )
        ).astype(float)
        - 128
    )
    paper_arr = np.zeros((1024, 1024, 3), dtype=np.float32)
    for c, base in enumerate(base_rgb):
        paper_arr[:, :, c] = base + p_n
    im_p = Image.fromarray(np.clip(paper_arr, 0, 255).astype(np.uint8), mode="RGB")
    if target == "bakin":
        im_p.save(out_dir / "T_WindowPaper_albedo.png", optimize=True)
        # 窗纸附带平法线与高粗糙哑光 Mask
        flat_nm = Image.new("RGB", (512, 512), (128, 128, 255))
        flat_nm.save(out_dir / "T_WindowPaper_normal.png", optimize=True)
        save_bakin_mask(out_dir / "T_WindowPaper_mask.png", np.full((512, 512), 232, dtype=np.uint8), metallic=0.0, emissive=0.05, specular=0.18)
        print("  [Bakin PNG 1024]  WindowPaper        <- built-in")
    else:
        im_p.save(out_dir / "T_WindowPaper_BaseColor.jpg", quality=94)
        print("  [1K Procedural]   WindowPaper        <- built-in")


def main():
    parser = argparse.ArgumentParser(description="生成场景共享 FreeStylized PBR 外链贴图库")
    parser.add_argument("--packs-dir", required=True, help="FreeStylized 原始 2K 解压母库目录")
    parser.add_argument("--palette-json", required=True, help="场景配色 JSON 清单路径")
    parser.add_argument("--out-dir", required=True, help="输出 textures/ 目录路径")
    parser.add_argument("--target", choices=["standard", "bakin"], default="standard", help="导出目标规格：standard 或 bakin")
    parser.add_argument("--bakin-res", type=int, default=1024, help="Bakin PNG 输出分辨率（1024 兼顾高清与引擎显存，亦可设 2048）")
    parser.add_argument("--bakin-lift", type=float, default=0.62, help="Bakin 实时 PBR 户外明度校准幂次（默认 0.62，将 0.31 暗木抬升至标准游戏 sRGB ~135）")
    args = parser.parse_args()

    packs_dir = Path(args.packs_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = json.loads(Path(args.palette_json).read_text(encoding="utf-8"))
    for v in cfg.get("variants", []):
        build_variant(
            packs_dir=packs_dir,
            out_dir=out_dir,
            mat_key=v["key"],
            slot=v["slot"],
            target_rgb=tuple(v["rgb"]),
            sat_s=float(v.get("sat", 0.60)),
            ao_mix=float(v.get("ao", 0.38)),
            r_min=float(v.get("r_min", 0.68)),
            r_max=float(v.get("r_max", 0.90)),
            rot90=bool(v.get("rot90", False)),
            target=args.target,
            metallic=float(v.get("metallic", 0.0)),
            emissive=float(v.get("emissive", 0.0)),
            specular=float(v.get("specular", 0.28)),
            bakin_res=args.bakin_res,
            bakin_lift=args.bakin_lift,
        )

    if cfg.get("generate_window_paper", False):
        generate_window_paper(out_dir, target=args.target)

    print(f"=== 共享 FreeStylized 贴图库生成完毕 (target={args.target}) -> {out_dir} ===")


if __name__ == "__main__":
    main()
