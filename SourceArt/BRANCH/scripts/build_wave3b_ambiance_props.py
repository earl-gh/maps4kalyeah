r"""
BRANCH Wave 3B Micro-Ambiance Pack — 3 Lightweight Manila Dusk Ambiance Props (<=350 tris each, 0 new textures!).

Reuses existing Wave 1B master textures (M_BRANCH_Trim1896 / M_BRANCH_Trim2026) with Contract A compliance:
  - UV0="UVMap", UV1="UVMap_Lightmap"
  - Custom weighted normals (keep_custom_normals=True)
  - Linear BYTE_COLOR "Col" exported with colors_type="LINEAR", prioritize_active_color=True
  - Decorative only (no collider meshes required)
  - Strict <= 350 tris each, qa_check.py 0 errors!

Outputs (C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Kit\):
  1. SM_Prop_StreetLamp_1896.fbx      (4.6m wrought-iron Escolta colonial lamppost w/ warm lantern globe)
  2. SM_Prop_StreetLamp_2026.fbx      (5.4m Manila Avenida concrete/steel streetlamp pole)
  3. SM_Prop_CapizLanternString.fbx   (8.0m gently sagging festive Escolta capiz lantern string, pivot at anchor ends Z=0!)
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import build_vertical_slice_kit as klib  # noqa: E402

KIT_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Kit"
BLEND_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Blends\Wave3B"
QA_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\QA\Wave3B"
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\75987743-1a62-46ed-ae57-c6db09afb7bc"


def add_tapered_tube(b, rings_xyzr, segs, band, tint=0.0):
    """Build a lean closed tapered multi-ring tube (zero bevel bloat!)."""
    v_rings = []
    for cx, cy, cz, r in rings_xyzr:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(b.bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), cz)))
        v_rings.append(ring)
    faces = []
    for ri in range(len(v_rings) - 1):
        r0, r1 = v_rings[ri], v_rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            faces.append(b.bm.faces.new((r0[i], r0[j], r1[j], r1[i])))
    faces.append(b.bm.faces.new(list(reversed(v_rings[0]))))
    faces.append(b.bm.faces.new(v_rings[-1]))
    b._orient_outward(faces)
    b._apply_trim_uvs(faces, band, tint_zone=tint)
    return faces


def add_diamond_lantern(b, center, r_mid, h_half, band, tint=1.0):
    """Build a crisp 16-tri festive Philippine octagonal/diamond capiz lantern!"""
    cx, cy, cz = center
    top_v = b.bm.verts.new((cx, cy, cz + h_half))
    bot_v = b.bm.verts.new((cx, cy, cz - h_half))
    mid = []
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        mid.append(b.bm.verts.new((cx + r_mid * math.cos(a), cy + r_mid * math.sin(a), cz)))
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces.append(b.bm.faces.new((mid[i], mid[j], top_v)))
        faces.append(b.bm.faces.new((mid[j], mid[i], bot_v)))
    b._orient_outward(faces)
    b._apply_trim_uvs(faces, band, tint_zone=tint)
    return faces


def finalize_lean_prop(ob, bevel_width=0.0, ao_dist=0.9, zero_grime=False):
    """Lean Contract A pipeline (optional bevel + NG_BRANCH_VColor + WEIGHTED_NORMAL + TRIANGULATE + UV1 + OptiX AO)."""
    if bevel_width > 0.0:
        mod_bev = ob.modifiers.new("Bevel", "BEVEL")
        mod_bev.width = bevel_width
        mod_bev.segments = 1
        mod_bev.limit_method = "ANGLE"
        mod_bev.angle_limit = math.radians(52.0)
        mod_bev.use_clamp_overlap = True
        mod_bev.harden_normals = False
        mod_bev.face_strength_mode = "FSTR_AFFECTED"

    ng = klib.get_or_create_gn_vcolor()
    mod_gn = ob.modifiers.new("GN_VColor", "NODES")
    mod_gn.node_group = ng

    mod_wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod_wn.mode = "FACE_AREA"
    mod_wn.weight = 50
    mod_wn.keep_sharp = True
    mod_wn.use_face_influence = (bevel_width > 0.0)

    mod_tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    mod_tri.quad_method = "BEAUTY"
    mod_tri.keep_custom_normals = True

    with bpy.context.temp_override(object=ob, active_object=ob,
                                   selected_objects=[ob], selected_editable_objects=[ob]):
        for mname in [m.name for m in ob.modifiers]:
            bpy.ops.object.modifier_apply(modifier=mname)

    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    else:
        me.uv_layers[0].name = "UVMap"
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    me.uv_layers.active = lm

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=False, PREF_MARGIN_DIV=0.25)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True

    # Cycles OptiX local-distance AO into Col.A
    klib.setup_optix_gpu(samples=24, ao_dist=ao_dist)
    sc = bpy.context.scene
    ao_attr = me.color_attributes.new("__TmpAO", type="BYTE_COLOR", domain="CORNER")
    me.color_attributes.active_color = ao_attr
    me.color_attributes.render_color_index = len(me.color_attributes) - 1
    sc.render.bake.target = "VERTEX_COLORS"
    sc.render.bake.use_selected_to_active = False

    orig_mats = [s.material for s in ob.material_slots]
    ao_mat = bpy.data.materials.new("__TmpPropAO")
    nt_ao = ao_mat.node_tree
    nt_ao.nodes.clear()
    n_ao = nt_ao.nodes.new("ShaderNodeAmbientOcclusion")
    n_ao.samples = 16; n_ao.only_local = True; n_ao.inputs["Distance"].default_value = float(ao_dist)
    n_em = nt_ao.nodes.new("ShaderNodeEmission")
    n_out = nt_ao.nodes.new("ShaderNodeOutputMaterial")
    nt_ao.links.new(n_ao.outputs["AO"], n_em.inputs["Color"])
    nt_ao.links.new(n_em.outputs["Emission"], n_out.inputs["Surface"])
    for s in ob.material_slots:
        s.material = ao_mat

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="EMIT")

    for s, m in zip(ob.material_slots, orig_mats):
        s.material = m
    bpy.data.materials.remove(ao_mat)

    col_attr = me.color_attributes["Col"]
    n = len(col_attr.data) * 4
    col_buf = np.empty(n, dtype=np.float32)
    ao_buf = np.empty(n, dtype=np.float32)
    col_attr.data.foreach_get("color", col_buf)
    ao_attr.data.foreach_get("color", ao_buf)
    if zero_grime:
        col_buf[0::4] = 0.0  # Overhead festive lanterns never get bottom street mud!
    col_buf[3::4] = np.clip(ao_buf[0::4], 0.25, 1.0)
    col_attr.data.foreach_set("color", col_buf)
    me.color_attributes.remove(ao_attr)
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)


# ===========================================================================
# 3 LIGHTWEIGHT MANILA DUSK AMBIANCE PROPS (<= 350 TRIS EACH!)
# ===========================================================================
def build_streetlamp_1896():
    """1. SM_Prop_StreetLamp_1896 (<=350t): 4.6m wrought-iron Escolta colonial lamppost + warm capiz globe."""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Stepped hexagonal wrought-iron colonial pedestal + fluted tapering column (Z: 0.0..3.92m)
    add_tapered_tube(b, [
        (0.0, 0.0, 0.00, 0.26), (0.0, 0.0, 0.35, 0.22), (0.0, 0.0, 0.72, 0.14),
        (0.0, 0.0, 1.05, 0.095), (0.0, 0.0, 3.65, 0.065), (0.0, 0.0, 3.92, 0.11)
    ], segs=6, band="iron", tint=0.0)
    # Ornate curved wrought-iron side scroll arm projecting toward street (-Y) + decorative finial top
    b.add_cylinder((0.0, 0.0, 3.35), (0.0, -0.58, 3.92), 0.032, 6, "iron", tint=0.0)
    b.add_cylinder((0.0, 0.0, 3.85), (0.0, -0.62, 3.98), 0.036, 6, "iron", tint=0.0)
    # Colonial hexagonal glowing capiz lantern housing hanging cleanly from arm tip (Y=-0.60, Z=3.35..4.15)
    add_tapered_tube(b, [
        (0.0, -0.60, 3.38, 0.14), (0.0, -0.60, 3.84, 0.22)
    ], segs=6, band="capiz", tint=1.0)
    # Cast-iron peaked colonial lantern cap + bottom finial
    add_tapered_tube(b, [
        (0.0, -0.60, 3.82, 0.26), (0.0, -0.60, 4.08, 0.08), (0.0, -0.60, 4.22, 0.02)
    ], segs=6, band="iron", tint=0.0)
    add_tapered_tube(b, [
        (0.0, -0.60, 3.24, 0.03), (0.0, -0.60, 3.40, 0.16)
    ], segs=6, band="iron", tint=0.0)

    ob = b.to_object("SM_Prop_StreetLamp_1896", mat)
    finalize_lean_prop(ob, bevel_width=0.0, ao_dist=0.8, zero_grime=False)
    return ob


def build_streetlamp_2026():
    """2. SM_Prop_StreetLamp_2026 (<=350t): 5.4m modern Manila Avenida concrete/steel cobra-head streetlamp."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Chamfered Manila concrete anti-bumper plinth (Z: 0.0..0.72) w/ hazard curb collar
    b.add_box(-0.24, 0.24, -0.24, 0.24, 0.00, 0.52, "curb", tint=0.0)
    b.add_box(-0.18, 0.18, -0.18, 0.18, 0.50, 0.78, "concrete", tint=1.0)
    # Galvanized 6-sided tapered steel utility pole (Z: 0.74..5.25)
    add_tapered_tube(b, [
        (0.0, 0.0, 0.74, 0.10), (0.0, 0.0, 3.20, 0.075), (0.0, 0.0, 5.20, 0.058)
    ], segs=6, band="steel", tint=0.0)
    # Cantilevered Avenida goose-neck mast arm extending -Y over roadway (Y: 0..-1.35, Z: 5.05..5.42)
    b.add_cylinder((0.0, 0.0, 5.05), (0.0, -0.70, 5.38), 0.042, 6, "steel", tint=0.0)
    b.add_cylinder((0.0, -0.66, 5.36), (0.0, -1.32, 5.38), 0.038, 6, "steel", tint=0.0)
    # Sleek angled cobra-head LED/sodium streetlamp fixture hood + warm underside lens panel (tint=1.0)
    b.add_box(-0.18, 0.18, -1.78, -1.24, 5.28, 5.46, "lrtband", tint=0.0)
    b.add_box(-0.14, 0.14, -1.74, -1.28, 5.23, 5.30, "cap", tint=1.0)

    ob = b.to_object("SM_Prop_StreetLamp_2026", mat)
    finalize_lean_prop(ob, bevel_width=0.0, ao_dist=0.8, zero_grime=False)
    return ob


