# -*- coding: utf-8 -*-
r"""
通用 FBX 空白场景重导验收 + 2D 原画对比质检拼图工具（双运行模式）：

模式 A — Blender 后台重导渲染（必须用 blender.exe 运行，脚本参数放在 `--` 之后）：
  blender --background --python verify_fbx_qc.py --python-exit-code 1 -- \
      --fbx-dir "<导出FBX目录>" --out-dir "<QC输出目录>" \
      --hdri "./studio_env.hdr" \
      [--cam-overrides "<cam.json>"] [--samples 48] [--res 640]

模式 B — 系统 Python 拼合总览表与 2D-vs-3D 对比图（需要 Pillow）：
  python verify_fbx_qc.py --stitch-only \
      --out-dir "<QC输出目录>" \
      [--ref-map "<ref_map.json>"] [--title "<验收标题>"]
"""

import argparse
import json
import math
import sys
from pathlib import Path


def parse_args():
    argv = sys.argv[1:]
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="FBX 空白场景自动重导验收与对比拼图工具")
    parser.add_argument("--stitch-only", action="store_true", help="仅使用系统 Python 拼合总览图与 2D/3D 对比图")
    parser.add_argument("--fbx-dir", default="", help="包含 .fbx 的目录")
    parser.add_argument("--out-dir", required=True, help="QC 渲染图与报告输出目录")
    parser.add_argument("--hdri", default="", help="影棚 HDRI 文件路径")
    parser.add_argument("--cam-overrides", default="", help="可选相机角度覆盖 JSON：{stem: [elev_deg, azim_deg]}")
    parser.add_argument("--samples", type=int, default=48, help="Cycles 采样数（默认 48）")
    parser.add_argument("--res", type=int, default=640, help="单品渲染分辨率（默认 640）")
    parser.add_argument("--ref-map", default="", help="2D 原画对照 JSON：{stem: 绝对原画路径}")
    parser.add_argument("--title", default="FBX 空白场景重导验收总览", help="拼图大标题")
    return parser.parse_args(argv)


