"""The Branch film: every camera move as code. Writes one pose per frame for Unity (film.json), and where each clip lies in the film.

Every clip leaves with the turn the next one arrives with, and both are filmed a little longer than they are seen (HANDLE),
so finish.py can melt them together at full speed. The twist is one camera move filmed twice, in 1896 and at the same place of 2026.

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


HANDLE = 3  # frames filmed before and after each clip
EASE = {
    "both": lambda u: u * u * (3 - 2 * u),
    "drift": lambda u: 0.75 * u + 0.25 * u * u * (3 - 2 * u),
    "wake": lambda u: 0.35 * u + 0.65 * u * u * (1.6 - 0.6 * u),  # from rest, and away at speed
    "pass": lambda u: 0.62 * u + 0.38 * (0.5 + 0.5 * (2 * u - 1) ** 5),  # arrives fast, looks, leaves fast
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


def clip(name, start, end, at, whip_in=None, whip_out=None, head=HANDLE, tail=HANDLE):
    """A clip from start to end seconds of the film. at(u) gives the pose, u from 0 to 1 over all filmed frames.
    A whip is (degrees to the right, degrees up): the turn that ties the clip to its neighbour, at its fastest on the cut."""
    a, b = round(start * FPS) - head, round(end * FPS) + tail
    n, out, reach = b - a, [], 11
    for i in range(n + 1):  # one pose more, so the last frame has a next pose to blur towards
        f = dict(shot=name, focus=0.0, shiver=0.0, roll=0.0)
        f.update(at(i / n))
        side = up = 0.0
        for whip, x, sign in ((whip_out, (i - (n - tail)) / reach, 1), (whip_in, (head - i) / reach, -1)):
            if whip and x > -1:
                k = (1 + x) ** 3 if x < 0 else 1 + 3 * x  # speeds up to the cut, and holds that speed in the handle
                side, up = side + sign * k * whip[0], up + sign * k * whip[1]
        f["whip"] = (side, up)
        out.append(f)
    return dict(name=name, first=a, frames=out)


def move(eye, look, fov, roll=0.0, ease="pass", focus=None):
    """A crane or dolly: the eye and the point it looks at each follow a curve."""
    e, l = spline(eye), spline(look)

    def at(t):
        u = EASE[ease](t)
        return dict(eye=e(u), look=l(u), fov=value(fov, u), roll=value(roll, u), focus=value(focus, u) if focus else 0.0)
    return at


def orbit(place, start, end):
    """The arc round the fountain, and the same arc round the ticket booth. It nearly stops as the picture cracks at 12 s, and rushes on once it breaks."""
    turn = PchipInterpolator([7.0, 7.5, 9.0, 10.5, 12.0, 13.3, 13.5, 14.2, 15.0, 15.75, 16.2], [-90, -85, -76, -70, -66.5, -64.5, -64, -55, -43, -32, -24])
    far = PchipInterpolator([7.0, 9.0, 12.0, 13.4, 14.2, 16.2], [6.2, 5.9, 5.3, 5.0, 5.5, 5.8])
    high = PchipInterpolator([7.0, 9.0, 12.0, 13.4, 14.5, 16.2], [0.45, 0.85, 1.55, 1.7, 2.2, 2.8])
    first, n = round(start * FPS) - HANDLE, round(end * FPS) - round(start * FPS) + 2 * HANDLE

    def at(u):
        s = (first + u * n) / FPS
        t, r, h = math.radians(float(turn(s))), float(far(s)), float(high(s))
        return dict(eye=np.array([place[0] + r * math.cos(t), place[1] + r * math.sin(t), h]), look=np.array([place[0], place[1], 2.05]), fov=54.0, roll=-3.0 * (s - 7) / 9)
    return at


FLIGHT = [  # the last clip is one breath: along the back street, up the stairs, over the station and down again
    (27.5, 28.4, 1.5), (21.0, 28.6, 1.6), (14.5, 28.7, 1.7), (11.0, 28.6, 1.9), (10.2, 26.6, 2.6), (10.2, 23.4, 4.4), (10.3, 20.2, 5.8), (11.0, 18.0, 5.7), (13.4, 18.4, 5.5),
    (16.4, 19.9, 5.3), (17.4, 16.4, 3.9), (18.4, 12.2, 1.9)]


def flight(tree, n, end):
    """Threads the drone through the places above, keeps it off the walls, banks it into the turns and ramps its speed."""
    p = np.array(FLIGHT + end, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    s = np.arange(0, d[-1], 0.25)
    q = np.column_stack([PchipInterpolator(d, p[:, k])(s) for k in range(3)])
    ways = [Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))) for a in np.linspace(0, 6.28, 13)[:-1] for b in (-0.5, 0, 0.5)]
    keep = len(q) - 12  # the dive at the end goes where it is told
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
    # speed: fast in the straights, a held breath before the dive
    grid = np.linspace(0, d[-1], 900)
    head = np.gradient(np.unwrap(np.arctan2(*path(grid, 1)[:, 1::-1].T)), grid)
    head = np.convolve(np.pad(np.abs(head), 20, "edge"), np.ones(41) / 41, "valid")
    pace = 1 / (1 + 3.2 * head)
    f = grid / d[-1]
    pace *= 1 - 0.55 * np.clip((f - 0.965) / 0.035, 0, 1)
    clock = np.r_[0, np.cumsum(np.diff(grid) / (0.5 * (pace[1:] + pace[:-1])))]
    where = PchipInterpolator(clock / clock[-1], grid)
    out, bank = [], []
    for i in range(n + 1):
        at = float(where(i / n))
        eye = path(at)
        aims = [path(min(at + a, d[-1])) for a in (1.8, 3.2, 4.6)]
        look = np.mean(aims, 0)
        if at > d[-1] - 5.0:
            look = look * 0 + path(d[-1]) + (path(d[-1]) - path(d[-1] - 0.6)) * 2
        a, b = path(at, 1), path(min(at + 1.5, d[-1]), 1)
        turn = math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])
        bank.append(np.clip(math.degrees(turn) * 0.75, -26, 26))
        out.append(dict(eye=eye, look=look))
    bank = np.convolve(np.pad(bank, 9, "edge"), np.hanning(21)[1:-1] / np.hanning(21).sum(), "valid")
    for o, r, i in zip(out, bank, range(n + 1)):
        v = np.linalg.norm(out[min(i + 1, n)]["eye"] - out[max(i - 1, 0)]["eye"]) * FPS / 2
        o["roll"], o["fov"] = float(r), 66 + 12 * min(v / 22, 1)
        o["speed"] = v
    fov = np.convolve(np.pad([o["fov"] for o in out], 8, "edge"), np.ones(17) / 17, "valid")
    for o, v in zip(out, fov):
        o["fov"] = float(v)
    print(f"FLIGHT {d[-1]:.0f} m, fastest {max(o['speed'] for o in out):.0f} m/s")
    return lambda u: out[round(u * n)]


def film(tree):
    """Cuts lie on the half bars of the music, 0.75 s each."""
    last = round(30 * FPS) - 6  # the light of the crack goes out in the last six frames
    return [
        # 1896
        clip("harbour", 0, 3.0, move([(-14.2, 16.4, 4.35), (-14.7, 16.6, 5.2), (-15.2, 16.8, 7.3)], [(-26.0, 17.0, 3.8), (-34.0, 19.0, 6.6), (-48.0, 22.0, 10.8)], [42, 58], ease="wake", focus=[2.4, 14.0, 30.0]), None, (55, 0), head=0),
        clip("tram", 3.0, 5.25, move([(-26.4, -15.6, 0.4), (-29.2, -10.2, 0.6), (-31.4, -4.6, 1.5)], [(-28.6, -3.0, 1.5), (-28.8, -2.0, 1.7), (-28.4, 2.5, 2.0)], [50, 58], roll=[0, -4]), (55, 0), (50, 0)),
        clip("lamp", 5.25, 7.5, move([(-13.6, -10.4, 1.2), (-13.2, -6.4, 1.3), (-13.2, -2.6, 1.8)], [(-14.4, 0.0, 2.8), (-14.6, 0.4, 3.2), (-15.4, 3.6, 2.4)], [54, 48], roll=[4, 0]), (50, 0), (-55, 0)),
        clip("past", 7.5, 14.25, orbit((-26.2, 16.6), 7.5, 14.25), (-55, 0), None),
        # 2026
        clip("now", 12.0, 15.75, orbit((24.2, 15.6), 12.0, 15.75), None, (-55, 0)),
        clip("jeepney", 15.75, 18.0, move([(31.6, -12.6, 0.5), (31.4, -8.6, 0.75), (30.7, -4.4, 1.5)], [(28.2, -3.6, 1.3), (27.8, -2.4, 1.5), (27.6, 2.0, 1.9)], [50, 58], roll=[0, 4]), (-55, 0), (0, 42)),
        clip("skyline", 18.0, 20.25, move([(13.4, 16.2, 4.35), (13.8, 16.6, 5.3), (14.4, 17.2, 7.2)], [(24.0, 20.0, 4.2), (27.0, 23.0, 6.8), (30.0, 28.0, 10.6)], [46, 58], focus=[2.4, 14.0, 30.0]), (0, 42), (55, 0)),
        clip("market", 20.25, 22.5, move([(8.3, -21.5, 0.6), (8.9, -18.0, 0.9), (9.4, -14.0, 1.5)], [(12.0, -12.4, 1.2), (11.9, -11.6, 1.4), (10.8, -6.0, 2.2)], [48, 58], roll=[0, -3]), (55, 0), (55, 0)),
        clip("run", 22.5, last / FPS, flight(tree, last - round(22.5 * FPS) + HANDLE, [(20.0, 11.2, 1.25), (21.2, 11.55, 0.55), (22.0, 12.0, 0.10)]), (55, 0), None, tail=0),
    ]


def pose(f):
    eye, to = Vector(f["eye"]), Vector(f["look"]) - Vector(f["eye"])
    side, up = (math.radians(w) for w in f["whip"])
    turn = Matrix.Rotation(-side, 3, "Z") @ to.to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(up, 3, "X")
    return Matrix.Translation(eye) @ (turn @ Matrix.Rotation(math.radians(f["roll"]), 3, "Z")).to_4x4()


def main():
    tree, only, frames, bad, clips = world(), arg("--only"), [], 0, []
    for shot in film(tree):
        clips.append(dict(name=shot["name"], first=shot["first"], count=len(shot["frames"]) - 1, file=len(frames)))
        part = shot["frames"]
        free = [tree.find_nearest(Vector(f["eye"]))[3] for f in part]
        through = [i for i, (f, g) in enumerate(zip(part, part[1:])) if tree.ray_cast(Vector(f["eye"]), Vector(g["eye"] - f["eye"]), float(np.linalg.norm(g["eye"] - f["eye"])))[0] is not None]
        hits = len(through)
        height = []
        for f in part:
            h = tree.ray_cast(Vector(f["eye"]), Vector((0, 0, -1)), 30)
            height.append(h[3] if h[0] is not None else 99)
        bad += hits
        print(f"SHOT {part[0]['shot']}: {len(part) - 1} frames, free {min(free):.2f} m at {int(np.argmin(free))}, highest {max(height):.1f} m at {int(np.argmax(height))}{f', HIT {hits} at {through}' if hits else ''}")
        for i, f in enumerate(part[:-1]):
            m, g = pose(f), pose(part[i + 1])
            frames.append(dict(f, m=m, next=g, fov2=part[i + 1]["fov"], cut=i == 0))
    print(f"FILM {len(frames)} frames, {len(frames) / FPS:.1f} s, {bad} hits")
    write(frames, clips)
    if arg("--preview"):
        preview([f for f in frames if not only or any(f["shot"].startswith(o) for o in only.split(","))], Path(arg("--preview")), int(arg("--step", "1")))


def write(frames, clips):
    """Unity is left-handed with y up: swap y and z of the place, the way ahead and the way up."""
    def six(m):
        r = m.to_3x3()
        e, ahead, up = m.translation, -r.col[2], r.col[1]
        return [round(v, 5) for a in (e, ahead, up) for v in (a.x, a.z, a.y)]
    out = []
    for f in frames:
        turn = (f["m"].to_quaternion().rotation_difference(f["next"].to_quaternion())).angle
        turn = min(turn, 2 * math.pi - turn)
        slide = (f["m"].translation - f["next"].translation).length / 2.5  # things 2.5 m away
        blur = math.degrees(turn + slide) / f["fov"] * 1080 * 0.5  # pixels smeared while the shutter is open
        out.append(dict(shot=f["shot"], a=six(f["m"]), b=six(f["next"]), fov=round(f["fov"], 3), fov2=round(f["fov2"], 3), focus=round(f["focus"], 3), shiver=round(min(f["shiver"], 1), 3), blur=round(blur, 1)))
    b = np.array([o["blur"] for o in out])
    print(f"BLUR pixels: middle {np.median(b):.0f}, most {b.max():.0f}")
    (HERE / "film.json").write_text('{"fps": %d, "clips": %s, "frames": [\n%s\n]}\n' % (FPS, json.dumps(clips), ",\n".join(json.dumps(o) for o in out)))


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
