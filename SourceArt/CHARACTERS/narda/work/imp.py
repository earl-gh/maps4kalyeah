# Puts the new weights and all new clips into the master file: m0.blend to m1.blend.
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
from mathutils.kdtree import KDTree
a,b=opn('m0.blend');Z=dict(np.load(N+'/work/new.npz'));C=np.load(N+'/work/clips0.npz');bn=[str(x) for x in C['names']];w=np.load(N+'/work/weights.npz');WI,WW=w['wi'],w['ww']
def setw(o,I,W):
    vg={g.name:g for g in o.vertex_groups}
    for x in bn:
        if x not in vg:vg[x]=o.vertex_groups.new(name=x)
    allv=list(range(len(o.data.vertices)))
    for x in bn:vg[x].remove(allv)
    for v in allv:
        s=W[v].sum()
        for i,k in zip(I[v],W[v]):
            if k>0:vg[bn[i]].add([v],float(k/s),'REPLACE')
def uvs(o):
    me=o.data;u=np.zeros((len(me.vertices),2));l=me.uv_layers[0].data
    for lp in me.loops:u[lp.vertex_index]=l[lp.index].uv
    return u
setw(b,WI,WW);U0=uvs(b);kd=KDTree(len(b.data.vertices));K=[]
P0=np.array([v.co for v in b.data.vertices]);U6=np.c_[P0,U0*.4]
from collections import Counter
for L in(1,2):
    o=bpy.data.objects[f'C01_Narda_LOD{L}'];o.data.calc_loop_triangles();P=np.array([v.co for v in o.data.vertices]);X=np.c_[P,uvs(o)*.4];I=np.zeros((len(P),4),int);W=np.zeros((len(P),4))
    for v in range(len(P)):
        d=((U6-X[v])**2).sum(1);n3=np.argpartition(d,3)[:3];c=Counter()
        for j in n3:
            for i,k in zip(WI[j],WW[j]):c[int(i)]+=k/(d[j]+1e-6)
        for q,(i,k) in enumerate(c.most_common(2 if L==2 else 4)):I[v,q]=i;W[v,q]=k
    setw(o,I,W);print('OUT LOD',L,'tris',len(o.data.loop_triangles),'max bones',(W>0).sum(1).max())
def write(name,Q,Lo,loop):
    full='AN_C01_Narda_'+name;ac=bpy.data.actions.get(full)
    if ac:
        sl=[s for s in ac.slots if s.target_id_type=='OBJECT'][0];bag=ac.layers[0].strips[0].channelbag(sl)
        for f in list(bag.fcurves):bag.fcurves.remove(f)
    else:
        ac=bpy.data.actions.new(full);sl=ac.slots.new('OBJECT','Armature');bag=ac.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(sl,ensure=True)
    n=len(Q);fr=np.arange(1,n+1,dtype='f4')
    def cur(path,i,v):
        f=bag.fcurves.new(path,index=i)
        if np.ptp(v)<1e-6:f.keyframe_points.add(1);f.keyframe_points[0].co=(1,v[0]);return
        f.keyframe_points.add(n);f.keyframe_points.foreach_set('co',np.c_[fr,v].ravel().astype('f4'));f.keyframe_points.foreach_set('interpolation',[1]*n);f.update()
    for k,x in enumerate(bn):
        for i in range(4):cur(f'pose.bones["{x}"].rotation_quaternion',i,Q[:,k,i])
        if abs(Lo[:,k]).max()>1e-6:
            for i in range(3):cur(f'pose.bones["{x}"].location',i,Lo[:,k,i])
    ac.use_frame_range=True;ac.frame_start=1;ac.frame_end=n;ac.use_cyclic=bool(loop);ac.use_fake_user=True
for k in Z:
    if k[:2]=='Q_':write(k[2:],Z[k],Z['L_'+k[2:]],Z['loop_'+k[2:]])
# proof: Blender bends the body the same way the plain numpy preview did
sys.modules.pop('rig',None);import rig
for c,f in(('Run',5),('Piko_Throw',9),('CrouchWalk',4)):
    act(c);bpy.context.scene.frame_set(f+1);d=np.linalg.norm(skinned()-rig.lbs(rig.nclip(c)[f]),axis=1);print('OUT same pose check',c,'largest difference cm',round(d.max()*130,3))
import bmesh
M=np.load(N+'/work/mesh.npz');drop=set(M['drop'].tolist());Tc=C['co'][C['tri']].mean(1);Uc=C['triuv'].mean(1);X6=np.c_[Tc,Uc*.4]
for L in(0,1,2):
    o=bpy.data.objects[f'C01_Narda_LOD{L}'];me=o.data;ul=me.uv_layers[0].data;F=[]
    for p in me.polygons:
        q=np.r_[np.mean([me.vertices[v].co for v in p.vertices],0),np.mean([ul[l].uv for l in p.loop_indices],0)*.4]
        if abs(q[0])<.12 and .85<q[2]<.92 and int(((X6-q)**2).sum(1).argmin()) in drop:F.append(p.index)
    bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.faces[i] for i in F],context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    dl=bm.verts.layers.deform.verify();ul=bm.loops.layers.uv.active;hd=o.vertex_groups['head'].index;V=[bm.verts.new(v) for v in M[f'v{L}']]
    for sk in bm.verts.layers.shape.values():
        for v in V:v[sk]=v.co
    for v in V:v[dl][hd]=1
    for f in M[f'f{L}']:
        f_=bm.faces.new([V[i] for i in f]);f_.smooth=True
        for l in f_.loops:l[ul].uv=M['uv']
    bm.normal_update();bm.to_mesh(me);bm.free();me.update();me.calc_loop_triangles();print('OUT LOD',L,'old glasses faces gone',len(F),'triangles now',len(me.loop_triangles))
# closest-distance and far copies for phones: LOD3 from LOD2
o=bpy.data.objects['C01_Narda_LOD2'];n3=o.copy();n3.data=o.data.copy();n3.name='C01_Narda_LOD3';n3.data.name='C01_Narda_LOD3';o.users_collection[0].objects.link(n3)
t=len(n3.data.loop_triangles);d=n3.modifiers.new('d','DECIMATE');d.ratio=min(1,1100/t)
while n3.modifiers[0]!=d:n3.modifiers.move(len(n3.modifiers)-1,0)
bpy.context.view_layer.objects.active=n3
if n3.data.shape_keys:n3.shape_key_clear()
with bpy.context.temp_override(object=n3,active_object=n3):bpy.ops.object.modifier_apply(modifier='d')
n3.data.calc_loop_triangles();print('OUT LOD 3 triangles',len(n3.data.loop_triangles))
bpy.ops.wm.save_as_mainfile(filepath=N+'/work/m1.blend');print('OUT saved',len(bpy.data.actions))