def build_capiz_lantern_string():
    """3. SM_Prop_CapizLanternString (<=350t): 8.0m gently sagging festive Escolta capiz lantern string!
    Pivot at center-top (anchor ends at X=-4.0 and X=+4.0, Z=0.0; sags gently to Z=-0.62m at center)."""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Continuous 8-segment sagging catenary cord from X=-4.0 to X=+4.0 (Z = -0.62 * (1 - (x/4)^2))
    n_seg = 8
    xs = [-4.0 + 8.0 * i / n_seg for i in range(n_seg + 1)]
    r_cord = 0.022
    cord_rings = []
    for x in xs:
        z = -0.62 * (1.0 - (x / 4.0) ** 2)
        ring = []
        for k in range(4):
            a = math.pi * 0.25 + k * math.pi * 0.5
            ring.append(b.bm.verts.new((x, r_cord * math.cos(a), z + r_cord * math.sin(a))))
        cord_rings.append(ring)
    c_faces = []
    for i in range(n_seg):
        r0, r1 = cord_rings[i], cord_rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            c_faces.append(b.bm.faces.new((r0[k], r1[k], r1[kn], r0[kn])))
    c_faces.append(b.bm.faces.new(list(reversed(cord_rings[0]))))
    c_faces.append(b.bm.faces.new(cord_rings[-1]))
    b._orient_outward(c_faces)
    b._apply_trim_uvs(c_faces, "iron", tint_zone=0.0)

    # 7 hanging festive Escolta capiz star/diamond lanterns directly anchored to cord nodes (zero floating!)
    for i in range(1, n_seg):
        lx = xs[i]
        lz = -0.62 * (1.0 - (lx / 4.0) ** 2)
        # Tiny iron hanger collar touching cord cleanly + hanging diamond capiz lantern (16 tris each!)
        b.add_box(lx - 0.035, lx + 0.035, -0.035, 0.035, lz - 0.14, lz + 0.02, "iron", tint=0.0)
        add_diamond_lantern(b, (lx, 0.0, lz - 0.34), r_mid=0.17, h_half=0.22, band="capiz", tint=1.0)

    ob = b.to_object("SM_Prop_CapizLanternString", mat)
    finalize_lean_prop(ob, bevel_width=0.0, ao_dist=0.5, zero_grime=True)
    return ob


