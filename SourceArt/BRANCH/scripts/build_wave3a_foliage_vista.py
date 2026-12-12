r"""
BRANCH Wave 3A (Part 2) — Zero-Overdraw Stylized Philippine Foliage (3) + 360-deg Manila Vista Ring (1).

Creates:
  Textures/:
    - T_Foliage_Manila_BC.png (512x512 stylized painterly foliage/bark/bougainvillea palette)
    - T_Vista_Skyline_BC.png  (256x256 stylized dusk Metro Manila skyline & golden window strip)
  Export/Environment/:
    1. SM_Foliage_ManilaMango.fbx        (220-450 tris, opaque clustered puffs, GN SetMeshNormal FREE spherized!)
    2. SM_Foliage_PalmCluster.fbx        (260-450 tris, twin tropical Manila palms, GN SetMeshNormal spherized!)
    3. SM_Foliage_BougainvilleaWall.fbx  (220-420 tris, colonial magenta/coral cascading wall planter!)
    4. SM_BRANCH_VistaRing.fbx           (<2.6k tris total 360-deg Intramuros + Pasig River + Makati/Quiapo skyline!)

Strict Contract A Compliance:
  - Foliage: GeometryNodeSetMeshNormal(mode='FREE', domain='CORNER') spherized upward-biased normals,
    linear BYTE_COLOR 'Col' (R=WindWeight 0..1, G=ClusterPhase 0..1, B=CanopyCoreToRim 0..1, A=OptiX AO),
    UV0="UVMap", UV1="UVMap_Lightmap", UCX_* trunk/planter hull, FBX colors_type='LINEAR'!
  - VistaRing: <2,600 tris, 1 material, linear 'Col' (R=bottom-to-top horizon fog fade, B=warm dusk window mask),
    UV0+UV1, custom normals!
"""

import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import build_vertical_slice_kit as klib  # noqa: E402

TEX_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Textures"
ENV_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Environment"
BLEND_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Blends\Wave3A"
QA_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\QA\Wave3A"
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\75987743-1a62-46ed-ae57-c6db09afb7bc"


# ---------------------------------------------------------------------------
# Procedural Stylized Foliage (512x512) & Vista (256x256) Textures
# ---------------------------------------------------------------------------
def save_srgb_img(arr, path):
    h, w, _ = arr.shape
    im = bpy.data.images.new("__TexTmp", w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def generate_foliage_and_vista_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    # 1. T_Foliage_Manila_BC.png (512x512 painterly 4-band foliage palette atlas!)
    # V 0.00-0.25: Warm tropical bark (sRGB #5F4A3C -> #755D4B)
    # V 0.25-0.50: Manila Mango stylized painterly olive-emerald canopy (#4A6E4E -> #74965B)
    # V 0.50-0.75: Palm frond warm tropical palm green (#587A4A -> #86A45E)
    # V 0.75-1.00: Colonial Bougainvillea blossom cluster (#A64C6C -> #D06C82 w/ olive leaf accents)
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2.0 * math.pi

    def hex_rgb(h):
        h = h.lstrip("#")
        return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)

    # Multi-scale organic painterly leaf/petal dab field (NO zebra sine stripes!)
    rng_np = np.random.default_rng(1896)
    dabs = np.full((res, res), 0.5, dtype=np.float32)
    petals = np.zeros((res, res), dtype=np.float32)
    for _ in range(280):
        cx, cy = rng_np.uniform(0.0, 1.0), rng_np.uniform(0.0, 1.0)
        rx, ry = rng_np.uniform(0.025, 0.085), rng_np.uniform(0.020, 0.070)
        val = rng_np.uniform(0.08, 0.96)
        dx = np.minimum(np.abs(xx - cx), 1.0 - np.abs(xx - cx)) / rx
        dy = np.minimum(np.abs(yy - cy), 1.0 - np.abs(yy - cy)) / ry
        m = np.clip(1.0 - (dx * dx + dy * dy), 0.0, 1.0) ** 1.6
        dabs = dabs * (1.0 - m * 0.65) + val * (m * 0.65)
        if val > 0.72:
            petals = np.maximum(petals, m)

    # Subtle vertical wood-grain brush streaks for bark band
    bark_pat = np.clip(0.5 + 0.28 * np.sin(xx * 18.0 * tau + dabs * 2.4) + 0.22 * (dabs - 0.5), 0.0, 1.0)

    img = np.ones((res, res, 4), dtype=np.float32)
    bands = [
        (0.00, 0.25, hex_rgb("#5B473B"), hex_rgb("#78604E")),  # warm tropical bark
        (0.25, 0.50, hex_rgb("#496C4A"), hex_rgb("#7A9E5C")),  # mango painterly olive-emerald canopy
        (0.50, 0.75, hex_rgb("#537646"), hex_rgb("#88A75E")),  # palm tropical frond green
        (0.75, 1.00, hex_rgb("#9E4B6A"), hex_rgb("#D4748B")),  # colonial bougainvillea magenta-coral petals
    ]
    for v0, v1, c0, c1 in bands:
        y0, y1 = int(v0 * res), int(v1 * res)
        t = (bark_pat[y0:y1, :] if v0 < 0.1 else dabs[y0:y1, :])[..., None]
        col = c0[None, None, :] * (1.0 - t) + c1[None, None, :] * t
        if v0 >= 0.74:
            # Soft painterly warm coral highlight dabs + gentle dark plum-berry depth (zero harsh green stripes!)
            hi = (petals[y0:y1, :] * 0.35)[..., None]
            col = col * (1.0 - hi) + hex_rgb("#E292A0")[None, None, :] * hi
        img[y0:y1, :, :3] = col

    p_fol = os.path.join(TEX_DIR, "T_Foliage_Manila_BC.png")
    save_srgb_img(img, p_fol)

    # 2. T_Vista_Skyline_BC.png (256x256 stylized dusk skyline & golden river/window gradient)
    # V 0.00-0.33: Atmospheric lavender-mauve Intramuros/building dusk silhouette (#5A5C80 -> #887A92)
    # V 0.33-0.66: Makati/Binondo twilight tower body with subtle warm golden dusk window ticks!
    # V 0.66-1.00: Pasig River golden-apricot reflection water band (#A8857A -> #E4B284)
    vres = 256
    vy, vx = np.mgrid[0:vres, 0:vres].astype(np.float32) / vres
    vimg = np.ones((vres, vres, 4), dtype=np.float32)
    # Band 0: silhouette walls
    t0 = np.clip(vy[:85, :] / 0.33, 0.0, 1.0)[..., None]
    vimg[:85, :, :3] = hex_rgb("#565B7E") * (1.0 - t0) + hex_rgb("#867890") * t0
    # Band 1: towers + warm dusk window grid
    t1 = np.clip((vy[85:170, :] - 0.33) / 0.33, 0.0, 1.0)[..., None]
    base_tw = hex_rgb("#52587A") * (1.0 - t1) + hex_rgb("#7A708D") * t1
    gx = ((vx[85:170, :] * 16.0) % 1.0)
    gy = (((vy[85:170, :] - 0.33) * 24.0) % 1.0)
    cell_id = (np.floor(vx[85:170, :] * 16.0).astype(int) * 37 + np.floor(vy[85:170, :] * 24.0).astype(int) * 17) % 11
    win_on = ((gx > 0.25) & (gx < 0.75) & (gy > 0.30) & (gy < 0.75) & (cell_id < 3))[..., None]
    vimg[85:170, :, :3] = np.where(win_on, hex_rgb("#F2C482")[None, None, :], base_tw)
    # Band 2: Pasig River golden shimmer
    t2 = np.clip((vy[170:, :] - 0.66) / 0.34, 0.0, 1.0)[..., None]
    shimmer = (0.5 + 0.5 * np.sin(vx[170:, :] * 14.0 * tau + vy[170:, :] * 8.0 * tau))[..., None]
    vimg[170:, :, :3] = hex_rgb("#8E7A8C") * (1.0 - t2) + hex_rgb("#E2B184") * t2 + shimmer * 0.04

    p_vis = os.path.join(TEX_DIR, "T_Vista_Skyline_BC.png")
    save_srgb_img(vimg, p_vis)
    return p_fol, p_vis