def run_blender_qc(args):
    import bpy
    from mathutils import Vector

    fbx_dir = Path(args.fbx_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hdri_path = Path(args.hdri) if args.hdri else None
    cam_overrides = {}
    if args.cam_overrides and Path(args.cam_overrides).exists():
        cam_overrides = json.loads(Path(args.cam_overrides).read_text(encoding="utf-8"))

    def setup_studio(center: Vector, radius: float, elev_deg: float, azim_deg: float):
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = True
        scene.render.resolution_x = args.res
        scene.render.resolution_y = args.res
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - High Contrast"
        scene.view_settings.exposure = 0.22

        world = bpy.data.worlds.new("QCWorld")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        lp = nt.nodes.new("ShaderNodeLightPath")
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        bg_cam = nt.nodes.new("ShaderNodeBackground")
        bg_cam.inputs["Color"].default_value = (0.028, 0.036, 0.046, 1.0)
        bg_env = nt.nodes.new("ShaderNodeBackground")
        bg_env.inputs["Strength"].default_value = 0.48
        if hdri_path and hdri_path.exists():
            te = nt.nodes.new("ShaderNodeTexEnvironment")
            te.image = bpy.data.images.load(str(hdri_path))
            nt.links.new(te.outputs["Color"], bg_env.inputs["Color"])
        nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
        nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
        nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

        bpy.ops.mesh.primitive_plane_add(size=max(radius * 12.0, 6.0), location=(center.x, center.y, 0.0))
        bpy.context.active_object.is_shadow_catcher = True

        d = max(radius * 4.0, 2.0)
        area_scale = (d / 6.0) ** 2
        for lname, ltype, offset, energy, col_rgb in [
            ("SunKey", "SUN", (-d * 1.1, -d * 1.2, d * 1.4), 4.5, (1.0, 0.94, 0.85)),
            ("CoolFill", "AREA", (d * 1.3, -d * 0.8, d * 0.7), 160.0 * area_scale, (0.78, 0.86, 1.0)),
            ("Rim", "AREA", (d * 0.4, d * 1.3, d * 1.0), 260.0 * area_scale, (1.0, 0.96, 0.90)),
        ]:
            ld = bpy.data.lights.new(lname, type=ltype)
            ld.energy = energy
            ld.color = col_rgb
            if ltype == "SUN":
                ld.angle = math.radians(5.0)
            else:
                ld.size = max(radius * 1.8, 1.5)
            lo = bpy.data.objects.new(lname, ld)
            lo.location = center + Vector(offset)
            lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(lo)

        cam_d = bpy.data.cameras.new("QCCam")
        cam_d.lens = 55.0
        cam_o = bpy.data.objects.new("QCCam", cam_d)
        scene.collection.objects.link(cam_o)
        scene.camera = cam_o

        elev, azim = math.radians(elev_deg), math.radians(azim_deg)
        cam_dir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
        cam_o.location = center + cam_dir * (radius * 3.15)
        cam_o.rotation_euler = (center - cam_o.location).to_track_quat("-Z", "Y").to_euler()

    fbx_files = sorted(fbx_dir.glob("*.fbx"))
    if not fbx_files:
        raise FileNotFoundError(f"在 {fbx_dir} 未找到任何 .fbx 文件")

    report = []
    any_missing = False
    for fbx_path in fbx_files:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(fbx_path))

        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        polys = sum(len(o.data.polygons) for o in meshes)
        tex_imgs = [im for im in bpy.data.images if im.source == "FILE"]
        missing = [im.filepath for im in tex_imgs if not Path(bpy.path.abspath(im.filepath)).exists()]
        if missing:
            any_missing = True

        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        vmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        vmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        center = (vmin + vmax) * 0.5
        size = vmax - vmin
        radius = max(size.length * 0.5, 0.35)

        elev, azim = cam_overrides.get(fbx_path.stem, [28.0, -128.0])
        setup_studio(center, radius, elev_deg=elev, azim_deg=azim)

        out_png = out_dir / f"{fbx_path.stem}_qc.png"
        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

        info = {
            "name": fbx_path.stem,
            "fbx_kb": round(fbx_path.stat().st_size / 1024, 1),
            "meshes": len(meshes),
            "polys": polys,
            "linked_textures": len(tex_imgs),
            "missing_textures": len(missing),
            "missing_paths": missing,
            "size_m": [round(size.x, 2), round(size.y, 2), round(size.z, 2)],
            "render": str(out_png),
        }
        report.append(info)
        print(
            f"[QC PASS={len(missing)==0}] {fbx_path.stem}: {info['fbx_kb']}KB | "
            f"meshes={len(meshes)} | polys={polys} | tex={len(tex_imgs)} | missing={len(missing)}"
        )

    (out_dir / "qc_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if any_missing:
        raise RuntimeError("检测到外链贴图缺失，请查看 qc_report.json 中的 missing_paths！")
    print(f"=== 全部 {len(report)} 个 FBX 空白场景重导校验通过（missing=0） ===")


def run_stitch(args):
    from PIL import Image, ImageDraw, ImageFont

    out_dir = Path(args.out_dir)
    report = json.loads((out_dir / "qc_report.json").read_text(encoding="utf-8"))
    by_name = {r["name"]: r for r in report}

    def get_font(size=22):
        for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
            if Path(p).exists():
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    def fit_square(im: Image.Image, size=440, bg=(24, 30, 38)):
        im = im.convert("RGB")
        w, h = im.size
        sc = min(size / w, size / h)
        nw, nh = int(w * sc), int(h * sc)
        canvas = Image.new("RGB", (size, size), bg)
        canvas.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((size - nw) // 2, (size - nh) // 2))
        return canvas

    # 1. 全景总览表
    cell, hdr, pad = 440, 56, 16
    cols = min(4, max(1, len(report)))
    rows = (len(report) + cols - 1) // cols
    W = pad + cols * (cell + pad)
    H = 70 + rows * (cell + hdr + pad) + pad
    sheet = Image.new("RGB", (W, H), (16, 20, 26))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 18), args.title, fill=(235, 240, 248), font=get_font(26))

    font_t, font_s = get_font(22), get_font(16)
    for idx, info in enumerate(report):
        rr, cc = divmod(idx, cols)
        x0 = pad + cc * (cell + pad)
        y0 = 70 + rr * (cell + hdr + pad)
        sheet.paste(fit_square(Image.open(info["render"]), cell), (x0, y0))
        draw.rectangle([x0, y0 + cell, x0 + cell, y0 + cell + hdr], fill=(26, 33, 42))
        draw.text((x0 + 10, y0 + cell + 6), info["name"], fill=(242, 232, 205), font=font_t)
        meta = f"{info['fbx_kb']}KB | {info['polys']}面 | {info['linked_textures']}贴图(缺{info['missing_textures']})"
        draw.text((x0 + 10, y0 + cell + 33), meta, fill=(160, 185, 205), font=font_s)

    sheet_path = out_dir / "all_fbx_qc_sheet.png"
    sheet.save(sheet_path)
    print(f"=== 总览图已生成: {sheet_path} ===")

    # 2. 若提供了 2D 原画对照表，则自动拼合 2D-vs-3D 对比图
    if args.ref_map and Path(args.ref_map).exists():
        ref_map = json.loads(Path(args.ref_map).read_text(encoding="utf-8"))
        pairs = [(k, v) for k, v in ref_map.items() if k in by_name and Path(v).exists()]
        if pairs:
            cw = 420
            per_row = 2 if len(pairs) > 1 else 1
            n_rows = (len(pairs) + per_row - 1) // per_row
            pair_w = cw * 2 + 8
            W2 = pad + per_row * (pair_w + pad * 2)
            H2 = 66 + n_rows * (cw + 44 + pad) + pad
            cv = Image.new("RGB", (W2, H2), (16, 20, 26))
            dr = ImageDraw.Draw(cv)
            dr.text((20, 16), f"{args.title} — 2D 原画 vs 3D FBX 对比", fill=(235, 240, 248), font=get_font(26))
            for idx, (name, ref_path) in enumerate(pairs):
                rr, cc = divmod(idx, per_row)
                x0 = pad + cc * (pair_w + pad * 2)
                y0 = 66 + rr * (cw + 44 + pad)
                cv.paste(fit_square(Image.open(ref_path), cw), (x0, y0))
                cv.paste(fit_square(Image.open(by_name[name]["render"]), cw), (x0 + cw + 8, y0))
                dr.rectangle([x0, y0 + cw, x0 + pair_w, y0 + cw + 40], fill=(26, 33, 42))
                dr.text((x0 + 12, y0 + cw + 8), f"左：2D原画 ({name})      右：3D FBX 实景", fill=(242, 232, 205), font=get_font(20))
            cmp_path = out_dir / "compare_2d_vs_3d.png"
            cv.save(cmp_path)
            print(f"=== 2D/3D 对比图已生成: {cmp_path} ===")


if __name__ == "__main__":
    parsed = parse_args()
    if parsed.stitch_only:
        run_stitch(parsed)
    else:
        run_blender_qc(parsed)
