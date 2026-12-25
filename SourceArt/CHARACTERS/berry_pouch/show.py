# Pictures on neutral gray. python3 show.py OUT.png clay|wire|tex SIZE COLUMNS az,el,scale,x,y,z [more views]   (CLOTH is the cloth folder, TEX the paint, LOD the version)
import sys, os, math, bpy, numpy as np, mathutils
from PIL import Image
from shape import *


def scene(size, samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .37, .38, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.
    s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = size
    for r, e, a in (((.75, .25, .5), 2.6, .25), ((1.2, 0, -2.2), .9, .6)):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = e; l.data.angle = a; l.rotation_euler = r; s.collection.objects.link(l)
    return s


def material(name, color=(.45, .42, .38), image=None, normal=None):
    a = bpy.data.materials.new(name); a.use_nodes = True; n = a.node_tree.nodes; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .88; b.inputs['Specular IOR Level'].default_value = .2; b.inputs['Base Color'].default_value = (*color, 1)
    if image: t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image); a.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    if normal: t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(normal); t.image.colorspace_settings.name = 'Non-Color'; q = n.new('ShaderNodeNormalMap'); a.node_tree.links.new(t.outputs[0], q.inputs['Color']); a.node_tree.links.new(q.outputs[0], b.inputs['Normal'])
    return a


def mesh(s, P, N, Q, uv=None, mat=None, name='pouch'):
    F = [tuple(dict.fromkeys(q)) for q in Q.tolist()]; me = bpy.data.meshes.new(name); me.from_pydata((P / 10).tolist(), [], F)
    if uv is not None: l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', uv[Q].ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(F)); me.normals_split_custom_set(N[Q].reshape(-1, 3).tolist()); o = bpy.data.objects.new(name, me); s.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def rope(s):
    """A stand-in for the waist rope, only for pictures."""
    me = bpy.data.curves.new('rope', 'CURVE'); me.dimensions = '3D'; me.bevel_depth = ROPE_R / 10; me.bevel_resolution = 6; p = me.splines.new('POLY'); p.points.add(1); p.points[0].co = (-1.2, 0, 0, 1); p.points[1].co = (1.2, 0, 0, 1); me.materials.append(material('rope', (.42, .33, .2))); s.collection.objects.link(bpy.data.objects.new('rope', me))


def wires(s, P, Q, r=.0035):
    E = {tuple(sorted(e)) for q in Q for e in zip(q, np.roll(q, -1))}; c = bpy.data.curves.new('w', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r
    for a, b in E: p = c.splines.new('POLY'); p.points.add(1); p.points[0].co = (*(P[a] / 10), 1); p.points[1].co = (*(P[b] / 10), 1)
    c.materials.append(material('k', (.01, .02, .05))); s.collection.objects.link(bpy.data.objects.new('w', c))


def aim(c, az, el, sc, m):
    a, e = math.radians(az), math.radians(el); d = mathutils.Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); c.data.ortho_scale = sc / 10; c.location = mathutils.Vector(m) / 10 + d * 20; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def camera(s):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); c.data.type = 'ORTHO'; s.collection.objects.link(c); s.camera = c; return c


def shoot(s, views, out, size, cols=4):
    c = camera(s); I = []
    for i, (az, el, sc, *m) in enumerate(views): aim(c, az, el, sc, m); s.render.filepath = out + f'.{i}.png'; bpy.ops.render.render(write_still=True); I.append(Image.open(out + f'.{i}.png').convert('RGB')); os.remove(out + f'.{i}.png')
    cols = min(cols, len(I)); S = Image.new('RGB', (size[0] * cols, size[1] * -(-len(I) // cols)))
    for i, im in enumerate(I): S.paste(im, (i % cols * size[0], i // cols * size[1]))
    S.save(out)


if __name__ == '__main__':
    out, how, size, cols = sys.argv[1:5]; size = tuple(int(v) for v in size.split('x')); views = [[float(x) for x in v.split(',')] for v in sys.argv[5:]]; m = build(int(os.environ.get('LOD', 0))); P, N_, A, Q, I = flat(m); s = scene(size, 24 if how == 'tex' else 10); uv = None; mt = material('clay')
    if how == 'tex': from sheet import layout_as; uv = layout_as(m, build(0)); tx = os.environ['TEX']; mt = material('t', image=tx, normal=tx.replace('.png', '_n.png'))
    mesh(s, P, N_, tris(P, Q, I)[0], uv, mt); rope(s)
    if how == 'wire': wires(s, P, Q)
    shoot(s, views, out, size, int(cols))