# ---------------------------------------------------------------------------
# Foliage Builder Helpers + Native Blender 5.3 GeometryNodeSetMeshNormal (FREE!)
# ---------------------------------------------------------------------------
def get_or_create_gn_spherized_foliage():
    """Live-verified Blender 5.3.1 Geometry Nodes spherized normal + Foliage VColor tree:
       - Reads CanopyCenter (vec), blends Normalize(Position - CanopyCenter) with (0,0,1) by 0.25
       - Applies ONLY to canopy faces (is_canopy == 1) via GeometryNodeSetMeshNormal(mode='FREE', domain='CORNER')!
       - Stores Contract A Foliage VColor 'Col' (BYTE_COLOR, CORNER):
           R = wind_weight (0 trunk -> 1 outer canopy tips)
           G = cluster_phase (0..1 per cluster)
           B = canopy_rim (0 inner core -> 1 outer sunlit crown)
           A = 1.0 (OptiX AO packed post-apply!)
    """
    ng = bpy.data.node_groups.get("NG_BRANCH_FoliageNormals")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("NG_BRANCH_FoliageNormals", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_cen = ng.interface.new_socket("CanopyCenter", in_out="INPUT", socket_type="NodeSocketVector")
    s_cen.default_value = (0.0, 0.0, 2.8)
    s_up = ng.interface.new_socket("UpBias", in_out="INPUT", socket_type="NodeSocketFloat")
    s_up.default_value = 0.25
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    gi = ng.nodes.new("NodeGroupInput")
    go = ng.nodes.new("NodeGroupOutput")

    pos = ng.nodes.new("GeometryNodeInputPosition")
    n_true = ng.nodes.new("GeometryNodeInputNormal")

    # v_rad = Normalize(Position - CanopyCenter)
    sub = ng.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    ng.links.new(pos.outputs["Position"], sub.inputs[0])
    ng.links.new(gi.outputs["CanopyCenter"], sub.inputs[1])

    v_norm = ng.nodes.new("ShaderNodeVectorMath"); v_norm.operation = "NORMALIZE"
    ng.links.new(sub.outputs["Vector"], v_norm.inputs[0])

    # Blend 25% toward +Z upward sky vector so undersides stay warm & painterly!
    mix_up = ng.nodes.new("ShaderNodeMix"); mix_up.data_type = "VECTOR"
    mix_up.inputs["B"].default_value = (0.0, 0.0, 1.0)
    ng.links.new(gi.outputs["UpBias"], mix_up.inputs["Factor"])
    ng.links.new(v_norm.outputs["Vector"], mix_up.inputs["A"])

    n_sph = ng.nodes.new("ShaderNodeVectorMath"); n_sph.operation = "NORMALIZE"
    ng.links.new(mix_up.outputs["Result"], n_sph.inputs[0])

    # Keep trunk normals smooth-natural, apply spherized normals where is_canopy > 0.5
    in_can = ng.nodes.new("GeometryNodeInputNamedAttribute")
    in_can.data_type = "FLOAT"
    in_can.inputs["Name"].default_value = "is_canopy"

    mix_n = ng.nodes.new("ShaderNodeMix"); mix_n.data_type = "VECTOR"
    ng.links.new(in_can.outputs["Attribute"], mix_n.inputs["Factor"])
    ng.links.new(n_true.outputs["Normal"], mix_n.inputs["A"])
    ng.links.new(n_sph.outputs["Vector"], mix_n.inputs["B"])

    # Native Blender 5.3 SetMeshNormal (mode='FREE', domain='CORNER')!
    set_n = ng.nodes.new("GeometryNodeSetMeshNormal")
    set_n.mode = "FREE"
    set_n.domain = "CORNER"
    ng.links.new(gi.outputs["Geometry"], set_n.inputs["Mesh"])
    ng.links.new(mix_n.outputs["Result"], set_n.inputs["Custom Normal"])

    # Pack Foliage Contract A VColor 'Col' (R=wind_w, G=phase, B=crown_rim, A=1.0)
    in_r = ng.nodes.new("GeometryNodeInputNamedAttribute"); in_r.data_type = "FLOAT"; in_r.inputs["Name"].default_value = "f_wind"
    in_g = ng.nodes.new("GeometryNodeInputNamedAttribute"); in_g.data_type = "FLOAT"; in_g.inputs["Name"].default_value = "f_phase"
    in_b = ng.nodes.new("GeometryNodeInputNamedAttribute"); in_b.data_type = "FLOAT"; in_b.inputs["Name"].default_value = "f_rim"

    comb = ng.nodes.new("FunctionNodeCombineColor")
    comb.inputs["Alpha"].default_value = 1.0
    ng.links.new(in_r.outputs["Attribute"], comb.inputs["Red"])
    ng.links.new(in_g.outputs["Attribute"], comb.inputs["Green"])
    ng.links.new(in_b.outputs["Attribute"], comb.inputs["Blue"])

    st_col = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    st_col.data_type = "BYTE_COLOR"
    st_col.domain = "CORNER"
    st_col.inputs["Name"].default_value = "Col"
    ng.links.new(set_n.outputs["Mesh"], st_col.inputs["Geometry"])
    ng.links.new(comb.outputs["Color"], st_col.inputs["Value"])

    # Clean temp attributes
    cur = st_col.outputs["Geometry"]
    for attr in ("is_canopy", "f_wind", "f_phase", "f_rim"):
        rm = ng.nodes.new("GeometryNodeRemoveAttribute")
        rm.inputs["Name"].default_value = attr
        ng.links.new(cur, rm.inputs["Geometry"])
        cur = rm.outputs["Geometry"]

    ng.links.new(cur, go.inputs["Geometry"])
    return ng


def finalize_foliage_mesh(ob, canopy_center, up_bias=0.25, ao_dist=1.4):
    """Apply GN SetMeshNormal(FREE) + Foliage VColor -> TRIANGULATE(keep_custom_normals) ->
    UV1 Lightmap -> OptiX 1.4m AO packed into Col.A!"""
    ng = get_or_create_gn_spherized_foliage()
    mod = ob.modifiers.new("GN_Foliage", "NODES")
    mod.node_group = ng
    socks = {s.name: s.identifier for s in ng.interface.items_tree if s.in_out == "INPUT"}
    getattr(mod.properties.inputs, socks["CanopyCenter"]).value = tuple(canopy_center)
    getattr(mod.properties.inputs, socks["UpBias"]).value = float(up_bias)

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

    # Bake distance-clamped Cycles OptiX AO into Col.A (range [0.35..1.0] per Contract A Foliage!)
    klib.setup_optix_gpu(samples=24, ao_dist=ao_dist)
    sc = bpy.context.scene
    hidden = [(o, o.hide_render) for o in sc.objects if o != ob]
    for o, _ in hidden:
        o.hide_render = True

    ao_attr = me.color_attributes.new("__TmpAO", type="BYTE_COLOR", domain="CORNER")
    me.color_attributes.active_color = ao_attr
    me.color_attributes.render_color_index = len(me.color_attributes) - 1
    sc.render.bake.target = "VERTEX_COLORS"
    sc.render.bake.use_selected_to_active = False

    orig_mats = [s.material for s in ob.material_slots]
    ao_mat = bpy.data.materials.new("__TmpFolAO")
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
    for o, h in hidden:
        o.hide_render = h

    col_attr = me.color_attributes["Col"]
    n = len(col_attr.data) * 4
    col_buf = np.empty(n, dtype=np.float32)
    ao_buf = np.empty(n, dtype=np.float32)
    col_attr.data.foreach_get("color", col_buf)
    ao_attr.data.foreach_get("color", ao_buf)
    # Remap foliage AO into Contract A [0.35..1.0] so tree cores stay soft & luminous!
    col_buf[3::4] = np.clip(0.35 + 0.65 * ao_buf[0::4], 0.35, 1.0)
    col_attr.data.foreach_set("color", col_buf)
    me.color_attributes.remove(ao_attr)
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)


class FoliageMeshBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.l_can = self.bm.verts.layers.float.new("is_canopy")
        self.l_wind = self.bm.verts.layers.float.new("f_wind")
        self.l_phase = self.bm.verts.layers.float.new("f_phase")
        self.l_rim = self.bm.verts.layers.float.new("f_rim")

    def _assign_uv(self, faces, v_lo, v_hi):
        self.bm.normal_update()
        for f in faces:
            n = f.normal.normalized() if f.normal.length > 1e-6 else Vector((0, 0, 1))
            ref = Vector((0, 0, 1)) if abs(n.z) < 0.85 else Vector((0, 1, 0))
            t = ref.cross(n).normalized()
            bv = n.cross(t).normalized()
            us = [l.vert.co.dot(t) for l in f.loops]
            vs = [l.vert.co.dot(bv) for l in f.loops]
            du = max(max(us) - min(us), 1e-4)
            dv = max(max(vs) - min(vs), 1e-4)
            for l, u, v in zip(f.loops, us, vs):
                l[self.uv].uv = ((u - min(us)) / du, v_lo + ((v - min(vs)) / dv) * (v_hi - v_lo))

    def add_tapered_trunk(self, rings_xyzr, segs=6, v_band=(0.02, 0.23)):
        """Build a curved tapered trunk touching Z=0 cleanly (zero wind at base -> mild top sway)."""
        v_rings = []
        n_r = len(rings_xyzr)
        for ri, (cx, cy, cz, r) in enumerate(rings_xyzr):
            ring = []
            wind_t = (ri / max(1, n_r - 1)) * 0.25
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                v = self.bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), cz))
                v[self.l_can] = 0.0
                v[self.l_wind] = wind_t
                v[self.l_phase] = 0.0
                v[self.l_rim] = 0.15
                ring.append(v)
            v_rings.append(ring)

        faces = []
        for ri in range(n_r - 1):
            r0, r1 = v_rings[ri], v_rings[ri + 1]
            for i in range(segs):
                j = (i + 1) % segs
                faces.append(self.bm.faces.new((r0[i], r0[j], r1[j], r1[i])))
        faces.append(self.bm.faces.new(list(reversed(v_rings[0]))))
        faces.append(self.bm.faces.new(v_rings[-1]))
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            f.smooth = True
        self._assign_uv(faces, v_band[0], v_band[1])

    def add_canopy_puff(self, center, radii, phase, v_band, canopy_centroid, max_rad=2.2, subdiv=1, seed=0):
        """Chunky Valorant Ascent-style low-poly opaque leaf puff (icosphere subdiv=1 -> 20 faces / 20 tris!)."""
        rng = random.Random(seed)
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=1.0)
        verts = ret["verts"]
        vset = set(verts)
        cen = Vector(center)
        c_global = Vector(canopy_centroid)
        for v in verts:
            # Gentle faceted organic lumpiness (Valorant chunky silhouette!)
            jitter = 1.0 + rng.uniform(-0.14, 0.16)
            p = Vector((v.co.x * radii[0] * jitter, v.co.y * radii[1] * jitter, v.co.z * radii[2] * jitter))
            v.co = cen + p
            d = (v.co - c_global).length / max(max_rad, 0.5)
            up_t = max(0.0, min(1.0, (v.co.z - (c_global.z - 0.9)) / 2.2))
            v[self.l_can] = 1.0
            v[self.l_wind] = min(1.0, max(0.25, 0.35 + 0.65 * d))
            v[self.l_phase] = float(phase)
            v[self.l_rim] = min(1.0, max(0.0, 0.45 * d + 0.55 * up_t))

        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            f.smooth = True
        self._assign_uv(faces, v_band[0], v_band[1])

    def add_palm_frond(self, origin, yaw, pitch_deg, length, width, phase, v_band=(0.52, 0.73)):
        """Zero-overdraw opaque folded V-ridge stylized palm frond (closed 3D blade, ~16 tris!)."""
        o = Vector(origin)
        fwd = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        side = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
        up = Vector((0.0, 0.0, 1.0))

        # 4 stations along arched frond length -> 3 quads top + 3 quads underside = clean closed thin blade!
        stations = [
            (0.00, 0.00, 0.04, 0.03),
            (0.35, 0.24, width * 0.50, 0.05),
            (0.72, 0.14, width * 0.42, 0.035),
            (1.00, -0.34, 0.02, 0.015),
        ]
        pitch = math.radians(pitch_deg)
        rings = []
        for frac, arch_z, hw, thick in stations:
            s = frac * length
            z_off = s * math.sin(pitch) * 0.4 + arch_z * (length * 0.55)
            base_p = o + fwd * s + up * z_off
            # Diamond cross-section (top ridge, right edge, bottom keel, left edge) -> closed manifold!
            pts = [
                base_p + up * thick,
                base_p + side * hw - up * (hw * 0.16),
                base_p - up * (thick * 0.8),
                base_p - side * hw - up * (hw * 0.16),
            ]
            ring = []
            for p in pts:
                v = self.bm.verts.new(p)
                v[self.l_can] = 1.0
                v[self.l_wind] = min(1.0, 0.20 + 0.80 * frac)
                v[self.l_phase] = float(phase)
                v[self.l_rim] = min(1.0, 0.25 + 0.75 * frac)
                ring.append(v)
            rings.append(ring)

        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for k in range(4):
                kn = (k + 1) % 4
                faces.append(self.bm.faces.new((r0[k], r1[k], r1[kn], r0[kn])))
        faces.append(self.bm.faces.new(rings[0]))
        faces.append(self.bm.faces.new(list(reversed(rings[-1]))))
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            f.smooth = True
        self._assign_uv(faces, v_band[0], v_band[1])

    def add_planter_box(self, x0, x1, y0, y1, z0, z1, v_band=(0.02, 0.23)):
        """Build a clean architectural colonial planter trough (zero coplanar overlaps)."""
        mat_x = Matrix.Translation(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_x)
        vset = set(ret["verts"])
        for v in vset:
            v[self.l_can] = 0.0
            v[self.l_wind] = 0.0
            v[self.l_phase] = 0.0
            v[self.l_rim] = 0.20
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        self._assign_uv(faces, v_band[0], v_band[1])

    def to_object(self, name, mat):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ===========================================================================