def export_ambiance_prop(name, ob, tri_limit=350):
    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)

    qa_res = klib.qa_check.run(objects=[ob.name], profile="game", eps=0.003, tol=0.02)
    stat_res = klib.mesh_stats.run(objects=[ob.name], budget="mobile")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, f"{name}.blend"))
    solid_sheet = os.path.join(QA_DIR, f"{name}_solid.png")
    mat_sheet = os.path.join(QA_DIR, f"{name}_material.png")
    klib.review_shots.run(objects=[ob.name], out=solid_sheet, views=["front", "right", "top", "three_quarter"], mode="solid", res=384)
    klib.review_shots.run(objects=[ob.name], out=mat_sheet, views=["front", "right", "top", "three_quarter"], mode="material", res=384)

    fbx_path = os.path.join(KIT_DIR, f"{name}.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    r = bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=True, object_types={"MESH", "EMPTY"},
        use_mesh_modifiers=True, apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", use_triangles=True, use_tspace=True,
        colors_type="LINEAR", prioritize_active_color=True, bake_anim=False,
    )
    if r != {"FINISHED"} or not os.path.exists(fbx_path):
        raise RuntimeError(f"FBX export failed: {name}")

    # Round-trip FBX verification
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    ren = next(o for o in bpy.data.objects if o.type == "MESH")
    me = ren.data
    uv_names = [u.name for u in me.uv_layers]
    has_cn = me.has_custom_normals
    has_col = len(me.color_attributes) >= 1
    mw = ren.matrix_world
    pts = [mw @ Vector(c) for c in ren.bound_box]
    dims = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
    tris = stat_res["total_tris"]

    ok = (
        qa_res["pass"]
        and tris <= tri_limit
        and stat_res["unique_materials"] == 1
        and "UVMap" in uv_names and "UVMap_Lightmap" in uv_names
        and has_cn and has_col
    )
    return {
        "asset": name,
        "fbx_kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "tris": tris,
        "tri_limit": tri_limit,
        "materials": stat_res["unique_materials"],
        "qa_pass": qa_res["pass"],
        "qa_errors": qa_res["errors"],
        "uv_layers": uv_names,
        "has_custom_normals": has_cn,
        "render_dims_xyz": dims,
        "contract_ok": ok,
        "material_sheet": mat_sheet,
        "solid_sheet": solid_sheet,
    }


