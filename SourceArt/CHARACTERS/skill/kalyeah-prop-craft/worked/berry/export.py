# Write the game file. python3 export.py FOLDER   writes SM_Berry.fbx (near and far) and reads it back
import sys, bpy, numpy as np
from shape import *
out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.scale_length = 1.; mat = bpy.data.materials.new('M_Berry'); keep = {}
for lod in (0, 1):
    m = build(lod); key, first, inv = np.unique(m.P.round(5), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); F, L = [], []
    for q in m.Q:
        k = [i for i in range(len(q)) if inv[q[i]] != inv[q[i - 1]]]
        if len(k) > 2: F.append([int(inv[q[i]]) for i in k]); L += [q[i] for i in k]
    nm = 'SM_Berry_LOD%d' % lod; me = bpy.data.meshes.new(nm); me.from_pydata((m.P[first] / 100).tolist(), [], F); me.uv_layers.new(name='UVMap').data.foreach_set('uv', m.U[L].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.normals_split_custom_set(m.N[L].tolist()); me.materials.append(mat)
    s.collection.objects.link(bpy.data.objects.new(nm, me)); keep[nm] = (m.P[first], m.U[L], sum(len(f) - 2 for f in F), len(np.unique(np.c_[inv[L], m.U[L].round(5), m.N[L].round(3)], axis=0)), F, sum(len(f) == 4 for f in F), m.N[L])
bpy.ops.object.select_all(action='SELECT'); f = out + '/SM_Berry.fbx'; bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'MESH'}, bake_anim=False, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='OFF')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)
for nm, (P, uv, n, corner, F, quads, N) in keep.items():
    r = bpy.data.objects[nm]; v = np.array([r.matrix_world @ x.co for x in r.data.vertices]) * 100; u = np.zeros(len(r.data.loops) * 2); r.data.uv_layers[0].data.foreach_get('uv', u); c = np.array([r.matrix_world.to_3x3().normalized() @ x.vector for x in r.data.corner_normals]); e = {}
    for z in F:
        for a, b in zip(z, z[1:] + z[:1]): e[min(a, b), max(a, b)] = e.get((min(a, b), max(a, b)), 0) + 1
    print(nm, 'triangles', n, '| quads', quads, 'of', len(F), 'faces | points', len(P), '| on the graphics chip', corner, '| read back differs by', round(float(np.abs(v - P).max()), 5), 'cm, uv', round(float(np.abs(u - uv.ravel()).max()), 7), ', normals', round(float(np.degrees(np.arccos(np.clip((c * unit(N)).sum(-1), -1, 1))).max()), 2), 'degrees | edges with 3 faces', sum(x > 2 for x in e.values()), '| open edges', sum(x == 1 for x in e.values()))