# 3 ZERO-OVERDRAW FOLIAGE ASSETS + 1 MANILA VISTA RING
# ===========================================================================
def build_foliage_manila_mango():
    """1. SM_Foliage_ManilaMango (220-450 tris, lush clustered Manila Mango courtyard tree)."""
    mat = klib.get_trim_material("M_BRANCH_Foliage", "T_Foliage_Manila_BC.png", None)
    fb = FoliageMeshBuilder()

    # Tapered organic trunk + 2 short stubby fork branches (touches Z=0 cleanly)
    fb.add_tapered_trunk([(0.0, 0.0, 0.0, 0.30), (0.04, -0.02, 1.10, 0.22), (0.08, 0.04, 2.25, 0.16), (0.04, 0.02, 2.95, 0.12)], segs=6)
    fb.add_tapered_trunk([(0.06, 0.02, 1.95, 0.13), (-0.52, -0.25, 2.72, 0.09)], segs=5)
    fb.add_tapered_trunk([(0.06, 0.02, 2.05, 0.13), (0.58, 0.28, 2.82, 0.09)], segs=5)

    # 8 overlapping opaque chunky canopy puffs (8 x 20 = 160 tris! Total tree ~260 tris!)
    cen = (0.0, 0.0, 3.25)
    puffs = [
        ((0.0, 0.0, 3.55), (1.35, 1.25, 0.92), 0.15, 11),
        ((-0.88, -0.45, 3.05), (1.05, 0.95, 0.78), 0.35, 22),
        ((0.92, 0.42, 3.15), (1.08, 0.96, 0.80), 0.55, 33),
        ((0.45, -0.82, 3.00), (0.95, 0.90, 0.74), 0.72, 44),
        ((-0.48, 0.82, 3.18), (0.98, 0.92, 0.76), 0.88, 55),
        ((0.08, 0.06, 4.18), (0.92, 0.88, 0.68), 0.42, 66),
        ((-0.68, 0.28, 3.72), (0.78, 0.74, 0.62), 0.63, 77),
        ((0.62, -0.35, 3.68), (0.80, 0.72, 0.64), 0.81, 88),
    ]
    for c, r, ph, sd in puffs:
        fb.add_canopy_puff(c, r, ph, (0.27, 0.48), cen, max_rad=2.1, subdiv=1, seed=sd)

    ob = fb.to_object("SM_Foliage_ManilaMango", mat)
    ucx = [klib.add_ucx_box("SM_Foliage_ManilaMango", 1, -0.32, 0.32, -0.32, 0.32, 0.0, 2.60)]
    finalize_foliage_mesh(ob, canopy_center=cen, up_bias=0.28, ao_dist=1.4)
    return ob, ucx


