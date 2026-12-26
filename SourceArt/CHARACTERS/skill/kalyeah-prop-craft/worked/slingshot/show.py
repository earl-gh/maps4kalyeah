# Pictures on neutral gray. python3 show.py OUT.png rest|taut clay|wire|tex SIZE az,el,scale,x,y,z [more views]
import sys, math, bpy, numpy as np, mathutils
from shape import *
def scene(size, samples=32, matte=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = False
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .37, .38, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.
    s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = size
    for r, e, a in (((.75, .25, .5), 2.6, .25), ((1.2, 0, -2.2), .9, .6)):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = e; l.data.angle = a; l.rotation_euler = r; s.collection.objects.link(l)
    return s
def material(name, color=(.55, .55, .55), image=None, normal=None):
    a = bpy.data.materials.new(name); a.use_nodes = True; n = a.node_tree.nodes; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .82; b.inputs['Specular IOR Level'].default_value = .25; b.inputs['Base Color'].default_value = (*color, 1)
    if image: t = n.new('ShaderNodeTexImage'); t.image = image; a.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    if normal: normal.colorspace_settings.name = 'Non-Color'; t = n.new('ShaderNodeTexImage'); t.image = normal; q = n.new('ShaderNodeNormalMap'); a.node_tree.links.new(t.outputs[0], q.inputs['Color']); a.node_tree.links.new(q.outputs[0], b.inputs['Normal'])
    return a
def mesh(s, P, N, Q, uv=None, mat=None, name='sling'):
    me = bpy.data.meshes.new(name); me.from_pydata((P / 10).tolist(), [], Q.tolist())
    if uv is not None: l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', uv[Q].ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(Q)); me.normals_split_custom_set(N[Q].reshape(-1, 3).tolist()); o = bpy.data.objects.new(name, me); s.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def wires(s, P, Q, r=.0025):
    E = {tuple(sorted(e)) for q in Q for e in zip(q, np.roll(q, -1))}; c = bpy.data.curves.new('w', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r
    for a, b in E: p = c.splines.new('POLY'); p.points.add(1); p.points[0].co = (*(P[a] / 10), 1); p.points[1].co = (*(P[b] / 10), 1)
    o = bpy.data.objects.new('w', c); c.materials.append(material('k', (.01, .02, .05))); s.collection.objects.link(o)
def shoot(s, views, out, size, cols=4):
    from PIL import Image
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); c.data.type = 'ORTHO'; s.collection.objects.link(c); s.camera = c; I = []
    for i, (az, el, sc, *m) in enumerate(views):
        a, e = math.radians(az), math.radians(el); d = mathutils.Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); c.data.ortho_scale = sc / 10; c.location = mathutils.Vector(m) / 10 + d * 20; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = out + f'.{i}.png'; bpy.ops.render.render(write_still=True); I.append(Image.open(out + f'.{i}.png').convert('RGB'))
    cols = min(cols, len(I)); S = Image.new('RGB', (size[0] * cols, size[1] * -(-len(I) // cols)))
    for i, im in enumerate(I): S.paste(im, (i % cols * size[0], i // cols * size[1]))
    S.save(out); import os; [os.remove(out + f'.{i}.png') for i in range(len(I))]
if __name__ == '__main__':
    out, pose, how, size = sys.argv[1:5]; size = tuple(int(v) for v in size.split('x')); views = [[float(x) for x in v.split(',')] for v in sys.argv[5:]]
    m, _ = build(pose == 'taut'); P, N, A, W, Q, I = flat(m); s = scene(size, 20 if how == 'tex' else 12)
    if how == 'tex':
        from sheet import layout; import os
        uv, _ = layout(build(0)[0]); tx = os.environ.get('TEX', '/tmp/sling.png'); mt = material('t', image=bpy.data.images.load(tx), normal=bpy.data.images.load(tx.replace('.png', '_n.png')))
    else: uv = None; mt = material('c')
    mesh(s, P, N, Q, uv, mt)
    if how == 'wire': wires(s, P, Q)
    shoot(s, views, out, size)
