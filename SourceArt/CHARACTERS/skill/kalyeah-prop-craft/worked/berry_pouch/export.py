# Write the game files. CLOTH=FOLDER python3 export.py FOLDER   writes SM_BerryPouch.fbx (two versions, one bone) and reads it back
import sys, bpy, numpy as np
from shape import *; from sheet import layout_as
out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.scale_length = 1.; mat = bpy.data.materials.new('M_BerryPouch'); keep = {}
ar = bpy.data.objects.new('BerryPouch_Rig', bpy.data.armatures.new('BerryPouch_Rig')); s.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
b = ar.data.edit_bones.new('pouch_swing'); b.head = (0, 0, 0); b.tail = (0, 0, -.05); bpy.ops.object.mode_set(mode='OBJECT')
base = build(0)
for lod in LODS:
    m = build(lod); P, N_, A, Q, I = flat(m); uv = layout_as(m, base); key, first, inv = np.unique(P.round(4), axis=0, return_index=True, return_inverse=True); q = inv.ravel()[Q]
    F = []; L = []      # a corner that is folded to one point becomes a triangle; an empty face goes away
    for a, c in zip(q.tolist(), Q.tolist()):
        k = [i for i in range(4) if a[i] != a[i - 1]]
        if len(k) > 2 and len({a[i] for i in k}) == len(k): F.append([a[i] for i in k]); L += [c[i] for i in k]
    nm = 'SM_BerryPouch_LOD%d' % lod; me = bpy.data.meshes.new(nm); me.from_pydata((P[first] / 100).tolist(), [], F); me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[L].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.normals_split_custom_set(N_[L].tolist())
    ob = bpy.data.objects.new(nm, me); s.collection.objects.link(ob); me.materials.append(mat); ob.vertex_groups.new(name='pouch_swing').add(list(range(len(first))), 1., 'REPLACE'); ob.parent = ar; ob.modifiers.new('Armature', 'ARMATURE').object = ar
    corner = len(np.unique(np.c_[[i for f in F for i in f], uv[L].round(5), N_[L].round(3)], axis=0)); keep[nm] = (P[first], uv[L], sum(len(f) - 2 for f in F), corner, F)
bpy.ops.object.select_all(action='SELECT'); f = out + '/SM_BerryPouch.fbx'; bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'MESH', 'ARMATURE'}, add_leaf_bones=False, bake_anim=False, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='OFF')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)
for nm, (P, uv, n, corner, F) in keep.items():
    r = bpy.data.objects[nm]; v = np.array([r.matrix_world @ x.co for x in r.data.vertices]) * 100; u = np.zeros(len(r.data.loops) * 2); r.data.uv_layers[0].data.foreach_get('uv', u); e = {}
    for z in F:
        for a, b in zip(z, z[1:] + z[:1]): e[min(a, b), max(a, b)] = e.get((min(a, b), max(a, b)), 0) + 1
    print(nm, 'triangles', n, 'points', len(P), 'points on the graphics chip', corner, '| read back differs by', round(float(np.abs(v - P).max()), 4), 'cm, uv', round(float(np.abs(u - uv.ravel()).max()), 6), '| edges with 3 faces', sum(x > 2 for x in e.values()))
print('bones', [x.name for x in bpy.data.objects if x.type == 'ARMATURE'], [x.name for x in [y for y in bpy.data.objects if y.type == 'ARMATURE'][0].data.bones])