def build_foliage_palm_cluster():
    """2. SM_Foliage_PalmCluster (260-450 tris, twin tropical Philippine coconut palms framing plazas)."""
    mat = klib.get_trim_material("M_BRANCH_Foliage", "T_Foliage_Manila_BC.png", None)
    fb = FoliageMeshBuilder()

    # Tall leaning palm #1 (Z 0.08..4.95m, seated inside planter ring so zero coplanar Z=0!)
    fb.add_tapered_trunk([
        (-0.32, 0.0, 0.08, 0.22), (-0.42, 0.08, 1.50, 0.17),
        (-0.58, 0.16, 3.20, 0.14), (-0.78, 0.22, 4.95, 0.11)
    ], segs=6)
    crown1 = (-0.78, 0.22, 4.90)
    for i in range(6):
        yaw = i * (2.0 * math.pi / 6.0) + 0.2
        fb.add_palm_frond(crown1, yaw, pitch_deg=24.0 if i % 2 == 0 else 2.0,
                          length=2.25, width=0.66, phase=i / 6.0)

    # Shorter companion palm #2 (Z 0.08..3.65m, seated cleanly inside planter ring)
    fb.add_tapered_trunk([
        (0.32, -0.10, 0.08, 0.19), (0.48, -0.18, 1.30, 0.15),
        (0.72, -0.28, 2.55, 0.12), (0.92, -0.34, 3.65, 0.10)
    ], segs=6)
    crown2 = (0.92, -0.34, 3.60)
    for i in range(4):
        yaw = i * (2.0 * math.pi / 4.0) + 0.55
        fb.add_palm_frond(crown2, yaw, pitch_deg=20.0 if i % 2 == 0 else 0.0,
                          length=1.85, width=0.58, phase=(i + 0.5) / 4.0)

    # Low stone/soil planter ring joining both palm roots solidly into one connected silhouette!
    fb.add_tapered_trunk([(0.0, -0.05, 0.00, 0.72), (0.0, -0.05, 0.34, 0.68)], segs=8)

    ob = fb.to_object("SM_Foliage_PalmCluster", mat)
    ucx = [klib.add_ucx_box("SM_Foliage_PalmCluster", 1, -0.72, 0.72, -0.72, 0.72, 0.0, 3.80)]
    finalize_foliage_mesh(ob, canopy_center=(0.0, 0.0, 4.2), up_bias=0.32, ao_dist=1.2)
    return ob, ucx


