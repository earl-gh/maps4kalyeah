# The exact K + Y bent round the cardboard sphere, as continents on a globe. python logo_ball.py FOLDER OUT.png SIZE SAMPLES     DRAFT=1 paints at half the size
# The flat logo is laid along the ball from its middle. It reaches a third further upright than across, so that its ends run over the horizon.
import sys, os, numpy as np
import outline
outline.SET.update(outline.EXACT)
import cardboard_ball as cb
unit = cb.unit
TILT = np.radians([9.5, -14.])                                                   # measured: with this turn the visible logo is centered in the picture, by its edges and by its weight
MIDDLE, SCALE, DEEP, EDGE = unit((np.sin(TILT[0]) * np.cos(TILT[1]), -np.cos(TILT[0]) * np.cos(TILT[1]), np.sin(TILT[1]))), .00330, 24., 16.                # the middle of the logo faces the camera, and its top and bottom ends run over the horizon. Size of one logo unit on a ball of radius 1. Depth of the pieces and their round edge
REACH = np.array([.00285, .00385])                                              # size of one logo unit along the ball, across and up. Longer upright, because the curve shortens the height to the eye
RIGHT = unit(np.cross((0, 0, 1), MIDDLE)); UP = np.cross(MIDDLE, RIGHT)
cb.RIPS, cb.WAVES = (), 58                                                       # no torn place, and finer waves, which make the ball look bigger


def wrap(V):
    p = (V[:, :2] - [250., 360.]) * REACH; r = np.linalg.norm(p, axis=1); a = p / np.maximum(r, 1e-9)[:, None]; t = a[:, :1] * RIGHT + a[:, 1:] * UP; s, c = np.sin(r)[:, None], np.cos(r)[:, None]
    out = MIDDLE * c + t * s; go = t * c - MIDDLE * s; side = a[:, 1:] * RIGHT * -1 + a[:, :1] * UP                      # away from the middle, and round it
    X, Y = a[:, :1] * go - a[:, 1:] * side, a[:, 1:] * go + a[:, :1] * side
    return out * (1.004 + V[:, 2:] * SCALE) + [0, 0, 1], X, Y, out, out                                    # the ball stands on the floor, its middle is at 1


if __name__ == '__main__':
    maps = cb.maps()
    import bpy, cardboard
    from mathutils import Vector
    d = os.path.abspath(sys.argv[1]); os.makedirs(d, exist_ok=True); s = cb.studio(*maps, int(sys.argv[3]), int(sys.argv[4])); s.cycles.shading_system = True; cardboard.DEEP, cardboard.BEVEL = DEEP, EDGE; cardboard.blocks(d, wrap)
    low = min((v.co.z for o in bpy.data.objects if o.name[:2] in ('A_', 'B_', 'C_') for v in o.data.vertices)); bpy.data.objects['studio'].location.z = min(low, 0)      # the globe stands on the lower ends of the logo
    look = lambda o, at, to: (setattr(o, 'location', at), setattr(o, 'rotation_euler', (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()))
    k = bpy.data.objects['key']; look(k, (-4.4, -4.6, 5.4), (0, 0, 1)); k.data.size = k.data.size_y = .8; k.data.energy = 620; bpy.data.objects['fill'].data.energy = 45; bpy.data.objects['rim'].data.energy = 45
    look(s.camera, (0, -3.35, .22), (0, 0, 1.0)); s.camera.data.lens = 48                                        # in the middle, close and low, so the ball looks huge
    s.render.filepath = os.path.abspath(sys.argv[2]); bpy.ops.render.render(write_still=True)