def make_3x2_sheet(reports, out_path):
    tile = 384
    canvas = np.full((2 * tile, 3 * tile, 4), 0.16, dtype=np.float32)
    canvas[..., 3] = 1.0
    for cc, r in enumerate(reports[:3]):
        for rr, key in ((1, "material_sheet"), (0, "solid_sheet")):
            p = os.path.splitext(r[key])[0] + "_three_quarter.png"
            im = bpy.data.images.load(p, check_existing=False)
            w, h = im.size
            buf = np.empty(w * h * 4, dtype=np.float32)
            im.pixels.foreach_get(buf)
            arr = buf.reshape(h, w, 4)
            ys = np.linspace(0, h - 1, tile).astype(int)
            xs = np.linspace(0, w - 1, tile).astype(int)
            canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = arr[np.ix_(ys, xs)]
            bpy.data.images.remove(im)
    out_im = bpy.data.images.new("__W3BAmb", 3 * tile, 2 * tile, alpha=False)
    out_im.colorspace_settings.name = "sRGB"
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def main():
    t0 = time.perf_counter()
    jobs = [
        ("SM_Prop_StreetLamp_1896", build_streetlamp_1896, 350),
        ("SM_Prop_StreetLamp_2026", build_streetlamp_2026, 350),
        ("SM_Prop_CapizLanternString", build_capiz_lantern_string, 350),
    ]
    reports = []
    for name, fn, lim in jobs:
        klib.reset_scene()
        ob = fn()
        reports.append(export_ambiance_prop(name, ob, tri_limit=lim))

    klib.reset_scene()
    os.makedirs(BRAIN_DIR, exist_ok=True)
    sheet_path = os.path.join(BRAIN_DIR, "branch_wave3b_ambiance_qa.png")
    make_3x2_sheet(reports, sheet_path)

    print("@@WAVE3B_AMBIANCE_REPORT@@" + json.dumps({
        "ok": all(r["contract_ok"] for r in reports),
        "all_qa_pass": all(r["qa_pass"] for r in reports),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "sheet": sheet_path,
        "assets": reports,
    }, indent=2))


if __name__ == "__main__":
    main()