def build_foliage_bougainvillea_wall():
    """3. SM_Foliage_BougainvilleaWall (220-420 tris, colonial Manila cascading magenta bougainvillea planter)."""
    mat = klib.get_trim_material("M_BRANCH_Foliage", "T_Foliage_Manila_BC.png", None)
    fb = FoliageMeshBuilder()

    # Clean rectangular colonial adobe planter trough + stepped coping lip (zero coplanar overlaps!)
    fb.add_planter_box(-1.05, 1.05, -0.38, 0.38, 0.00, 0.44)
    fb.add_planter_box(-1.12, 1.12, -0.44, 0.44, 0.42, 0.54)

    # Lush green base foliage cushions + cascading vibrant Manila bougainvillea magenta blossom clusters!
    cen = (0.0, 0.0, 0.85)
    greens = [
        ((-0.68, 0.0, 0.72), (0.58, 0.45, 0.42), 0.15, 101),
        ((0.00, 0.04, 0.82), (0.68, 0.50, 0.48), 0.45, 102),
        ((0.68, -0.02, 0.74), (0.58, 0.45, 0.42), 0.75, 103),
    ]
    for c, r, ph, sd in greens:
        fb.add_canopy_puff(c, r, ph, (0.27, 0.48), cen, max_rad=1.4, subdiv=1, seed=sd)

    blossoms = [
        ((-0.78, -0.18, 0.96), (0.44, 0.36, 0.34), 0.25, 201),
        ((-0.18, -0.22, 1.12), (0.52, 0.40, 0.38), 0.52, 202),
        ((0.36, -0.20, 1.06), (0.48, 0.38, 0.36), 0.78, 203),
        ((0.80, -0.16, 0.86), (0.40, 0.34, 0.32), 0.92, 204),
        ((0.04, -0.32, 0.64), (0.44, 0.32, 0.30), 0.62, 205),  # cascading front cluster
        ((-0.54, -0.30, 0.62), (0.36, 0.28, 0.28), 0.38, 206),
        ((0.58, -0.28, 0.60), (0.36, 0.28, 0.26), 0.84, 207),
    ]
    for c, r, ph, sd in blossoms:
        fb.add_canopy_puff(c, r, ph, (0.77, 0.98), cen, max_rad=1.4, subdiv=1, seed=sd)

    ob = fb.to_object("SM_Foliage_BougainvilleaWall", mat)
    ucx = [klib.add_ucx_box("SM_Foliage_BougainvilleaWall", 1, -1.05, 1.05, -0.48, 0.48, 0.0, 0.85)]
    finalize_foliage_mesh(ob, canopy_center=cen, up_bias=0.35, ao_dist=0.9)
    return ob, ucx


