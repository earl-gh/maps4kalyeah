"""Materials for the finished corner. looks.json is the single source: Unity reads the same file."""
import json
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TEX = HERE.parents[2] / "Assets/_Project/Maps/BRANCH_V10/Textures"
LOOKS = {m["name"]: m for m in json.loads((HERE / "looks.json").read_text(encoding="utf-8"))["looks"]}
GRIME = 0.30  # how dark 'vary' may go, matched to the phone shader's grime maths


def name_for(m, piece):
    """A house may have its own lime wash."""
    own = f"{m}@{piece.split('@')[1]}" if "@" in piece else m
    return own if own in LOOKS else m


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


def cut_damp(me, pts):
    """Add edges at the damp heights, so the stain can fade across big plain walls."""
    bm = bmesh.new()
    bm.from_mesh(me)
    for z, _ in pts:
        if z > 0:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
    bm.to_mesh(me)
    bm.free()
    me.update()
    return [0] * len(me.polygons)


def dress(me, m, groups):
    """UVs in metres along the grain, and one tone per stone in vertex colour G."""
    k = LOOKS[m]
    if m in DAMP:
        groups = cut_damp(me, DAMP[m])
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
        if k["sheet"] and len(p) == 4:  # one whole printed page on each sheet
            for i, c in zip(q.loop_indices, ((0, 1), (1, 1), (1, 0), (0, 0)) if n.dot(SOUTH) > 0 else ((1, 0), (0, 0), (0, 1), (1, 1))):
                uv[i].uv, col[i].color = c, (0, 0, 0, 1)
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
        nm, ni = t.nodes.new("ShaderNodeNormalMap"), t.nodes.new("ShaderNodeTexImage")
        ni.image = bpy.data.images.load(str(TEX / f"T_V10_{k['tex']}_N.png"), check_existing=True)
        ni.image.colorspace_settings.is_data = True
        nm.inputs["Strength"].default_value = k["bump"]
        t.links.new(ni.outputs["Color"], nm.inputs["Color"])
        t.links.new(nm.outputs[0], s.inputs["Normal"])
    if k["vary"]:
        at, sep = t.nodes.new("ShaderNodeVertexColor"), t.nodes.new("ShaderNodeSeparateColor")
        at.layer_name = "Col"
        t.links.new(at.outputs[0], sep.inputs[0])
        colour = mul(colour, (1 - GRIME * 2,) * 3 + (1,), sep.outputs[1])
    if isinstance(colour, bpy.types.NodeSocket):
        t.links.new(colour, s.inputs["Base Color"])
    if k["glow"]:
        e = s.inputs["Emission Color"]
        if isinstance(colour, bpy.types.NodeSocket):
            t.links.new(colour, e)
        s.inputs["Emission Strength"].default_value = k["glow"]
    return mat
