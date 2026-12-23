"""Render the key views from the greybox through the real game cameras.

Run: blender -b build/greybox.blend -P render_views.py -- [--only 03,06] [--cams hip,ads] [--size 1280x720] [--top] [--ao]
The camera rig is the plan's: pivot 1.18 m, shoulder 0.48 m, boom and FOV from the spec, shortened by walls.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "layout.json").read_text(encoding="utf-8-sig"))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


VIEWS = json.loads((HERE / arg("--views", "key_views.json")).read_text(encoding="utf-8"))


def grey(name, value):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except AttributeError:
        pass
    s = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    s.inputs["Base Color"].default_value = (*value, 1)
    s.inputs["Roughness"].default_value = 0.8
    return m


def dummy(name, material):
    """A 1.30 m stand-in: legs, body, head and arms, so scale can be judged."""
    import bmesh
    bm = bmesh.new()

    def blob(x, y, z, r, h):
        q = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=1)
        for v in q["verts"]:
            v.co = Vector((v.co.x * r + x, v.co.y * r * 0.85 + y, v.co.z * h + z))
    blob(0, 0, 1.08, 0.18, 0.22)
    blob(0, 0, 0.68, 0.19, 0.27)
    for s in (-1, 1):
        blob(0.1 * s, 0, 0.26, 0.085, 0.27)
        blob(0.24 * s, 0.08, 0.7, 0.06, 0.2)
        blob(0.1 * s, 0.05, 0.05, 0.09, 0.05)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def dusk(world, bg):
    """Peach near the horizon, soft blue above."""
    t = world.node_tree
    co, sep, ramp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.95, 0.62, 0.42, 1)
    e[1].position, e[1].color = 0.75, (0.20, 0.27, 0.52, 1)
    m = e.new(0.24)
    m.color = (0.62, 0.50, 0.60, 1)
    t.links.new(co.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.95


def setup():
    sc = bpy.context.scene
    r = sc.render
    w, h = arg("--size", "1280x720").split("x")
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(w), int(h), 100
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 88
    sc.eevee.taa_render_samples = int(arg("--samples", "24"))
    for k, v in (("use_shadows", True), ("use_raytracing", "--ao" in ARGS), ("use_fast_gi", True), ("fast_gi_distance", 4.0)):
        if hasattr(sc.eevee, k):
            setattr(sc.eevee, k, v)
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    sc.world = world
    try:
        world.use_nodes = True
    except AttributeError:
        pass
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
    bg.inputs["Strength"].default_value = 0.75
    if "--look" in ARGS:
        dusk(world, bg)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle = 3.4, math.radians(1.5)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(38), 0, math.radians(-28))  # low sun from the south-west
    sc.collection.objects.link(so)
    if "--look" in ARGS:  # late Manila afternoon: gold where the sun lands, violet-blue where it does not
        sun.energy, sun.color = 5.2, (1.0, 0.76, 0.50)
        so.rotation_euler = (math.radians(46), 0, math.radians(-34))
    cam = bpy.data.cameras.new("Cam")
    cam.sensor_fit = "VERTICAL"
    cam.clip_start, cam.clip_end = 0.05, 400
    co = bpy.data.objects.new("Cam", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    return sc, co


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def rig(sc, view, kind, hero, side=1):
    """Place the camera for one view the way the game does."""
    boom, fov = SPEC["metrics"]["cameras"][kind]
    at = view["at"]
    foot = Vector((at[0], at[1], at[2] if len(at) > 2 else 0))
    look = Vector((view["look"][0], view["look"][1], view["look"][2]))
    flat = Vector((look.x - foot.x, look.y - foot.y, 0)).normalized()
    right = Vector((flat.y, -flat.x, 0))
    pivot = foot + Vector((0, 0, SPEC["metrics"]["pivot"])) + right * SPEC["metrics"]["shoulder_x"] * side
    lift = {"skill": 0.9, "ultimate": 1.9}.get(kind, 0.12)
    sight = (look - pivot).normalized()
    behind = -flat if kind in ("skill", "ultimate") else -sight  # the boom orbits with the look pitch
    back = (behind + Vector((0, 0, lift / boom))).normalized() * boom
    deps = bpy.context.evaluated_depsgraph_get()
    hero.hide_viewport = True
    deps.update()
    hit, loc, *_ = sc.ray_cast(deps, pivot, back.normalized(), distance=boom + 0.2)
    hero.hide_viewport = False
    if hit:
        back = back.normalized() * max((loc - pivot).length - 0.2, 0.5)
    cam = sc.camera
    cam.location = pivot + back
    cam.data.angle_y = math.radians(fov)
    if kind in ("skill", "ultimate"):
        ahead = foot + flat * (7 if kind == "skill" else 6)
        aim(cam, (ahead.x, ahead.y, foot.z + (0.9 if kind == "skill" else 0)))
    else:
        d = max((look - pivot).length, 6)
        aim(cam, pivot + (look - pivot).normalized() * d)
    hero.location = foot
    hero.rotation_euler = (0, 0, math.atan2(-flat.x, flat.y))


def main():
    sc, cam = setup()
    out = (HERE / arg("--out", "review/views")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    hero = dummy("Hero", grey("HeroMat", (0.05, 0.20, 0.42)))
    foe = dummy("Foe", grey("FoeMat", (0.62, 0.05, 0.04)))
    if "--top" in ARGS:
        cam.data.type = "ORTHO"
        x0, x1, z0, z1 = SPEC["bounds"]
        cam.data.ortho_scale = max(x1 - x0, z1 - z0) + 4
        cam.location = ((x0 + x1) / 2, (z0 + z1) / 2, 120)
        cam.rotation_euler = (0, 0, 0)
        hero.hide_render = foe.hide_render = True
        r = sc.render
        r.resolution_x = r.resolution_y = 1600
        r.filepath = str(out / "top.jpg")
        bpy.ops.render.render(write_still=True)
        cam.data.type = "PERSP"
        cam.data.angle_y = math.radians(38)
        cam.location = ((x0 + x1) / 2 - 20, z0 - 50, 62)
        aim(cam, ((x0 + x1) / 2, (z0 + z1) / 2, 0))
        r.resolution_x, r.resolution_y = 1600, 900
        r.filepath = str(out / "aerial.jpg")
        bpy.ops.render.render(write_still=True)
        return
    only = arg("--only")
    side = -1 if "--left" in ARGS else 1
    for v in VIEWS:
        if only and v["id"][:2] not in only.split(","):
            continue
        for kind in arg("--cams", "hip").split(","):
            t = time.time()
            if "eye" in v:  # a free close-up for judging detail, no hero in front
                cam.location = v["eye"]
                cam.data.angle_y = math.radians(v.get("fov", 40))
                aim(cam, v["look"])
                hero.location = (0, 0, -50)
            else:
                rig(sc, v, kind, hero, side)
            e = v["enemy"]
            foe.hide_render = e is None
            e = e or [0, 0]
            foe.location = (e[0], e[1], 0)
            d = Vector(v.get("at", [0, 0])[:2]) - Vector(e[:2])
            foe.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
            name = v["id"] if kind == "hip" and side == 1 else f"{v['id']}_{kind}{'_left' if side < 0 else ''}"
            sc.render.filepath = str(out / (name + ".jpg"))
            bpy.ops.render.render(write_still=True)
            print(f"VIEW {name} {time.time() - t:.1f}s cam {tuple(round(c, 2) for c in cam.location)}")


main()