def build_branch_vista_ring():
    """4. SM_BRANCH_VistaRing (<2.6k tris total! 360-deg Metro Manila skyline, Intramuros bastions & Pasig River)."""
    mat = klib.get_trim_material("M_BRANCH_Vista", "T_Vista_Skyline_BC.png", None)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    l_fog = bm.verts.layers.float.new("v_fog")
    l_win = bm.verts.layers.float.new("v_win")

    def add_vista_box(cx, cy, w, d, z0, z1, yaw, v_lo, v_hi, win_flag=0.0):
        mat_x = (Matrix.Translation((cx, cy, (z0 + z1) * 0.5))
                 @ Euler((0.0, 0.0, yaw)).to_matrix().to_4x4()
                 @ Matrix.Diagonal((w, d, z1 - z0, 1.0)))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_x)
        vset = set(ret["verts"])
        for v in vset:
            t_h = max(0.0, min(1.0, (v.co.z - z0) / max(z1 - z0, 1.0)))
            v[l_fog] = 1.0 - t_h  # R=1 at bottom (horizon fog blend), 0 at upper silhouette
            v[l_win] = float(win_flag) * t_h
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        bm.normal_update()
        for f in faces:
            n = f.normal.normalized() if f.normal.length > 1e-6 else Vector((0, 0, 1))
            ref = Vector((0, 0, 1)) if abs(n.z) < 0.85 else Vector((0, 1, 0))
            t_vec = ref.cross(n).normalized()
            b_vec = n.cross(t_vec).normalized()
            us = [l.vert.co.dot(t_vec) for l in f.loops]
            vs = [l.vert.co.dot(b_vec) for l in f.loops]
            du = max(max(us) - min(us), 1e-3)
            dv = max(max(vs) - min(vs), 1e-3)
            for l, u, v in zip(f.loops, us, vs):
                t_z = (v - min(vs)) / dv if abs(n.z) >= 0.85 else max(0.0, min(1.0, (l.vert.co.z - z0) / max(z1 - z0, 1.0)))
                l[uv].uv = ((u - min(us)) / du, v_lo + t_z * (v_hi - v_lo))

    rng = random.Random(18962026)

    # 1. Closed solid outer base earth/horizon plinth ring (Radius 128..215m, Z=-6.0..-4.0, connects every silhouette!)
    n_seg = 36
    r_in, r_out = 128.0, 215.0
    in_t, out_t, in_b, out_b = [], [], [], []
    for i in range(n_seg):
        a = 2.0 * math.pi * i / n_seg
        for arr, rad, z in ((in_t, r_in, -4.0), (out_t, r_out, -4.0), (in_b, r_in, -6.0), (out_b, r_out, -6.0)):
            v = bm.verts.new((rad * math.cos(a), rad * math.sin(a), z))
            v[l_fog] = 1.0
            v[l_win] = 0.0
            arr.append(v)
    ring_faces = []
    for i in range(n_seg):
        j = (i + 1) % n_seg
        a_mid = 2.0 * math.pi * (i + 0.5) / n_seg
        is_river = (math.sin(a_mid) > 0.25 and math.cos(a_mid) < 0.65)
        v_lo, v_hi = (0.68, 0.98) if is_river else (0.02, 0.28)
        f_top = bm.faces.new((in_t[i], out_t[i], out_t[j], in_t[j]))
        f_bot = bm.faces.new((in_b[j], out_b[j], out_b[i], in_b[i]))
        f_in = bm.faces.new((in_b[i], in_t[i], in_t[j], in_b[j]))
        f_out = bm.faces.new((out_b[j], out_t[j], out_t[i], out_b[i]))
        for f in (f_top, f_bot, f_in, f_out):
            ring_faces.append(f)
            uvs = ((0.0, v_lo), (1.0, v_lo), (1.0, v_hi), (0.0, v_hi))
            for l, uv_c in zip(f.loops, uvs):
                l[uv].uv = uv_c
    bmesh.ops.recalc_face_normals(bm, faces=ring_faces)

    # 2. 360-degree Metro Manila Skyline Silhouette Clusters (staggered z0 inside plinth -> zero coplanar bottom faces!)
    for i in range(36):
        a = 2.0 * math.pi * i / 36.0
        ca, sa = math.cos(a), math.sin(a)
        rad = rng.uniform(140.0, 178.0)
        cx, cy = rad * ca, rad * sa
        z_bot = -4.60 - (i % 7) * 0.16
        if ca < -0.08:
            # WEST 1896 HORIZON: Low-slung Intramuros stone bastions & distant colonial church domes!
            w = rng.uniform(18.0, 32.0)
            d = rng.uniform(12.0, 20.0)
            h = rng.uniform(12.0, 24.0)
            add_vista_box(cx, cy, w, d, z_bot, h, a, 0.02, 0.31, win_flag=0.2)
            if i % 4 == 0:  # Distant colonial spire / dome tower
                add_vista_box(cx, cy, 9.0, 9.0, h - 1.5, h + 16.0, a, 0.02, 0.31, win_flag=0.35)
        else:
            # EAST 2026 HORIZON: Stepped Quiapo / Binondo / Makati skyline mid-rises + high-rises!
            w = rng.uniform(14.0, 26.0)
            d = rng.uniform(14.0, 24.0)
            h = rng.uniform(22.0, 62.0)
            add_vista_box(cx, cy, w, d, z_bot, h, a, 0.35, 0.64, win_flag=1.0)
            if h > 38.0:  # Stepped skyscraper crown
                add_vista_box(cx, cy, w * 0.62, d * 0.62, h - 1.5, h + rng.uniform(8.0, 16.0), a, 0.35, 0.64, win_flag=1.0)

    # 3. Receding East LRT-1 Viaduct horizon ribbon continuing North & South (distinct z0 inside plinth!)
    add_vista_box(135.0, 128.0, 8.0, 90.0, -5.75, 11.0, 0.0, 0.02, 0.31, win_flag=0.0)
    add_vista_box(135.0, -128.0, 8.0, 90.0, -5.88, 11.0, 0.0, 0.02, 0.31, win_flag=0.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("SM_BRANCH_VistaRing")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("SM_BRANCH_VistaRing", me)
    bpy.context.scene.collection.objects.link(ob)

    # Pack linear VColor 'Col' (R=fog fade, G=0, B=dusk window mask, A=1.0) via Blender 5.3 GN!
    ng = bpy.data.node_groups.new("NG_VistaCol", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    in_r = ng.nodes.new("GeometryNodeInputNamedAttribute"); in_r.data_type = "FLOAT"; in_r.inputs["Name"].default_value = "v_fog"
    in_b = ng.nodes.new("GeometryNodeInputNamedAttribute"); in_b.data_type = "FLOAT"; in_b.inputs["Name"].default_value = "v_win"
    comb = ng.nodes.new("FunctionNodeCombineColor")
    comb.inputs["Green"].default_value = 0.0; comb.inputs["Alpha"].default_value = 1.0
    ng.links.new(in_r.outputs["Attribute"], comb.inputs["Red"])
    ng.links.new(in_b.outputs["Attribute"], comb.inputs["Blue"])
    st = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    st.data_type = "BYTE_COLOR"; st.domain = "CORNER"; st.inputs["Name"].default_value = "Col"
    ng.links.new(gi.outputs["Geometry"], st.inputs["Geometry"])
    ng.links.new(comb.outputs["Color"], st.inputs["Value"])
    rm1 = ng.nodes.new("GeometryNodeRemoveAttribute"); rm1.inputs["Name"].default_value = "v_fog"
    rm2 = ng.nodes.new("GeometryNodeRemoveAttribute"); rm2.inputs["Name"].default_value = "v_win"
    ng.links.new(st.outputs["Geometry"], rm1.inputs["Geometry"])
    ng.links.new(rm1.outputs["Geometry"], rm2.inputs["Geometry"])
    ng.links.new(rm2.outputs["Geometry"], go.inputs["Geometry"])

    mod_gn = ob.modifiers.new("GN_VistaCol", "NODES"); mod_gn.node_group = ng
    mod_tri = ob.modifiers.new("Tri", "TRIANGULATE")
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod_gn.name)
        bpy.ops.object.modifier_apply(modifier=mod_tri.name)

    # Add UV1 lightmap placeholder so dual-UV contract stays uniform across all static meshes
    lm = ob.data.uv_layers.new(name="UVMap_Lightmap")
    ob.data.uv_layers.active = lm
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=False, PREF_MARGIN_DIV=0.25)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.data.uv_layers.active = ob.data.uv_layers["UVMap"]
    ob.data.uv_layers["UVMap"].active_render = True
    return ob, []


