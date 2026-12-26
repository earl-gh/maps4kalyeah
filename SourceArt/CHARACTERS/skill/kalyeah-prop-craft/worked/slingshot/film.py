# Frames of a short film. python3 film.py FOLDER PART PARTS   (TEX is the paint)
import sys, os, math, bpy, numpy as np, mathutils
from show import *; from rig import *; from sheet import layout
from scipy.spatial.transform import Rotation as R, Slerp
FPS = 24; TURN_N = 84; e3 = lambda t: t * t * (3 - 2 * t)
def move(i):
    """Frame of the second shot: pull, hold, let go, settle."""
    A, B = REST_POUCH, pulled(); t = i / FPS
    if t < .35: k = 0; sw = 0
    elif t < 1.0: k = e3((t - .35) / .65); sw = 0
    elif t < 1.6: k = 1; sw = 0
    else: u = (t - 1.6) * FPS; k = max(0, 1 - u / 2.); v = max(0, t - 1.6 - 2 / FPS); sw = math.exp(-v * 5) * math.sin(v * 22) if k == 0 else 0
    M = np.eye(4); M[:3, 3] = A[:3, 3] * (1 - k) + B[:3, 3] * k + V(0, -.9 * sw, .3 * abs(sw)); q = Slerp([0, 1], R.from_matrix([A[:3, :3], B[:3, :3]]))(k); M[:3, :3] = (R.from_euler('x', 14 * sw, degrees=True) * q).as_matrix(); return float(np.clip(k * 3, 0, 1)), M
if __name__ == '__main__':
    out_, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); d = data(); s = scene((720, 720), 12); s.cycles.use_denoising = True; s.render.threads_mode = 'FIXED'; s.render.threads = 2; s.render.use_persistent_data = True
    uv, _ = layout(d['m']); tx = os.environ['TEX']; mt = material('t', image=bpy.data.images.load(tx), normal=bpy.data.images.load(tx.replace('.png', '_n.png'))); o = None; c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); c.data.type = 'ORTHO'; s.collection.objects.link(c); s.camera = c
    for i in range(part, TURN_N + 62, parts):
        if i < TURN_N: az, el, sc, m = 360 * i / TURN_N, 10, 26, (0, 1.5, 7.5); P, N = d['P'], d['N']
        else: az, el, sc, m = 122, 16, 50, (0, 20, 9.5); P, N = pose(d, *move(i - TURN_N))
        if o: bpy.data.objects.remove(o)
        o = mesh(s, P, N, d['Q'], uv, mt); a, e = math.radians(az), math.radians(el); q = mathutils.Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); c.data.ortho_scale = sc / 10; c.location = mathutils.Vector(m) / 10 + q * 20; c.rotation_euler = (-q).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = f'{out_}/{i:04d}.png'; bpy.ops.render.render(write_still=True)
