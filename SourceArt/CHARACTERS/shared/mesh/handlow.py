# blender: the hand from the wrist loop on, thinned to about N triangles, never across the wrist cut
import bpy,bmesh,numpy as np,sys
D='__WORK__/n43/';z=np.load(D+'handhi.npz');o={}
for q in'lr':
    V,F=z['V'+q],z['F'+q];me=bpy.data.meshes.new('h');me.from_pydata(V.tolist(),[],F.tolist());ob=bpy.data.objects.new('h',me);bpy.context.collection.objects.link(ob)
    g=ob.vertex_groups.new(name='g')
    for i,w in enumerate(z['P'+q]):g.add([i],float(w),'REPLACE')
    m=ob.modifiers.new('d','DECIMATE');m.vertex_group='g';m.vertex_group_factor=1.0;m.use_collapse_triangulate=False;m.ratio=float(z['ratio'])
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();bm=bmesh.new();bm.from_mesh(e);bmesh.ops.triangulate(bm,faces=bm.faces[:]);nt=len(bm.faces);bmesh.ops.join_triangles(bm,faces=bm.faces[:],angle_face_threshold=.6,angle_shape_threshold=1.0);bm.verts.index_update()
    o['V'+q]=np.array([v.co for v in bm.verts]);f=[[v.index for v in x.verts] for x in bm.faces];o['F'+q]=np.array([a if len(a)==4 else a+[a[2]] for a in f]);print('OUT',q,'tris',nt,'faces',len(f),'quads',sum(len(a)==4 for a in f),'border',sum(e.is_boundary for e in bm.edges))
np.savez(D+'handlo.npz',**o)
