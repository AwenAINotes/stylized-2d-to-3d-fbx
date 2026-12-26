# -*- coding: utf-8 -*-
r"""
Blender 4.2 LTS 通用风格化硬表面建模、世界米制盒投影 UV 与标准/Bakin 外链 FBX 导出工具箱。

支持两种目标规格：
  - target="standard"：UE5 / Unity / Godot / Blender 通用外链 PBR FBX
  - target="bakin"：RPG Developer Bakin 原生规格（_albedo.png / _normal.png / _mask.png、
    导出前自动三角化 + use_tspace=True 切线空间 + use_space_transform=True）
"""

import math
import random
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def reset_scene():
    """彻底重置为空白 Blender 场景（无默认立方体/相机/灯光）"""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(
    name: str,
    tex_dir: Path,
    key: str,
    normal_str: float = 0.80,
    metallic: float = 0.0,
    specular_ior: float = 0.28,
    rough_const: float = 0.85,
    base_col=None,
    emit_col=None,
    emit_str: float = 0.0,
    target: str = "standard",
):
    """构建 100% 游戏引擎原生兼容的极简 Principled BSDF（支持 standard 与 bakin 两种贴图命名规范）"""
    tex_dir = Path(tex_dir)
    # 若同名旧材质已存在，先改名避让，彻底杜绝 Blender 自动给新材质加 .001 后缀导致与 Bakin .def 失配！
    existing = bpy.data.materials.get(name)
    if existing is not None:
        existing.name = f"__old_{name}"
    mat = bpy.data.materials.new(name)
    mat.name = name
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = specular_ior

    if target == "bakin":
        bc_path = tex_dir / f"T_{key}_albedo.png" if key else None
        nm_path = tex_dir / f"T_{key}_normal.png" if key else None
        rg_path = tex_dir / f"T_{key}_mask.png" if key else None
    else:
        bc_path = tex_dir / f"T_{key}_BaseColor.jpg" if key else None
        if bc_path and not bc_path.exists():
            alt = tex_dir / f"T_{key}_BaseColor.png"
            if alt.exists():
                bc_path = alt
        rg_path = tex_dir / f"T_{key}_Roughness.jpg" if key else None
        nm_path = tex_dir / f"T_{key}_Normal.jpg" if key else None

    if bc_path and bc_path.exists():
        im = bpy.data.images.load(str(bc_path), check_existing=True)
        im.colorspace_settings.name = "sRGB"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    elif base_col is not None:
        bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)

    if rg_path and rg_path.exists():
        im = bpy.data.images.load(str(rg_path), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough_const

    if nm_path and nm_path.exists() and normal_str > 0.0:
        im = bpy.data.images.load(str(nm_path), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space = "TANGENT"
        nm.inputs["Strength"].default_value = normal_str
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if emit_col is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def apply_world_box_uv(obj, tile_m: float = 1.2, rot90: bool = False):
    """世界米制尺度三向盒投影 UV：每 tile_m 米完整平铺 1 次贴图，横梁设 rot90=True 对齐横纹"""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    mat_w = obj.matrix_world
    inv = 1.0 / tile_m
    for face in bm.faces:
        n = mat_w.to_3x3() @ face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = mat_w @ loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * inv, co.y * inv
            elif ax >= ay and ax >= az:
                u, v = co.y * inv, co.z * inv
            else:
                u, v = co.x * inv, co.z * inv
            if rot90:
                u, v = v, -u
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def finish_mesh(name: str, bm: bmesh.types.BMesh, mat, tile_m: float = 1.2, rot90: bool = False, smooth: bool = False):
    """重算外法线、生成网格物体、绑定材质并自动展开世界米制盒投影 UV"""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    apply_world_box_uv(obj, tile_m=tile_m, rot90=rot90)
    return obj


def add_box(bm, center, size, bevel_w: float = 0.006, rot_euler=None):
    """生成带硬表面倒角的长方体构件"""
    sx, sy, sz = size
    mat = Matrix.Translation(Vector(center))
    if rot_euler is not None:
        mat = mat @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel_w > 0.0:
        edges = list({e for v in ret["verts"] for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel_w,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )


def add_pole(bm, p0: Vector, p1: Vector, r0: float = 0.045, r1: float = 0.040, segs: int = 12):
    """两点之间生成圆木柱/木杆/辐条"""
    p0, p1 = Vector(p0), Vector(p1)
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    mid = (p0 + p1) * 0.5
    quat = vec.normalized().to_track_quat("Z", "Y")
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=mat)


def add_tube_along_curve(bm, pts, radius: float = 0.015, segs: int = 10, closed: bool = False):
    """沿三维折线生成连续圆管（适用于麻绳、提手、弯曲推把、蔬果等）"""
    pts = [Vector(p) for p in pts]
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        bx = tang.cross(up).normalized()
        by = bx.cross(tang).normalized()
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(p + (bx * math.cos(a) + by * math.sin(a)) * radius))
        rings.append(ring)
    limit = n if closed else n - 1
    for i in range(limit):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def add_lathe_pot(bm, center_xy, z_base: float, profile_rz, segs: int = 24, wall_thick: float = 0.022):
    """旋转生成带口沿厚度与中空深度的器皿"""
    cx, cy = center_xy
    pts = list(profile_rz)
    inner = [(max(0.015, r - wall_thick), z) for r, z in reversed(profile_rz[1:])]
    full_prof = pts + inner
    rings = []
    for r, z in full_prof:
        ring = [
            bm.verts.new(
                (cx + r * math.cos(2 * math.pi * s / segs), cy + r * math.sin(2 * math.pi * s / segs), z_base + z)
            )
            for s in range(segs)
        ]
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def add_stepped_tile_row(bm, pts, half_w: float = 0.068, arch_h: float = 0.058, rng=None):
    """沿屋面曲线生成一垄真实叠压立体筒瓦"""
    if rng is None:
        rng = random.Random(42)
    profile = [
        (-half_w, -0.012),
        (-half_w * 0.72, arch_h * 0.68),
        (0.0, arch_h),
        (half_w * 0.72, arch_h * 0.68),
        (half_w, -0.012),
    ]
    n_p = len(profile)
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        tang = (p1 - p0).normalized()
        right = tang.cross(Vector((0, 0, 1)))
        right = Vector((1, 0, 0)) if right.length < 1e-4 else right.normalized()
        up_o = right.cross(tang).normalized()
        p_s = p0 - up_o * 0.004
        p_e = p1 + tang * 0.014 + up_o * (0.020 + rng.uniform(-0.003, 0.003))
        r0 = [bm.verts.new(p_s + right * px + up_o * pz) for px, pz in profile]
        r1 = [bm.verts.new(p_e + right * px + up_o * pz) for px, pz in profile]
        for s in range(n_p - 1):
            bm.faces.new((r0[s], r0[s + 1], r1[s + 1], r1[s]))
        bm.faces.new(r1)


def triangulate_all_meshes(meshes):
    """将全部待导出网格严格三角化，确保 Bakin 的 Tangent Space 切线空间 100% 生效且无 N-gon 警告"""
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


XIANJIAN_BAKIN_SHADER_NAME = "xianjian_stylized_pbr"
XIANJIAN_BAKIN_SHADER_GUID = "a8f4e29c71b34d659e20c4f81b73d5a1"


def write_bakin_def(
    export_dir: Path,
    out_name: str,
    mat_specs: list,
    shader_name: str = XIANJIAN_BAKIN_SHADER_NAME,
    shader_guid: str = XIANJIAN_BAKIN_SHADER_GUID,
):
    """
    严格按 RPG Developer Bakin 官方 .def 语法生成伴随材质定义文件，
    导入 FBX 时自动挂载自定义着色器 + AMap(反照率) + NMap(法线) + RMMap(四通道遮罩贴图)！

    mat_specs: list of dicts:
      {
        "mtl": "M_Village_WoodWarm",
        "key": "Wood_Warm",          # 自动对应 T_<key>_albedo.png / _normal.png / _mask.png
        "cull": "back",              # 草叶/薄片可设 "none"
        "albedoGain": 1.15,
        "emissive_strength": 0.0,
        "emissive_color": (1.0, 1.0, 1.0),
        "normalscl": 1.0,
      }
    """
    export_dir = Path(export_dir)
    blocks = []
    for sp in mat_specs:
        mtl = sp["mtl"]
        key = sp["key"]
        cull = sp.get("cull", "back")
        gain = sp.get("albedoGain", 1.15)
        sat = sp.get("saturation", 1.08)
        nscl = sp.get("normalscl", 1.0)
        emi_s = sp.get("emissive_strength", 0.0)
        emi_c = sp.get("emissive_color", (1.0, 1.0, 1.0))
        rim_s = sp.get("rimStrength", 0.18)

        lines = [
            f"mtl {mtl}",
            f"shader {shader_name} {shader_guid}",
            "emissiveBlink false",
            "emissiveBlinkSpeed 0.000000",
            "emissiveLinkBuildingLight false",
            "uscrollanim false",
            "vscrollanim false",
            "scrollanimspeed 0.000000 0.000000",
            "uvstepanim false",
            "uvstepanimparam 1 1 0 1.000000",
            "uvstepanim_modeluvorigin false",
            "sortindex 0",
            "castshadow true",
            "receivedecal false",
            f"cull {cull}",
            "drawOutline false",
            "outlineWidth 1.000000",
            "outlineColor 0.000000 0.000000 0.000000 1.000000",
            "overrideOutlineSetting false",
            "distanceFade false",
            "uvofs 0.000000 0.000000",
            "uvscl 1.000000 1.000000",
            f"AMap T_{key}_albedo.png",
            f"NMap T_{key}_normal.png",
            f"RMMap T_{key}_mask.png",
            "color 1.000000 1.000000 1.000000",
            f"albedoGain {gain:.6f}",
            f"saturation {sat:.6f}",
            f"normalscl {nscl:.6f}",
            "roughness 1.000000",
            "metallic 1.000000",
            "specular 1.000000",
            "wrapLight 0.480000",
            "shadowStrength 0.420000",
            "shadowTint 0.460000 0.520000 0.640000",
            "hemiStrength 0.320000",
            "skyColor 0.780000 0.880000 1.000000",
            "groundColor 0.560000 0.500000 0.400000",
            f"rimStrength {rim_s:.6f}",
            "rimPower 3.800000",
            "rimColor 1.000000 0.950000 0.860000",
            f"emissive_color {emi_c[0]:.6f} {emi_c[1]:.6f} {emi_c[2]:.6f}",
            f"emissive_strength {emi_s:.6f}",
        ]
        blocks.append("\n".join(lines))

    def_path = export_dir / f"{out_name}.def"
    # 必须严格使用 Unix LF (\n) 且末尾双换行，完全对齐 Bakin 官方 .def 字节格式（Windows CRLF 会导致 Bakin 逐行解析失败！）
    with open(def_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n\n".join(blocks) + "\n\n")
    return def_path


def export_current_scene_fbx(export_dir: Path, out_name: str, target: str = "standard", global_scale: float = 1.0):
    """按游戏引擎工业标准导出外链贴图轻量化 .fbx（target='bakin' 自动三角化 + 开启切线空间 + 空间变换）"""
    export_dir = Path(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)
    out_path = export_dir / f"{out_name}.fbx"
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]

    if target == "bakin":
        triangulate_all_meshes(meshes)

    for o in meshes:
        o.select_set(True)

    bpy.ops.export_scene.fbx(
        filepath=str(out_path),
        use_selection=True,
        global_scale=global_scale,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        use_space_transform=True,
        axis_forward="-Z",
        axis_up="Y",
        object_types={"MESH"},
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=(target == "bakin"),
        path_mode="RELATIVE",
        embed_textures=False,
    )
    polys = sum(len(o.data.polygons) for o in meshes)
    print(f"=== 导出完成 [{target}]: {out_path.name} ({out_path.stat().st_size/1024:.0f} KB | 网格={len(meshes)} | 面数={polys}) ===")
    return out_path
