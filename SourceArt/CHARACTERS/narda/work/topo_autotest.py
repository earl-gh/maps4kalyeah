# Throwaway test: what does an automatic quad tool do to her parts? Works on a copy in memory, saves nothing.
import bpy,bmesh,sys,time,math,collections,numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/opt/kalyeah-hero-study/narda/work/m0.blend');o=bpy.data.objects['C01_Narda_LOD0']
lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab']
for name,L,target in(('arm',15,420),('head',8,900),('skirt',4,900),('legs',2,700)):
    me=o.data.copy();n=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(n);n.shape_key_clear() if me.shape_keys else None
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[v for v in bm.verts if lab[v.index]!=L],context='VERTS');bm.to_mesh(me);src=BVHTree.FromBMesh(bm);sv=[v.co.copy() for v in bm.verts];bm.free()
    bpy.context.view_layer.objects.active=n
    for x in bpy.context.selected_objects:x.select_set(False)
    n.select_set(True);t=time.time()
    try:r=bpy.ops.object.quadriflow_remesh(mode='FACES',target_faces=target,use_preserve_boundary=True,use_preserve_sharp=False,use_mesh_symmetry=False)
    except Exception as e:print('OUT',name,'failed',str(e)[:120]);continue
    b=bmesh.new();b.from_mesh(n.data);d=[src.find_nearest(v.co)[3]*130 for v in b.verts];new=BVHTree.FromBMesh(b);d2=[new.find_nearest(v)[3]*130 for v in sv]
    print('OUT',name,r,round(time.time()-t,1),'s faces',dict(collections.Counter(len(f.verts) for f in b.faces)),'open edges',sum(len(e.link_faces)==1 for e in b.edges),'poles not on 4 edges',sum(len(v.link_edges)!=4 and not v.is_boundary for v in b.verts),'of',len(b.verts),'| old shape missed by mean',round(float(np.mean(d2)),2),'95%',round(float(np.percentile(d2,95)),2),'worst',round(max(d2),2),'cm');b.free()
