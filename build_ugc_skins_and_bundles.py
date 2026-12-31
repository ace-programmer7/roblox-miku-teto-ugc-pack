"""
build_ugc_skins_and_bundles.py
Generates 4 complete smooth R15 Anime-Stylized Roblox Skins + 10 standalone
Roblox UGC-compliant Accessories in Blender 5.3, all textured via a single
1024x1024 UV Color Palette Atlas (1 material per mesh, < 4,000 triangles per UGC item).

Outputs:
  - textures/UGC_Palette_1024.png
  - exports/separate_accessories/*.fbx   (10 standalone UGC items, <4k tris each, centered)
  - exports/full_bundles/*.fbx           (4 rigged R15 skins: BodyOnly + CompletePack)
  - Skins_And_Accessories_Catalog.blend
  - Skins_And_Accessories_Sheet.png      (Visual catalog preview render)
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

BASE_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
TEX_DIR = os.path.join(BASE_DIR, "textures")
SEP_DIR = os.path.join(BASE_DIR, "exports", "separate_accessories")
BUN_DIR = os.path.join(BASE_DIR, "exports", "full_bundles")

for d in (TEX_DIR, SEP_DIR, BUN_DIR):
    os.makedirs(d, exist_ok=True)

# 4x4 Swatch Palette (16 colors) -> 1024x1024 PNG
PALETTE = {
    "skin":         (0, 0, (1.00, 0.87, 0.82, 1.0)),
    "charcoal":     (1, 0, (0.14, 0.15, 0.19, 1.0)),
    "silver_shirt": (2, 0, (0.82, 0.85, 0.89, 1.0)),
    "pure_white":   (3, 0, (0.96, 0.98, 1.00, 1.0)),

    "teto_red":     (0, 1, (0.88, 0.16, 0.28, 1.0)),
    "teto_dark":    (1, 1, (0.24, 0.22, 0.27, 1.0)),
    "baguette":     (2, 1, (0.85, 0.56, 0.23, 1.0)),
    "baguette_cut": (3, 1, (0.97, 0.84, 0.55, 1.0)),

    "miku_teal":    (0, 2, (0.14, 0.80, 0.78, 1.0)),
    "miku_cyan":    (1, 2, (0.30, 0.95, 0.92, 1.0)),
    "leek_green":   (2, 2, (0.22, 0.74, 0.34, 1.0)),
    "leek_white":   (3, 2, (0.94, 0.97, 0.88, 1.0)),

    "sakura_pink":  (0, 3, (0.99, 0.58, 0.76, 1.0)),
    "sakura_deep":  (1, 3, (0.90, 0.28, 0.54, 1.0)),
    "snow_blue":    (2, 3, (0.48, 0.79, 0.98, 1.0)),
    "snow_navy":    (3, 3, (0.18, 0.34, 0.58, 1.0)),
}


def generate_palette_texture(filepath):
    size = 1024
    cell = size // 4
    img = bpy.data.images.new("UGC_Palette", width=size, height=size, alpha=False)
    pixels = [0.0] * (size * size * 4)

    grid = {}
    for _, (gx, gy, rgba) in PALETTE.items():
        grid[(gx, gy)] = rgba

    for y in range(size):
        gy = min(3, y // cell)
        for x in range(size):
            gx = min(3, x // cell)
            r, g, b, a = grid.get((gx, gy), (1.0, 1.0, 1.0, 1.0))
            idx = (y * size + x) * 4
            pixels[idx] = r
            pixels[idx + 1] = g
            pixels[idx + 2] = b
            pixels[idx + 3] = a

    img.pixels.foreach_set(pixels)
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    return img


def make_ugc_material(img):
    mat = bpy.data.materials.new("Mat_RobloxUGC")
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.38
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = 'Closest'
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def assign_swatch_uv(obj, swatch_name, mat):
    """Maps all UVs of mesh obj to the center of the chosen palette swatch and assigns single UGC material."""
    gx, gy, _ = PALETTE[swatch_name]
    u = (gx + 0.5) / 4.0
    v = (gy + 0.5) / 4.0

    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for loop_uv in uv_layer:
        loop_uv.uv = (u, v)

    mesh.materials.clear()
    mesh.materials.append(mat)


def make_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_rounded_part(name, location, scale, swatch, mat, subdiv=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    mod = obj.modifiers.new("Subsurf", 'SUBSURF')
    mod.levels = subdiv
    mod.render_levels = subdiv
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    make_smooth(obj)
    assign_swatch_uv(obj, swatch, mat)
    return obj


def add_tapered_curve_tube(name, points_radii, swatch, mat, bevel_res=4, res_u=12):
    curve_data = bpy.data.curves.new(name + "_Curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = res_u
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = bevel_res
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new('CATMULL_ROM' if 'CATMULL_ROM' in {i.identifier for i in bpy.types.Spline.bl_rna.properties['type'].enum_items} else 'NURBS')
    spline.points.add(len(points_radii) - 1)
    for i, (pt, rad) in enumerate(points_radii):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
    if spline.type == 'NURBS':
        spline.use_endpoint_u = True

    curve_obj = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(curve_obj)
    bpy.context.view_layer.objects.active = curve_obj
    curve_obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.select_all(action='DESELECT')
    make_smooth(curve_obj)
    assign_swatch_uv(curve_obj, swatch, mat)
    return curve_obj


def join_meshes(objs, final_name, origin_pos=None):
    bpy.ops.object.select_all(action='DESELECT')
    valid = [o for o in objs if o is not None and o.type == 'MESH']
    for o in valid:
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    if len(valid) > 1:
        bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = final_name
    if origin_pos is not None:
        saved = bpy.context.scene.cursor.location.copy()
        bpy.context.scene.cursor.location = Vector(origin_pos)
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        bpy.context.scene.cursor.location = saved
    bpy.ops.object.select_all(action='DESELECT')
    return joined


def count_triangles(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    tris = len(bm.faces)
    bm.free()
    return tris


# ---------------- ACCESSORY BUILDERS (All centered around character rig or origin) ----------------

def build_hair_cap_and_bangs(center, hair_swatch, mat):
    parts = []
    cx, cy, cz = center
    # Cranial hair dome shifted slightly back/up so the cute peach face & eyes are clearly visible!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=10, radius=0.39, location=(cx, cy + 0.08, cz + 0.08))
    dome = bpy.context.active_object
    dome.scale = (1.05, 1.02, 0.96)
    bpy.ops.object.transform_apply(scale=True)
    make_smooth(dome)
    assign_swatch_uv(dome, hair_swatch, mat)
    parts.append(dome)

    # Stylized anime front bangs framing the forehead above the eyes
    for bx, length in ((-0.19, 0.05), (0.0, 0.02), (0.19, 0.05)):
        strand = add_tapered_curve_tube(
            "Bang",
            [
                ((cx + bx * 0.55, cy - 0.16, cz + 0.33), 0.078),
                ((cx + bx,        cy - 0.33, cz + 0.20), 0.082),
                ((cx + bx * 1.08, cy - 0.36, cz + 0.04 - length), 0.018),
            ],
            hair_swatch, mat, bevel_res=3, res_u=6
        )
        parts.append(strand)
    return parts


def build_miku_hair(center, hair_swatch, accent_swatch, mat, mode="miku"):
    cx, cy, cz = center
    parts = build_hair_cap_and_bangs(center, hair_swatch, mat)

    # Iconic long flowing Twin-Tails
    for side in (-1, 1):
        pts = [
            ((cx + side * 0.36, cy + 0.05, cz + 0.22), 0.11),
            ((cx + side * 0.56, cy + 0.10, cz + 0.05), 0.14),
            ((cx + side * 0.66, cy + 0.14, cz - 0.45), 0.15),
            ((cx + side * 0.72, cy + 0.12, cz - 0.98), 0.12),
            ((cx + side * 0.65, cy + 0.06, cz - 1.48), 0.03),
        ]
        parts.append(add_tapered_curve_tube(f"TwinTail_{side}", pts, hair_swatch, mat, bevel_res=3, res_u=8))

        # Hair tie / clip
        bpy.ops.mesh.primitive_torus_add(
            major_segments=16, minor_segments=8, major_radius=0.12, minor_radius=0.032,
            location=(cx + side * 0.42, cy + 0.06, cz + 0.20),
            rotation=(0, math.radians(side * 55), 0)
        )
        clip = bpy.context.active_object
        make_smooth(clip)
        assign_swatch_uv(clip, accent_swatch, mat)
        parts.append(clip)

        if mode == "miku":
            # Cyber Headphones
            ear = add_rounded_part(f"HP_Ear_{side}", (cx + side * 0.39, cy - 0.02, cz + 0.02), (0.09, 0.22, 0.24), "charcoal", mat, 1)
            glow = add_rounded_part(f"HP_Glow_{side}", (cx + side * 0.43, cy - 0.02, cz + 0.02), (0.04, 0.15, 0.16), "miku_cyan", mat, 1)
            parts.extend([ear, glow])
        elif mode == "sakura":
            # 5-petal Cherry Blossom Hairpin
            for p_i in range(5):
                ang = p_i * (2 * math.pi / 5.0)
                px = cx + side * 0.45 + 0.04 * side
                py = cy - 0.06 + math.cos(ang) * 0.075
                pz = cz + 0.22 + math.sin(ang) * 0.075
                petal = add_rounded_part(f"SakuraPetal_{side}_{p_i}", (px, py, pz), (0.03, 0.065, 0.065), "pure_white", mat, 1)
                parts.append(petal)
        elif mode == "snow":
            # 6-point Snowflake Hair Ornament
            for s_i in range(3):
                bpy.ops.mesh.primitive_cube_add(
                    size=1.0,
                    location=(cx + side * 0.47, cy - 0.06, cz + 0.22),
                    rotation=(math.radians(s_i * 60), 0, 0)
                )
                bar = bpy.context.active_object
                bar.scale = (0.025, 0.03, 0.22)
                bpy.ops.object.transform_apply(scale=True)
                assign_swatch_uv(bar, "pure_white", mat)
                parts.append(bar)

    if mode == "miku":
        # Headband arc
        band = add_tapered_curve_tube(
            "HP_Band",
            [
                ((cx - 0.38, cy - 0.02, cz + 0.10), 0.03),
                ((cx,        cy - 0.02, cz + 0.45), 0.032),
                ((cx + 0.38, cy - 0.02, cz + 0.10), 0.03),
            ],
            "charcoal", mat, bevel_res=3, res_u=8
        )
        parts.append(band)

    return join_meshes(parts, f"UGC_{mode.capitalize()}_Hair", origin_pos=center)


def build_teto_drill_hair(center, mat):
    cx, cy, cz = center
    parts = build_hair_cap_and_bangs(center, "teto_red", mat)

    # Iconic Twin Conical Spiral Drills (tapered at top & bottom, < 3,500 tris)!
    for side in (-1, 1):
        helix_pts = [((cx + side * 0.38, cy + 0.06, cz + 0.24), 0.025)]
        turns = 3.5
        steps = 18
        for i in range(steps):
            t = i / (steps - 1)
            ang = t * turns * 2.0 * math.pi * side
            cone_r = (1.0 - t * 0.80) * 0.16
            tube_r = (0.045 if i == 0 else (1.0 - t * 0.72) * 0.085 + 0.015)
            hx = cx + side * (0.50 + t * 0.10) + math.cos(ang) * cone_r
            hy = cy + 0.06 + math.sin(ang) * cone_r
            hz = cz + 0.18 - t * 1.12
            helix_pts.append(((hx, hy, hz), tube_r))

        parts.append(add_tapered_curve_tube(f"TetoDrill_{side}", helix_pts, "teto_red", mat, bevel_res=3, res_u=4))

        # Hair ribbon bow
        bow = add_rounded_part(f"TetoRibbon_{side}", (cx + side * 0.43, cy + 0.04, cz + 0.24), (0.08, 0.18, 0.10), "charcoal", mat, 1)
        parts.append(bow)

    return join_meshes(parts, "UGC_Teto_TwinDrills_Hair", origin_pos=center)


def build_baguette_prop(center, mat):
    cx, cy, cz = center
    parts = []
    # Curved artisan baguette loaf
    loaf = add_tapered_curve_tube(
        "BaguetteLoaf",
        [
            ((cx - 0.42, cy + 0.04, cz - 0.16), 0.045),
            ((cx - 0.15, cy,        cz - 0.05), 0.115),
            ((cx + 0.15, cy,        cz + 0.05), 0.115),
            ((cx + 0.42, cy + 0.04, cz + 0.16), 0.045),
        ],
        "baguette", mat, bevel_res=5, res_u=10
    )
    parts.append(loaf)

    # 4 Golden diagonal score slashes on top
    for i in range(4):
        t = (i - 1.5) * 0.16
        slash = add_rounded_part(
            f"Score_{i}",
            (cx + t, cy - 0.085, cz + t * 0.36),
            (0.045, 0.04, 0.12),
            "baguette_cut", mat, 1
        )
        slash.rotation_euler = (0, math.radians(32), math.radians(22))
        bpy.ops.object.transform_apply(rotation=True)
        parts.append(slash)

    return join_meshes(parts, "UGC_Teto_FrenchBaguette", origin_pos=center)


def build_leek_prop(center, mat):
    cx, cy, cz = center
    parts = []
    stalk = add_tapered_curve_tube(
        "LeekStalk",
        [
            ((cx - 0.12, cy, cz - 0.42), 0.068),
            ((cx,        cy, cz + 0.04), 0.062),
            ((cx + 0.06, cy, cz + 0.18), 0.055),
        ],
        "leek_white", mat, bevel_res=4, res_u=8
    )
    parts.append(stalk)

    leaf_a = add_tapered_curve_tube(
        "LeekLeafA",
        [
            ((cx + 0.05, cy, cz + 0.15), 0.052),
            ((cx + 0.20, cy + 0.03, cz + 0.42), 0.042),
            ((cx + 0.34, cy + 0.05, cz + 0.68), 0.012),
        ],
        "leek_green", mat, bevel_res=4, res_u=8
    )
    leaf_b = add_tapered_curve_tube(
        "LeekLeafB",
        [
            ((cx + 0.05, cy, cz + 0.15), 0.050),
            ((cx - 0.05, cy - 0.03, cz + 0.45), 0.040),
            ((cx - 0.14, cy - 0.05, cz + 0.70), 0.012),
        ],
        "leek_green", mat, bevel_res=4, res_u=8
    )
    parts.extend([leaf_a, leaf_b])
    return join_meshes(parts, "UGC_Miku_GreenOnion_Leek", origin_pos=center)


def build_ita_backpack(center, main_swatch, trim_swatch, mat, name):
    cx, cy, cz = center
    parts = []
    body = add_rounded_part("BagBody", (cx, cy, cz), (0.56, 0.26, 0.64), main_swatch, mat, 2)
    window = add_rounded_part("BagWindow", (cx, cy + 0.11, cz - 0.04), (0.38, 0.08, 0.36), "pure_white", mat, 2)
    pocket = add_rounded_part("BagPocket", (cx, cy + 0.12, cz - 0.20), (0.42, 0.09, 0.18), trim_swatch, mat, 1)
    parts.extend([body, window, pocket])

    # Top carry loop + twin shoulder straps
    handle = add_tapered_curve_tube(
        "BagHandle",
        [
            ((cx - 0.11, cy, cz + 0.30), 0.024),
            ((cx,        cy, cz + 0.42), 0.024),
            ((cx + 0.11, cy, cz + 0.30), 0.024),
        ],
        trim_swatch, mat, bevel_res=3, res_u=6
    )
    parts.append(handle)

    for side in (-1, 1):
        strap = add_tapered_curve_tube(
            f"BagStrap_{side}",
            [
                ((cx + side * 0.16, cy - 0.12, cz + 0.24), 0.028),
                ((cx + side * 0.20, cy - 0.26, cz + 0.02), 0.028),
                ((cx + side * 0.16, cy - 0.12, cz - 0.24), 0.028),
            ],
            "charcoal", mat, bevel_res=3, res_u=6
        )
        parts.append(strap)

    return join_meshes(parts, name, origin_pos=center)


def build_snow_scarf_and_bow(neck_center, back_center, mat):
    nx, ny, nz = neck_center
    bx, by, bz = back_center
    parts = []

    # Cozy wrapped neck scarf ring
    bpy.ops.mesh.primitive_torus_add(
        major_segments=24, minor_segments=10, major_radius=0.26, minor_radius=0.085,
        location=(nx, ny, nz)
    )
    ring = bpy.context.active_object
    make_smooth(ring)
    assign_swatch_uv(ring, "pure_white", mat)
    parts.append(ring)

    # Hanging front scarf tails
    for idx, sx in enumerate((-0.09, 0.09)):
        tail = add_rounded_part(
            f"ScarfTail_{idx}",
            (nx + sx, ny - 0.25, nz - 0.24 - idx * 0.06),
            (0.12, 0.05, 0.42),
            "snow_blue" if idx == 1 else "pure_white",
            mat, 1
        )
        parts.append(tail)

    # Giant Back Dress Bow
    knot = add_rounded_part("BowKnot", (bx, by, bz), (0.16, 0.14, 0.16), "snow_navy", mat, 1)
    parts.append(knot)
    for side in (-1, 1):
        wing = add_rounded_part(f"BowWing_{side}", (bx + side * 0.28, by + 0.03, bz + 0.04), (0.42, 0.10, 0.28), "snow_blue", mat, 2)
        wing.rotation_euler = (0, math.radians(side * -14), 0)
        bpy.ops.object.transform_apply(rotation=True)
        ribbon = add_rounded_part(f"BowTail_{side}", (bx + side * 0.18, by + 0.03, bz - 0.34), (0.14, 0.06, 0.52), "snow_navy", mat, 1)
        ribbon.rotation_euler = (0, math.radians(side * 12), 0)
        bpy.ops.object.transform_apply(rotation=True)
        parts.extend([wing, ribbon])

    return join_meshes(parts, "UGC_SnowMiku_ScarfAndBow", origin_pos=neck_center)


# ---------------- FULL R15 RIGGED CHARACTER BUILDER ----------------

def build_r15_character(skin_cfg, base_x, mat):
    """Builds a smooth stylized R15 15-part character + R15 Armature at base_x."""
    top_sw = skin_cfg["top_swatch"]
    skirt_sw = skin_cfg["skirt_swatch"]
    tie_sw = skin_cfg["tie_swatch"]
    boot_sw = skin_cfg["boot_swatch"]
    sleeve_sw = skin_cfg["sleeve_swatch"]

    # Create R15 Armature
    arm_data = bpy.data.armatures.new(f"R15_Armature_{skin_cfg['id']}")
    arm_obj = bpy.data.objects.new(f"R15_{skin_cfg['name']}", arm_data)
    arm_obj.location = (base_x, 0.0, 0.0)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    bones_spec = {
        "HumanoidRootPart": ((0, 0, 1.05), (0, 0, 1.25), None),
        "LowerTorso":       ((0, 0, 1.00), (0, 0, 1.22), "HumanoidRootPart"),
        "UpperTorso":       ((0, 0, 1.22), (0, 0, 1.78), "LowerTorso"),
        "Head":             ((0, 0, 1.82), (0, 0, 2.35), "UpperTorso"),
    }
    for side_name, s in (("Left", -1), ("Right", 1)):
        bones_spec[f"{side_name}UpperArm"] = ((s * 0.44, 0, 1.72), (s * 0.52, 0, 1.36), "UpperTorso")
        bones_spec[f"{side_name}LowerArm"] = ((s * 0.52, 0, 1.36), (s * 0.58, 0, 1.00), f"{side_name}UpperArm")
        bones_spec[f"{side_name}Hand"]     = ((s * 0.58, 0, 1.00), (s * 0.60, 0, 0.86), f"{side_name}LowerArm")
        bones_spec[f"{side_name}UpperLeg"] = ((s * 0.19, 0, 1.00), (s * 0.19, 0, 0.54), "LowerTorso")
        bones_spec[f"{side_name}LowerLeg"] = ((s * 0.19, 0, 0.54), (s * 0.19, 0, 0.14), f"{side_name}UpperLeg")
        bones_spec[f"{side_name}Foot"]     = ((s * 0.19, 0, 0.14), (s * 0.19, -0.14, 0.02), f"{side_name}LowerLeg")

    ebones = {}
    for bname, (h, t, parent) in bones_spec.items():
        b = arm_data.edit_bones.new(bname)
        b.head = Vector(h)
        b.tail = Vector(t)
        ebones[bname] = b
    for bname, (_, _, parent) in bones_spec.items():
        if parent:
            ebones[bname].parent = ebones[parent]

    bpy.ops.object.mode_set(mode='OBJECT')

    # Build 15 smooth stylized R15 geo parts
    geo_parts = []

    def bind_part(obj, bone_name):
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
        mod = obj.modifiers.new("Armature", 'ARMATURE')
        mod.object = arm_obj
        obj.parent = arm_obj
        obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
        geo_parts.append(obj)

    # Head + cute anime eyes & neck joined seamlessly into Head_Geo
    head_base = add_rounded_part("Head_Base", (base_x, 0, 2.06), (0.78, 0.74, 0.78), "skin", mat, 2)
    neck_base = add_rounded_part("Neck_Base", (base_x, 0, 1.77), (0.26, 0.26, 0.26), "skin", mat, 1)
    eye_sw = "teto_red" if skin_cfg["id"] == "teto" else ("sakura_deep" if skin_cfg["id"] == "sakura" else ("snow_navy" if skin_cfg["id"] == "snow" else "miku_teal"))
    eye_l = add_rounded_part("Eye_L", (base_x - 0.14, -0.30, 2.01), (0.09, 0.05, 0.13), eye_sw, mat, 1)
    eye_r = add_rounded_part("Eye_R", (base_x + 0.14, -0.30, 2.01), (0.09, 0.05, 0.13), eye_sw, mat, 1)
    head = join_meshes([head_base, neck_base, eye_l, eye_r], f"{skin_cfg['id']}_Head_Geo", origin_pos=(base_x, 0, 2.06))
    bind_part(head, "Head")

    # UpperTorso + Collar + Tie accent joined seamlessly into UpperTorso_Geo
    ut = add_rounded_part("UT_Base", (base_x, 0, 1.48), (0.76, 0.48, 0.72), top_sw, mat, 2)
    tie = add_rounded_part("UT_Tie", (base_x, -0.21, 1.45), (0.16, 0.08, 0.44), tie_sw, mat, 1)
    upper_torso = join_meshes([ut, tie], f"{skin_cfg['id']}_UpperTorso_Geo", origin_pos=(base_x, 0, 1.48))
    bind_part(upper_torso, "UpperTorso")

    # LowerTorso (flared anime pleated skirt silhouette overlapping waist smoothly!)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.54, radius2=0.30, depth=0.50, location=(base_x, 0, 1.08))
    skirt = bpy.context.active_object
    skirt.scale = (1.0, 0.84, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    make_smooth(skirt)
    assign_swatch_uv(skirt, skirt_sw, mat)
    skirt.name = f"{skin_cfg['id']}_LowerTorso_Geo"
    bind_part(skirt, "LowerTorso")

    for side_name, s in (("Left", -1), ("Right", 1)):
        ua = add_rounded_part(f"{skin_cfg['id']}_{side_name}UpperArm_Geo", (base_x + s * 0.42, 0, 1.54), (0.27, 0.27, 0.48), "skin", mat, 2)
        la = add_rounded_part(f"{skin_cfg['id']}_{side_name}LowerArm_Geo", (base_x + s * 0.48, 0, 1.18), (0.30, 0.30, 0.48), sleeve_sw, mat, 2)
        hd = add_rounded_part(f"{skin_cfg['id']}_{side_name}Hand_Geo",     (base_x + s * 0.51, 0, 0.92), (0.22, 0.22, 0.22), "skin", mat, 1)
        bind_part(ua, f"{side_name}UpperArm")
        bind_part(la, f"{side_name}LowerArm")
        bind_part(hd, f"{side_name}Hand")

        ul = add_rounded_part(f"{skin_cfg['id']}_{side_name}UpperLeg_Geo", (base_x + s * 0.18, 0, 0.74), (0.31, 0.31, 0.56), "skin", mat, 2)
        ll = add_rounded_part(f"{skin_cfg['id']}_{side_name}LowerLeg_Geo", (base_x + s * 0.18, 0, 0.35), (0.30, 0.30, 0.54), boot_sw, mat, 2)
        ft = add_rounded_part(f"{skin_cfg['id']}_{side_name}Foot_Geo",     (base_x + s * 0.18, -0.06, 0.09), (0.30, 0.42, 0.22), boot_sw, mat, 1)
        bind_part(ul, f"{side_name}UpperLeg")
        bind_part(ll, f"{side_name}LowerLeg")
        bind_part(ft, f"{side_name}Foot")

    return arm_obj, geo_parts


def export_standalone_ugc(obj, filename):
    """Duplicates obj, moves to world origin (0,0,0) as required by Roblox UGC importer, exports FBX, removes temp copy."""
    dup = obj.copy()
    dup.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(dup)
    dup.parent = None
    dup.location = (0.0, 0.0, 0.0)
    dup.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action='DESELECT')
    dup.select_set(True)
    bpy.context.view_layer.objects.active = dup

    out_path = os.path.join(SEP_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        axis_forward='-Z',
        axis_up='Y',
        apply_unit_scale=True,
        path_mode='COPY',
        embed_textures=True,
    )
    tris = count_triangles(dup)
    bpy.data.objects.remove(dup, do_unlink=True)
    return out_path, tris


def export_bundle(objs_to_select, filename):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs_to_select:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs_to_select[0]
    out_path = os.path.join(BUN_DIR, filename)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        axis_forward='-Z',
        axis_up='Y',
        apply_unit_scale=True,
        add_leaf_bones=False,
        path_mode='COPY',
        embed_textures=True,
    )
    return out_path


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_path = os.path.join(TEX_DIR, "UGC_Palette_1024.png")
    img = generate_palette_texture(tex_path)
    mat = make_ugc_material(img)

    skins = [
        {
            "id": "teto", "name": "KasaneTeto", "x": -3.6,
            "top_swatch": "teto_dark", "skirt_swatch": "charcoal",
            "tie_swatch": "teto_red", "sleeve_swatch": "teto_dark", "boot_swatch": "charcoal",
        },
        {
            "id": "miku", "name": "HatsuneMiku", "x": -1.2,
            "top_swatch": "silver_shirt", "skirt_swatch": "charcoal",
            "tie_swatch": "miku_teal", "sleeve_swatch": "charcoal", "boot_swatch": "charcoal",
        },
        {
            "id": "sakura", "name": "SakuraMiku", "x": 1.2,
            "top_swatch": "pure_white", "skirt_swatch": "sakura_pink",
            "tie_swatch": "sakura_deep", "sleeve_swatch": "sakura_pink", "boot_swatch": "sakura_deep",
        },
        {
            "id": "snow", "name": "SnowMiku", "x": 3.6,
            "top_swatch": "pure_white", "skirt_swatch": "snow_blue",
            "tie_swatch": "snow_navy", "sleeve_swatch": "pure_white", "boot_swatch": "snow_navy",
        },
    ]

    report = {"separate_accessories": [], "full_bundles": []}

    # Build all 4 Full R15 Skins + their fitted accessories + front display copies!
    for cfg in skins:
        bx = cfg["x"]
        arm, body_parts = build_r15_character(cfg, bx, mat)
        head_pos = (bx, 0.0, 2.12)
        back_pos = (bx, 0.28, 1.48)

        fitted_accessories = []

        if cfg["id"] == "teto":
            hair = build_teto_drill_hair(head_pos, mat)
            bag = build_ita_backpack(back_pos, "teto_red", "charcoal", mat, "UGC_Teto_ItaBackpack")
            bag_disp = bag.copy()
            bag_disp.location = (bx + 0.52, -0.68, 0.35)
            bpy.context.scene.collection.objects.link(bag_disp)
            baguette = build_baguette_prop((bx - 0.55, -0.68, 0.42), mat)
            fitted_accessories = [hair, bag, baguette]

            for acc, fname in [
                (hair, "UGC_Teto_TwinDrills_Hair.fbx"),
                (bag, "UGC_Teto_ItaBackpack.fbx"),
                (baguette, "UGC_Teto_FrenchBaguette.fbx"),
            ]:
                p, t = export_standalone_ugc(acc, fname)
                report["separate_accessories"].append({"file": fname, "triangles": t, "under_4k_limit": t <= 4000})

        elif cfg["id"] == "miku":
            hair = build_miku_hair(head_pos, "miku_teal", "teto_red", mat, mode="miku")
            bag = build_ita_backpack(back_pos, "miku_teal", "charcoal", mat, "UGC_Miku_ItaBackpack")
            bag_disp = bag.copy()
            bag_disp.location = (bx - 0.52, -0.68, 0.35)
            bpy.context.scene.collection.objects.link(bag_disp)
            leek = build_leek_prop((bx + 0.55, -0.68, 0.52), mat)
            fitted_accessories = [hair, bag, leek]

            for acc, fname in [
                (hair, "UGC_Miku_TwinTails_Hair.fbx"),
                (bag, "UGC_Miku_ItaBackpack.fbx"),
                (leek, "UGC_Miku_GreenOnion_Leek.fbx"),
            ]:
                p, t = export_standalone_ugc(acc, fname)
                report["separate_accessories"].append({"file": fname, "triangles": t, "under_4k_limit": t <= 4000})

        elif cfg["id"] == "sakura":
            hair = build_miku_hair(head_pos, "sakura_pink", "sakura_deep", mat, mode="sakura")
            bag = build_ita_backpack(back_pos, "sakura_pink", "sakura_deep", mat, "UGC_SakuraMiku_PlushBag")
            # Place a display copy of Sakura bag in front too so it's visible in the catalog sheet
            bag_front = bag.copy()
            bag_front.location = (bx, -0.68, 0.35)
            bpy.context.scene.collection.objects.link(bag_front)
            fitted_accessories = [hair, bag]

            for acc, fname in [
                (hair, "UGC_SakuraMiku_TwinTails_Hair.fbx"),
                (bag, "UGC_SakuraMiku_PlushBag.fbx"),
            ]:
                p, t = export_standalone_ugc(acc, fname)
                report["separate_accessories"].append({"file": fname, "triangles": t, "under_4k_limit": t <= 4000})

        elif cfg["id"] == "snow":
            hair = build_miku_hair(head_pos, "snow_blue", "pure_white", mat, mode="snow")
            scarf_bow = build_snow_scarf_and_bow((bx, 0.0, 1.80), (bx, 0.25, 1.18), mat)
            fitted_accessories = [hair, scarf_bow]

            for acc, fname in [
                (hair, "UGC_SnowMiku_TwinTails_Hair.fbx"),
                (scarf_bow, "UGC_SnowMiku_ScarfAndBow.fbx"),
            ]:
                p, t = export_standalone_ugc(acc, fname)
                report["separate_accessories"].append({"file": fname, "triangles": t, "under_4k_limit": t <= 4000})

        # Export Body-Only R15 Bundle + Complete Pack (R15 + All Fitted Accessories)
        b_only = export_bundle([arm] + body_parts, f"Bundle_{cfg['name']}_BodyOnly_R15.fbx")
        b_full = export_bundle([arm] + body_parts + fitted_accessories, f"Bundle_{cfg['name']}_CompletePack.fbx")
        report["full_bundles"].append({
            "character": cfg["name"],
            "body_only_fbx": os.path.basename(b_only),
            "complete_pack_fbx": os.path.basename(b_full),
        })

    # Clean studio floor + lighting + catalog camera render
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "StudioBackdropFloor"
    floor_mat = bpy.data.materials.new("Mat_StudioFloor")
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.07, 0.08, 0.12, 1.0)
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.24
    floor.data.materials.append(floor_mat)

    scene = bpy.context.scene
    engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items}
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900

    scene.world = bpy.data.worlds.new("CatalogWorld")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.09, 0.10, 0.16, 1.0)
        bg.inputs["Strength"].default_value = 1.1

    cam_loc = Vector((0.0, -9.8, 1.85))
    cam_rot = (Vector((0.0, 0.0, 1.22)) - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add(location=cam_loc, rotation=cam_rot)
    cam = bpy.context.active_object
    cam.data.lens = 30
    scene.camera = cam

    for lx, ly, lz, energy, col in [
        (0.0, -5.5, 4.8, 950.0, (1.0, 0.98, 0.96)),
        (-5.0, -3.5, 3.2, 450.0, (1.0, 0.65, 0.75)),
        (5.0, -3.5, 3.2, 450.0, (0.65, 0.90, 1.0)),
        (0.0, 4.2, 3.8, 500.0, (0.85, 0.92, 1.0)),
    ]:
        l_loc = Vector((lx, ly, lz))
        l_rot = (Vector((0.0, 0.0, 1.3)) - l_loc).to_track_quat('-Z', 'Y').to_euler()
        bpy.ops.object.light_add(type='AREA', location=l_loc, rotation=l_rot)
        lt = bpy.context.active_object
        lt.data.energy = energy
        lt.data.color = col
        lt.data.size = 4.5

    blend_out = os.path.join(BASE_DIR, "Skins_And_Accessories_Catalog.blend")
    png_out = os.path.join(BASE_DIR, "Skins_And_Accessories_Sheet.png")
    report_out = os.path.join(BASE_DIR, "ugc_export_report.json")

    with open(report_out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    scene.render.filepath = png_out
    bpy.ops.render.render(write_still=True)
    print("[UGC Pack] Export complete! Report saved to:", report_out)


if __name__ == "__main__":
    main()
