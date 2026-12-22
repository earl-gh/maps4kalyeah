"""Materials for the finished corner. looks.json is the single source: Unity reads the same file."""
import math
import json
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TEX = HERE.parents[2] / "Assets/_Project/Maps/BRANCH_V10/Textures"
_FILE = json.loads((HERE / "looks.json").read_text(encoding="utf-8"))
LOOKS = {m["name"]: m for m in _FILE["looks"]}
ZONES = _FILE.get("zones", {})  # which building wears which painted variant


def name_for(m, piece):
    """A house may have its own lime wash."""
    own = f"{m}@{piece.split('@')[1]}" if "@" in piece else m
    return own if own in LOOKS else ZONES.get(own, m)


# Wear with a cause: rain splash climbs lime plaster from the street, and basin stone darkens where it stays wet.
DAMP = {"plaster": ((0.68, 0.62), (0.98, 0.26), (1.55, 0.0)), "marble": ((0.0, 0.8), (0.24, 0.35), (0.6, 0.0))}
SOUTH = Vector((0, -1, 0))


def damp(m, z):
    """Darkness at a height, straight between the listed points."""
    pts = DAMP.get(m)
    if not pts:
        return 0
    if z <= pts[0][0]:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if z <= b:
            return p + (q - p) * (z - a) / (b - a)
    return 0


def cut_large(me, m, groups):
    """Give big plain faces a few extra points near their ends, so painted shade and gradients have somewhere to live."""
    bm = bmesh.new()
    bm.from_mesh(me)
    tag = bm.faces.layers.int.new("stone")
    bm.faces.ensure_lookup_table()
    for f, g in zip(bm.faces, groups):
        f[tag] = g
    big = []
    for f in bm.faces if not me.name.startswith(("vista", "GB_ground")) else ():
        n = f.normal
        u = Vector((0, 0, 1)).cross(n).normalized() if abs(n.z) < 0.9 else Vector((1, 0, 0))
        v = n.cross(u)
        s = [[p.co.dot(e) for p in f.verts] for e in (u, v)]
        lo, hi = [min(q) for q in s], [max(q) for q in s]
        if min(hi[0] - lo[0], hi[1] - lo[1]) > 0.55 and max(hi[0] - lo[0], hi[1] - lo[1]) > 1.3:
            big.append((f, (u, v), lo, hi))
    for f, axes, lo, hi in big:
        part = [f]
        for e, a, b in zip(axes, lo, hi):
            L = b - a
            at = [0.3, L - 0.3] if L > 0.9 else []
            k = int((L - 0.6) / 3.0)
            at += [0.3 + (L - 0.6) * q / (k + 1) for q in range(1, k + 1)]
            if abs(e.z) > 0.9 and m in DAMP:
                at += [z - a for z, _ in DAMP[m] if 0.05 < z - a < L - 0.05]
            for t in at:
                geom = part + list({x for q in part for x in q.edges}) + list({x for q in part for x in q.verts})
                got = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=e * (a + t), plane_no=e)
                part = [x for x in got["geom"] if isinstance(x, bmesh.types.BMFace)]
        many = [q for q in part if len(q.verts) > 4]
        if many:  # even triangles, because long thin ones draw painted shade as rays
            bmesh.ops.triangulate(bm, faces=many, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(me)
    bm.free()
    me.update()
    got = [0] * len(me.polygons)
    me.attributes["stone"].data.foreach_get("value", got)
    return got


def dress(me, m, groups):
    """UVs in metres along the grain, and one tone per stone in vertex colour G. smart.py turns that into painted colour."""
    k = LOOKS[m]
    groups = cut_large(me, m, groups)
    if len(groups) != len(me.polygons):
        raise ValueError(f"{me.name}: {len(groups)} stones listed for {len(me.polygons)} faces")
    uv = me.uv_layers.new(name="UVMap").data
    col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data
    seed = sum(map(ord, me.name))
    pick = {}
    for q in me.polygons:
        g = groups[q.index]
        if g not in pick:
            r = random.Random(seed * 7919 + g)
            pick[g] = (r.random(), r.random(), r.random() ** 1.6 * k["vary"])
        du, dv, tone = pick[g] if k["loose"] else (0, 0, 0)
        p = [me.vertices[i].co for i in q.vertices]
        n = q.normal
        if k["grain"]:
            u = max((b - a for a, b in zip(p, p[1:] + p[:1])), key=lambda e: e.length).normalized()
            if max(u, -u, key=lambda e: (round(e.z, 3), round(e.x, 3), e.y)) != u:
                u = -u
            v = n.cross(u)
        elif abs(n.z) > 0.8:
            u, v = Vector((1, 0, 0)), Vector((0, 1, 0))
        else:
            u = Vector((0, 0, 1)).cross(n).normalized()
            v = n.cross(u)
        if m.startswith("sign_"):  # painted signs know their own place
            import signs
            for i, c in zip(q.loop_indices, p):
                uv[i].uv, col[i].color = signs.uv(g, c), (0, 0, 0, 1)
            continue
        if m == "aura":   # standing light: its lower edge is bright, its upper edge is gone
            lo, hi = min(c.z for c in p), max(c.z for c in p)
            top = max(p, key=lambda c: c.z)
            for i, c in zip(q.loop_indices, p):
                v = 0.0 if c.z - lo < 1e-4 else 1.0   # a sheet that gets lower still fades to nothing
                if len(p) == 3 and v < 0.5 and math.hypot(c.x - top.x, c.y - top.y) > 0.02:
                    v = 1.0   # the last sheet on a crack also fades out along the crack
                uv[i].uv, col[i].color = ((c.x * 0.8 + c.y * 0.6) / k["tile"], 0.01 + 0.98 * v), (0, 0, 0, 1)
            continue
        if m.startswith("foliage_") and len(p) == 4:  # leafy ends grow from the short edge to the long one
            tip = (p[0] - p[1]).length > (p[2] - p[3]).length
            for i, c in zip(q.loop_indices, ((0, 1), (1, 1), (1, 0), (0, 0)) if tip else ((0, 0), (1, 0), (1, 1), (0, 1))):
                uv[i].uv, col[i].color = c, (0, 0, 0, 1)
            continue
        if k["sheet"] and len(p) == 4:  # one whole printed page on each sheet
            right = Vector((0, 0, 1)).cross(n)   # to the right for whoever faces the sheet
            x, y = [c.dot(right) for c in p], [c.z for c in p]
            for i, a_, b_ in zip(q.loop_indices, x, y):
                uv[i].uv = ((a_ - min(x)) / max(max(x) - min(x), 1e-6), (b_ - min(y)) / max(max(y) - min(y), 1e-6))
                col[i].color = (0, 0, 0, 1)
            continue
        for i, c in zip(q.loop_indices, p):
            uv[i].uv = (c.dot(u) / k["tile"] + du, c.dot(v) / k["tile"] + dv)
            col[i].color = (0, max(tone, damp(m, c.z)), 0, 1)


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c]


