"""The Branch film: every camera move as code. Writes one pose per frame for Unity (film.json).

Run: blender -b ../build/export.blend -P shots.py -- [--preview folder] [--only name,name] [--step 12]
Metres, x east, y north, z up as in Blender. The camera stays within 4.1 m of a floor, the map is not finished from higher.
Each line that starts with SHOT tells the smallest free space round the lens; HIT means a move goes through something.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline, PchipInterpolator

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FPS = 24


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


def world():
    """The whole map as one tree, to measure how close the lens comes."""
    deps, verts, faces = bpy.context.evaluated_depsgraph_get(), [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        me, base = o.evaluated_get(deps).to_mesh(), sum(map(len, verts))
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        m = np.array(o.matrix_world)
        verts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", t)
        faces.append(t.reshape(-1, 3) + base)
    return BVHTree.FromPolygons(np.vstack(verts).tolist(), np.vstack(faces).tolist())


EASE = {
    "both": lambda u: u * u * (3 - 2 * u),
    "drift": lambda u: 0.75 * u + 0.25 * u * u * (3 - 2 * u),  # already moving at the cut, so cuts land on motion
    "in": lambda u: u ** 1.8,
    "out": lambda u: 1 - (1 - u) ** 1.8,
    "ramp": lambda u: 0.30 * u + 0.70 * (1 / (1 + math.exp(-13 * (u - 0.55))) - 0.00078) / 0.9964,  # slow, a burst, slow
}


def spline(points):
    p = np.array(points, float)
    if len(p) == 1:
        return lambda u: p[0]
    d = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-3))]
    if len(p) == 2:
        return lambda u: p[0] + (p[1] - p[0]) * u
    return CubicSpline(d / d[-1], p, bc_type="natural")


def value(v, u):
    return v if isinstance(v, (int, float)) else float(PchipInterpolator(np.linspace(0, 1, len(v)), v)(u))


def move(name, seconds, eye, look, fov, roll=0.0, ease="drift", focus=None, shiver=None):
    """A crane or dolly: the eye and the point it looks at each follow a curve."""
    n, e, l = round(seconds * FPS), spline(eye), spline(look)
    out = []
    for i in range(n + 1):  # one pose more, so the last frame has a next pose to blur towards
        u = EASE[ease](i / n)
        out.append(dict(shot=name, eye=e(u), look=l(u), fov=value(fov, u), roll=value(roll, u),
                        focus=value(focus, u) if focus else 0.0, shiver=value(shiver, i / n) if shiver else 0.0))
    return out


def orbit(cuts):
    """One arc that never stops. The place under it flips between 1896 and 2026 at every cut, never faster than a safe flicker."""
    a, b, total, out, at = (-26.2, 16.6), (24.2, 15.6), sum(cuts), [], 0
    for k, n in enumerate(cuts):
        x, y = b if k % 2 else a
        for i in range(n + 1):
            u = (at + i) / total
            t, r, h = math.radians(-146 + 92 * (0.6 * u + 0.4 * u * u)), 6.0 - 1.1 * u, 1.0 + 1.7 * u
            out.append(dict(shot=f"flip_{k:02}", eye=np.array([x + r * math.cos(t), y + r * math.sin(t), h]),
                            look=np.array([x, y, 1.9]), fov=52.0 + 6 * u, roll=-5.0 * u, focus=0.0, shiver=0.0))
        at += n
    return out


FLIGHT = [  # one breath through the whole map: every number is a place the drone passes
    (-3.0, -35.0, 1.3), (-6.0, -30.5, 1.4), (-9.0, -26.3, 1.7), (-13.0, -21.5, 2.0), (-15.0, -14.0, 1.7), (-13.8, -6.5, 1.8),
    (-12.6, -0.6, 1.9), (-16.0, 4.2, 1.9), (-19.6, 8.4, 2.0), (-24.5, 11.6, 1.9), (-30.0, 13.0, 1.8), (-31.0, 17.2, 2.4), (-28.6, 20.6, 3.6),
    (-24.6, 22.8, 3.5), (-20.0, 23.2, 4.0), (-15.6, 22.6, 5.4), (-13.0, 19.4, 5.7), (-9.0, 16.4, 5.6), (-1.5, 15.2, 5.2), (6.0, 16.2, 5.4),
    (12.6, 19.2, 5.5), (16.6, 19.9, 5.3), (17.4, 16.4, 3.9), (18.4, 12.2, 1.9), (22.5, 10.6, 1.6), (28.8, 11.8, 1.8), (32.0, 17.6, 1.9),
    (35.0, 21.0, 1.7), (37.3, 18.4, 1.3), (37.3, 14.0, -0.5), (37.3, 6.0, -0.6), (37.3, -1.0, -0.4), (36.8, -6.0, 1.3), (32.6, -9.6, 1.6),
    (31.2, -16.0, 1.7), (27.0, -22.8, 1.9), (22.4, -21.5, 1.9), (21.4, -14.0, 1.7), (21.0, -5.0, 1.7), (17.2, -2.8, 1.7), (12.5, -2.6, 1.7),
    (7.0, 2.2, 1.9), (1.0, 0.8, 2.0), (-4.0, -3.4, 1.8), (-9.0, -4.2, 1.6), (-12.6, -1.6, 1.7), (-15.6, 3.6, 1.8), (-18.4, 7.4, 1.9)]


def flight(tree, seconds, end):
    """Threads the drone through the places above, keeps it off the walls, banks it into the turns and ramps its speed."""
    p = np.array(FLIGHT + end, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    s = np.arange(0, d[-1], 0.25)
    q = np.column_stack([PchipInterpolator(d, p[:, k])(s) for k in range(3)])
    ways = [Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))) for a in np.linspace(0, 6.28, 13)[:-1] for b in (-0.5, 0, 0.5)]
    keep = len(q) - 34  # the dive at the end goes where it is told
    for turn in range(160):
        push = np.zeros_like(q)
        for i in range(1, keep):
            v = Vector(q[i])
            for w in ways:
                hit = tree.ray_cast(v, w, 1.15)
                if hit[0] is not None:
                    push[i] -= np.array(w) * (1.15 - hit[3]) * 0.10
        q[1:keep] += push[1:keep]
        for _ in range(4):
            q[1:-1] = 0.5 * q[1:-1] + 0.25 * (q[:-2] + q[2:])
        q[:, 2] = np.minimum(q[:, 2], 7.6)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    path = CubicSpline(d, q)
    # speed: slow start, fast in the straights, a held breath on the bridge and before the dive
    n = round(seconds * FPS)
    grid = np.linspace(0, d[-1], 900)
    head = np.gradient(np.unwrap(np.arctan2(*path(grid, 1)[:, 1::-1].T)), grid)
    head = np.convolve(np.pad(np.abs(head), 20, "edge"), np.ones(41) / 41, "valid")
    pace = 1 / (1 + 3.2 * head)
    f = grid / d[-1]
    pace *= 0.35 + 0.65 * np.clip(f / 0.06, 0, 1)
    pace *= 1 - 0.45 * np.exp(-((grid - d[-1] * 0.385) / 7) ** 2)
    pace *= 1 - 0.55 * np.clip((f - 0.965) / 0.035, 0, 1)
    clock = np.r_[0, np.cumsum(np.diff(grid) / (0.5 * (pace[1:] + pace[:-1])))]
    where = PchipInterpolator(clock / clock[-1], grid)
    out, bank = [], []
    for i in range(n + 1):
        at = float(where(i / n))
        eye = path(at)
        aims = [path(min(at + a, d[-1])) for a in (1.8, 3.2, 4.6)]
        look = np.mean(aims, 0) + (np.array(eye) - path(d[-1])) * 0.0
        if at > d[-1] - 5.0:
            look = look * 0 + path(d[-1]) + (path(d[-1]) - path(d[-1] - 0.6)) * 2
        a, b = path(at, 1), path(min(at + 1.5, d[-1]), 1)
        turn = math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])
        bank.append(np.clip(math.degrees(turn) * 0.75, -26, 26))
        out.append(dict(shot="flight", eye=eye, look=look, focus=0.0, shiver=0.0))
    bank = np.convolve(np.pad(bank, 9, "edge"), np.hanning(21)[1:-1] / np.hanning(21).sum(), "valid")
    for o, r, i in zip(out, bank, range(n + 1)):
        v = np.linalg.norm(out[min(i + 1, n)]["eye"] - out[max(i - 1, 0)]["eye"]) * FPS / 2
        o["roll"], o["fov"] = float(r), 66 + 12 * min(v / 22, 1)
        o["speed"] = v
        o["shiver"] = max(0.0, 1 - abs(o["eye"][0] + 1.5) / 5.0)
    fov = np.convolve(np.pad([o["fov"] for o in out], 8, "edge"), np.ones(17) / 17, "valid")
    for o, v in zip(out, fov):
        o["fov"] = float(v)
    print(f"FLIGHT {d[-1]:.0f} m, fastest {max(o['speed'] for o in out):.0f} m/s")
    return out


def film(tree):
    return [
        # 1896, slowly
        move("wake", 5.0, [(-24.0, 11.7, 0.20), (-24.4, 11.5, 0.38), (-25.4, 11.0, 1.25)], [(-25.0, 13.1, 0.02), (-25.3, 15.4, 1.1), (-25.7, 24.0, 4.6)], [40, 48], ease="both", focus=[1.1, 3.5, 9.0]),
        move("tram", 3.4, [(-26.9, -14.6, 0.35), (-29.2, -10.2, 0.55), (-31.3, -6.0, 1.5)], [(-28.6, -3.0, 1.4), (-28.9, -2.0, 1.7), (-28.6, 1.5, 2.0)], [44, 56], roll=[0, -3]),
        move("lamp", 2.8, [(-12.9, -7.4, 1.0), (-13.6, -4.4, 1.7)], [(-14.6, 0.4, 3.4), (-14.2, 1.2, 2.7)], [50, 42], roll=[4, 0]),
        move("flowers", 2.8, [(-19.2, 11.7, 1.25), (-21.5, 11.3, 1.35)], [(-21.0, 14.2, 1.35), (-21.6, 14.4, 1.4)], 40, focus=[3.0, 3.0]),
        move("west", 4.2, [(-14.2, 16.4, 4.35), (-14.7, 16.6, 5.2), (-15.2, 16.8, 7.2)], [(-26.0, 17.0, 3.6), (-34.0, 19.0, 6.5), (-48.0, 22.0, 10.5)], [44, 58], ease="both", focus=[2.4, 14.0, 30.0]),
        # through the seam
        move("cross", 3.8, [(-11.6, -4.6, 1.5), (-8.0, -4.2, 1.5), (-1.6, -1.2, 1.5), (2.6, 2.4, 1.6)], [(-6.0, -4.0, 1.6), (2.0, -0.4, 1.9), (6.0, 8.0, 3.2), (0.6, 17.0, 6.0)], [48, 80, 56], roll=[0, 8, 0], ease="ramp", shiver=[0, 0.2, 1, 0.2, 0]),
        # 2026, the same moves mirrored
        move("east", 3.8, [(13.0, 16.4, 4.35), (13.6, 16.6, 5.2), (14.2, 16.8, 7.1)], [(24.0, 17.0, 3.8), (32.0, 18.0, 6.5), (48.0, 21.0, 11.0)], [44, 58], ease="both", focus=[2.4, 14.0, 30.0]),
        move("jeep", 2.8, [(30.4, -14.6, 0.35), (31.2, -9.6, 0.6), (31.0, -5.6, 1.4)], [(27.9, -3.5, 1.2), (27.7, -2.6, 1.4), (27.4, 1.0, 1.8)], [44, 56], roll=[0, 3]),
        move("signs", 2.6, [(21.3, -15.6, 1.0), (20.9, -11.2, 1.7)], [(20.4, -4.0, 3.2), (19.6, -5.0, 2.7)], [50, 42], roll=[-4, 0]),
        orbit([34, 28, 22, 17, 13, 10, 8, 6, 6, 5, 5, 5, 5, 5, 30]),
        flight(tree, 23.0, [(-20.2, 10.4, 1.4), (-20.9, 11.5, 0.55), (-21.25, 12.05, 0.10)]),
    ]


def pose(f):
    eye, to = Vector(f["eye"]), Vector(f["look"]) - Vector(f["eye"])
    return Matrix.Translation(eye) @ (to.to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(f["roll"]), 3, "Z")).to_4x4()


def main():
    tree, only, frames, bad = world(), arg("--only"), [], 0
    for shot in film(tree):
        starts = [i for i, f in enumerate(shot) if i == 0 or f["shot"] != shot[i - 1]["shot"]] + [len(shot)]
        for a, b in zip(starts, starts[1:]):
            part = shot[a:b]
            free = [tree.find_nearest(Vector(f["eye"]))[3] for f in part]
            hits = sum(1 for f, g in zip(part, part[1:]) if (h := tree.ray_cast(Vector(f["eye"]), Vector(g["eye"] - f["eye"]), float(np.linalg.norm(g["eye"] - f["eye"]))))[0] is not None)
            height = []
            for f in part:
                h = tree.ray_cast(Vector(f["eye"]), Vector((0, 0, -1)), 30)
                height.append(h[3] if h[0] is not None else 99)
            bad += hits
            print(f"SHOT {part[0]['shot']}: {len(part) - 1} frames, free {min(free):.2f} m at {int(np.argmin(free))}, highest {max(height):.1f} m at {int(np.argmax(height))}{f', HIT {hits}' if hits else ''}")
            for i, f in enumerate(part[:-1]):
                m, g = pose(f), pose(part[i + 1])
                frames.append(dict(f, m=m, next=g, fov2=part[i + 1]["fov"], cut=i == 0))
    print(f"FILM {len(frames)} frames, {len(frames) / FPS:.1f} s, {bad} hits")
    write(frames)
    if arg("--preview"):
        preview([f for f in frames if not only or any(f["shot"].startswith(o) for o in only.split(","))], Path(arg("--preview")), int(arg("--step", "1")))


def write(frames):
    """Unity is left-handed with y up: swap y and z of the place, the way ahead and the way up."""
    def six(m):
        r = m.to_3x3()
        e, ahead, up = m.translation, -r.col[2], r.col[1]
        return [round(v, 5) for a in (e, ahead, up) for v in (a.x, a.z, a.y)]
    out = []
    for f in frames:
        turn = (f["m"].to_quaternion().rotation_difference(f["next"].to_quaternion())).angle
        turn = min(turn, 2 * math.pi - turn)
        slide = (f["m"].translation - f["next"].translation).length / 4  # things 4 m away
        blur = math.degrees(turn + slide) / f["fov"] * 1080 * 0.5  # pixels smeared while the shutter is open
        out.append(dict(shot=f["shot"], a=six(f["m"]), b=six(f["next"]), fov=round(f["fov"], 3), fov2=round(f["fov2"], 3), focus=round(f["focus"], 3), shiver=round(min(f["shiver"], 1), 3), blur=round(blur, 1)))
    b = np.array([o["blur"] for o in out])
    print(f"BLUR pixels: middle {np.median(b):.0f}, most {b.max():.0f}")
    (HERE / "film.json").write_text('{"fps": %d, "frames": [\n%s\n]}\n' % (FPS, ",\n".join(json.dumps(o) for o in out)))


def preview(frames, folder, step):
    folder.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.color_type = "STUDIO", "TEXTURE"
    sc.display.shading.show_cavity = True
    sc.display.render_aa = "OFF"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 480, 270, 100
    sc.render.image_settings.file_format = "JPEG"
    cam = bpy.data.objects.new("Film", bpy.data.cameras.new("Film"))
    cam.data.sensor_fit, cam.data.clip_start, cam.data.clip_end = "VERTICAL", 0.03, 500
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, f in enumerate(frames):
        if i % step and not (f["cut"] and step > 1):
            continue
        cam.matrix_world, cam.data.angle_y = f["m"], math.radians(f["fov"])
        sc.render.filepath = str(folder / f"{i:05}_{f['shot']}.jpg")
        bpy.ops.render.render(write_still=True)


main()