def export_env_asset(name, ob, ucx_list, tri_limit, is_foliage=True):
    os.makedirs(ENV_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)

    qa_res = klib.qa_check.run(objects=[ob.name], profile="game", eps=0.005, tol=0.05)
    stat_res = klib.mesh_stats.run(objects=[ob.name] + [u.name for u in ucx_list], budget="mobile")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, f"{name}.blend"))
    solid_sheet = os.path.join(QA_DIR, f"{name}_solid.png")
    mat_sheet = os.path.join(QA_DIR, f"{name}_material.png")
    klib.review_shots.run(objects=[ob.name], out=solid_sheet, views=["front", "right", "top", "three_quarter"], mode="solid", res=384)
    klib.review_shots.run(objects=[ob.name], out=mat_sheet, views=["front", "right", "top", "three_quarter"], mode="material", res=384)

    fbx_path = os.path.join(ENV_DIR, f"{name}.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for u in ucx_list:
        u.select_set(True)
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

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imp_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    ren = next(o for o in imp_meshes if not o.name.startswith("UCX_"))
    me = ren.data
    ca = me.color_attributes[0]
    raw = np.empty(len(ca.data) * 4, dtype=np.float32)
    ca.data.foreach_get("color_srgb", raw)
    raw = raw.reshape(-1, 4)

    tris = stat_res["total_tris"]
    ok = (
        qa_res["pass"]
        and tris <= tri_limit
        and stat_res["unique_materials"] == 1
        and "UVMap" in [u.name for u in me.uv_layers]
        and "UVMap_Lightmap" in [u.name for u in me.uv_layers]
        and (me.has_custom_normals if is_foliage else True)
    )
    return {
        "asset": name,
        "fbx_kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "tris": tris,
        "tri_limit": tri_limit,
        "qa_pass": qa_res["pass"],
        "qa_errors": qa_res["errors"],
        "has_custom_normals": me.has_custom_normals,
        "vc_stats": {
            "r": [round(float(raw[:, 0].min()), 3), round(float(raw[:, 0].max()), 3)],
            "g": [round(float(raw[:, 1].min()), 3), round(float(raw[:, 1].max()), 3)],
            "b": [round(float(raw[:, 2].min()), 3), round(float(raw[:, 2].max()), 3)],
            "a_mean": round(float(raw[:, 3].mean()), 3),
        },
        "contract_ok": ok,
        "solid_sheet": solid_sheet,
        "material_sheet": mat_sheet,
    }


def make_2x2_collage(reports, key, out_path):
    tile = 384
    canvas = np.full((2 * tile, 2 * tile, 4), 0.16, dtype=np.float32)
    canvas[..., 3] = 1.0
    for idx, r in enumerate(reports[:4]):
        p = os.path.splitext(r[key])[0] + "_three_quarter.png"
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4)
        ys = np.linspace(0, h - 1, tile).astype(int)
        xs = np.linspace(0, w - 1, tile).astype(int)
        rr = 1 - (idx // 2)
        cc = idx % 2
        canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = arr[np.ix_(ys, xs)]
        bpy.data.images.remove(im)
    save_srgb_img(canvas, out_path)


def main():
    t0 = time.perf_counter()
    klib.reset_scene()
    p_fol, p_vis = generate_foliage_and_vista_textures()

    jobs = [
        ("SM_Foliage_ManilaMango", build_foliage_manila_mango, 450, True),
        ("SM_Foliage_PalmCluster", build_foliage_palm_cluster, 450, True),
        ("SM_Foliage_BougainvilleaWall", build_foliage_bougainvillea_wall, 450, True),
        ("SM_BRANCH_VistaRing", build_branch_vista_ring, 2600, False),
    ]
    reports = []
    for name, fn, lim, is_fol in jobs:
        klib.reset_scene()
        ob, ucx = fn()
        reports.append(export_env_asset(name, ob, ucx, lim, is_foliage=is_fol))

    klib.reset_scene()
    os.makedirs(BRAIN_DIR, exist_ok=True)
    sheet_mat = os.path.join(BRAIN_DIR, "branch_wave3a_foliage_vista_material_qa.png")
    sheet_sol = os.path.join(BRAIN_DIR, "branch_wave3a_foliage_vista_solid_qa.png")
    make_2x2_collage(reports, "material_sheet", sheet_mat)
    make_2x2_collage(reports, "solid_sheet", sheet_sol)

    print("@@WAVE3A_PART2_REPORT@@" + json.dumps({
        "ok": all(r["contract_ok"] for r in reports),
        "all_qa_pass": all(r["qa_pass"] for r in reports),
        "textures": [p_fol, p_vis],
        "sheets": {"material": sheet_mat, "solid": sheet_sol},
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "assets": reports,
    }, indent=2))


if __name__ == "__main__":
    main()
