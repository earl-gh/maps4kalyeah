# Frames of a short film: one turn, then steps with the pouch as one bone on the rope. CLOTH=FOLDER TEX=PAINT.png python3 film.py FOLDER PART PARTS
import sys, os, bpy, numpy as np, mathutils
from show import *; from sheet import layout
FPS, TURN, WALK = 24, 84, 78


def swing():
    """Angle of the bone in each frame. A real pendulum of this length, pushed by the hip at each step. The hip stops it, so it only swings out."""
    g, l, dt = 981., 7.4, 1 / 960; a = v = 0.; o = []
    for k in range(int(WALK / FPS / dt)):
        t = k * dt; push = 0 if t > 2.2 or t < .3 else 260 * max(0., np.sin(2 * np.pi * 1.9 * (t - .3))) ** 3; v += (-(g * np.sin(a)) / l + push * np.cos(a) / l - 5.5 * v) * dt; a += v * dt
        if a < 0: a, v = 0., -v * .15
        if k % int(1 / dt / FPS) == 0: o.append(a)
    return np.array(o)


if __name__ == '__main__':
    out, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); m = build(0); P, N_, A, Q, I = flat(m); s = scene((720, 720), 12); s.render.threads_mode = 'FIXED'; s.render.threads = 1; s.render.use_persistent_data = True; tx = os.environ['TEX']; sw = swing(); print('largest swing', np.degrees(sw.max()).round(1), 'degrees')
    o = mesh(s, P, N_, tris(P, Q, I)[0], layout(m)[0], material('t', image=tx, normal=tx.replace('.png', '_n.png'))); rope(s); c = camera(s)
    for i in range(part, TURN + len(sw), parts):
        az = 360 * i / TURN if i < TURN else 55; o.rotation_euler = (-sw[i - TURN] if i >= TURN else 0, 0, 0); aim(c, az, 10, 15.5, (0, -2.8, -5.7)); s.render.filepath = f'{out}/{i:04d}.png'; bpy.ops.render.render(write_still=True)