def material(name):
    mat = bpy.data.materials.get("M_" + name)
    if mat:
        return mat
    k = LOOKS[name]
    mat = bpy.data.materials.new("M_" + name)
    if name == "aura":   # light is added softly, never as a pattern of dots
        mat.surface_render_method = "BLENDED"
    try:
        mat.use_nodes = True
    except AttributeError:
        pass
    t = mat.node_tree
    s = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    s.inputs["Roughness"].default_value, s.inputs["Metallic"].default_value = k["rough"], k["metal"]
    tint = (*rgb(k["tint"]), 1)
    s.inputs["Base Color"].default_value = tint

    def mul(a, b, f=1.0):
        n = t.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", "MULTIPLY"
        ins = [i for i in n.inputs if i.type == "RGBA"]
        fac = next(i for i in n.inputs if i.type == "VALUE")
        for sock, val in ((ins[0], a), (ins[1], b), (fac, f)):
            if isinstance(val, bpy.types.NodeSocket):
                t.links.new(val, sock)
            else:
                sock.default_value = val
        return next(o for o in n.outputs if o.type == "RGBA")
    colour = tint
    if k["tex"]:
        im = t.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(TEX / f"T_V10_{k['tex']}_BC.png"), check_existing=True)
        colour = mul(im.outputs["Color"], tint)
        if k.get("cut"):  # leaf cards: the outline comes from the picture
            t.links.new(im.outputs["Alpha"], s.inputs["Alpha"])
        nm, ni = t.nodes.new("ShaderNodeNormalMap"), t.nodes.new("ShaderNodeTexImage")
        ni.image = bpy.data.images.load(str(TEX / f"T_V10_{k['tex']}_N.png"), check_existing=True)
        ni.image.colorspace_settings.is_data = True
        nm.inputs["Strength"].default_value = k["bump"]
        t.links.new(ni.outputs["Color"], nm.inputs["Color"])
        t.links.new(nm.outputs[0], s.inputs["Normal"])
        ri, sep, add = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeSeparateColor"), t.nodes.new("ShaderNodeMath")
        ri.image = bpy.data.images.load(str(TEX / f"T_V10_{k['tex']}_ORM.png"), check_existing=True)
        ri.image.colorspace_settings.is_data = True
        t.links.new(ri.outputs["Color"], sep.inputs[0])
        add.use_clamp = True
        add.operation = "ADD"
        add.inputs[1].default_value = k["rough"] - 0.5
        t.links.new(sep.outputs[1], add.inputs[0])
        t.links.new(add.outputs[0], s.inputs["Roughness"])
    if not k["glow"]:  # the painted light, shade and edges from smart.py
        at = t.nodes.new("ShaderNodeVertexColor")
        at.layer_name = "Col"
        colour = mul(mul(colour, at.outputs[0]), (2, 2, 2, 1))
    if isinstance(colour, bpy.types.NodeSocket):
        t.links.new(colour, s.inputs["Base Color"])
    if k["glow"]:
        e = s.inputs["Emission Color"]
        if isinstance(colour, bpy.types.NodeSocket):
            t.links.new(colour, e)
        else:
            e.default_value = tint
        s.inputs["Emission Strength"].default_value = k["glow"]
    return mat
