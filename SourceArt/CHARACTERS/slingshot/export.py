# Build everything from nothing. python3 export.py FOLDER   writes slingshot.npz, SM_Tirador.fbx, T_Tirador.png, T_Tirador_n.png
import sys, bpy, numpy as np, mathutils
from PIL import Image
from rig import *; from sheet import layout, bake
o_ = sys.argv[1]; d = data(); uv, info = layout(d['m']); P, N, W, Q = d['P'], d['N'], d['W'], d['Q']
key, first, inv = np.unique(np.c_[P, P + d['D'], W].round(4), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); q = inv[Q]      # one point where parts meet
name = [('wood' if g['part'] in ('handle', 'right', 'left', 'stub', 'cut', 'bevel') else 'patch' if g['part'].startswith('patch') else 'rubber') for g in d['m'].g]; M = pulled()
np.savez(o_ + '/slingshot.npz', co=P[first], quad=q, uv=uv[Q], normal=N[Q], pull=d['D'][first], pull_normal=d['N1'][Q], pouch=W[first], part=np.array(name)[d['I']], rest_pouch=REST_POUCH, pulled_pouch=M)
if '--no-paint' not in sys.argv:
    im, nm, _, _ = bake(1024); [Image.fromarray(a[::-1].round().astype('uint8')).save(f'{o_}/T_Tirador{e}.png') for a, e in ((im, ''), (nm, '_n'))]
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.scale_length = 1.
me = bpy.data.meshes.new('SM_Tirador'); me.from_pydata((P[first] / 100).tolist(), [], q.tolist()); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', uv[Q].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(q)); me.normals_split_custom_set(N[Q].reshape(-1, 3).tolist()); ob = bpy.data.objects.new('SM_Tirador', me); s.collection.objects.link(ob); me.materials.append(bpy.data.materials.new('M_Tirador'))
ar = bpy.data.objects.new('Tirador_Rig', bpy.data.armatures.new('Tirador_Rig')); s.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
b = ar.data.edit_bones.new('sling_root'); b.head = (0, 0, 0); b.tail = (0, 0, .05); c = ar.data.edit_bones.new('sling_pouch'); c.head = (0, 0, 0); c.tail = (0, .03, 0); c.matrix = mathutils.Matrix(np.r_[np.c_[REST_POUCH[:3, :3], REST_POUCH[:3, 3] / 100], [[0, 0, 0, 1]]].tolist()); c.parent = b; bpy.ops.object.mode_set(mode='OBJECT')
g0, g1 = ob.vertex_groups.new(name='sling_root'), ob.vertex_groups.new(name='sling_pouch')
for i, w in enumerate(W[first]):
    if w < 1: g0.add([i], float(1 - w), 'REPLACE')
    if w > 0: g1.add([i], float(w), 'REPLACE')
ob.shape_key_add(name='Basis'); k = ob.shape_key_add(name='Pull'); k.data.foreach_set('co', ((P + d['D'])[first] / 100).ravel()); ob.parent = ar; ob.modifiers.new('Armature', 'ARMATURE').object = ar
bpy.ops.object.select_all(action='SELECT'); f = o_ + '/SM_Tirador.fbx'; bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'MESH', 'ARMATURE'}, add_leaf_bones=False, bake_anim=False, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='OFF')
# read it back
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); r = [x for x in bpy.data.objects if x.type == 'MESH'][0]; v = np.array([r.matrix_world @ x.co for x in r.data.vertices]) * 100; e = {}
for z in q: 
    for a, b in zip(z, np.roll(z, -1)): e[(min(a, b), max(a, b))] = e.get((min(a, b), max(a, b)), 0) + 1
print('OUT points', len(v), 'quads', len(r.data.polygons), 'triangles', 2 * len(q), 'corner copies per point', round(len(np.unique(np.c_[q.ravel(), uv[Q].reshape(-1, 2).round(5), N[Q].reshape(-1, 3).round(3)], axis=0)) / len(v), 2)); print('OUT read back differs by', round(float(np.abs(v - P[first]).max()), 4), 'cm, shapes', [x.name for x in r.data.shape_keys.key_blocks], 'bones', [x.name for x in [y for y in bpy.data.objects if y.type == 'ARMATURE'][0].data.bones], 'edges with 3 faces', sum(x > 2 for x in e.values()), 'open edges', sum(x == 1 for x in e.values()))
