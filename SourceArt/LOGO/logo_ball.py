# The exact K + Y bent round the cardboard sphere. python logo_ball.py FOLDER OUT.png SIZE SAMPLES     DRAFT=1 paints at half the size
# Every point keeps its distance and direction from the middle of the logo, measured along the ball. So the shape stays the exact one, only bent.
import sys, os, numpy as np
import outline
outline.SET.update(outline.EXACT)
import cardboard_ball as cb
unit = cb.unit
MIDDLE, SCALE, DEEP = unit((-.08, -.96, .13)), .00206, 150.                      # where the middle of the logo sits, seen from the camera at minus y. Size of one logo unit on a ball of radius 1. Depth of the blocks
LEAN = unit((-.50, -.72, .60))                                                  # all blocks stand out nearly the same way, up and to the left, so their right sides and undersides show
RIGHT = unit(np.cross((0, 0, 1), MIDDLE)); UP = np.cross(MIDDLE, RIGHT)
cb.RIPS = ((unit((.85, -.42, -.30)), .33, .9),)                                 # the torn place moves aside


def wrap(V):
    p = (V[:, :2] - [250., 360.]) * SCALE; r = np.linalg.norm(p, axis=1); a = p / np.maximum(r, 1e-9)[:, None]; t = a[:, :1] * RIGHT + a[:, 1:] * UP; s, c = np.sin(r)[:, None], np.cos(r)[:, None]
    out = MIDDLE * c + t * s; go = t * c - MIDDLE * s; side = a[:, 1:] * RIGHT * -1 + a[:, :1] * UP                      # away from the middle, and round it
    X, Y = a[:, :1] * go - a[:, 1:] * side, a[:, 1:] * go + a[:, :1] * side
    e = out * .25 + LEAN * .75; e = e / np.linalg.norm(e, axis=1)[:, None]
    return out * 1.004 + e * V[:, 2:] * SCALE + [0, 0, 1], X, Y, out, e                                    # the ball stands on the floor, its middle is at 1


if __name__ == '__main__':
    maps = cb.maps()
    import bpy, cardboard
    from mathutils import Vector
    d = os.path.abspath(sys.argv[1]); os.makedirs(d, exist_ok=True); s = cb.studio(*maps, int(sys.argv[3]), int(sys.argv[4]), 2.95); s.cycles.shading_system = True; cardboard.DEEP = DEEP; cardboard.blocks(d, wrap)
    k = bpy.data.objects['key']; k.location = (-5.2, -5.2, 6.2); k.rotation_euler = (Vector((0, 0, 1)) - k.location).to_track_quat('-Z', 'Y').to_euler(); k.data.size = k.data.size_y = .9; k.data.energy = 760; bpy.data.objects['fill'].data.energy = 28      # more from the front, so each block has its own short shadow
    s.render.filepath = os.path.abspath(sys.argv[2]); bpy.ops.render.render(write_still=True)
