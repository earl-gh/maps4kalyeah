# read only: body mesh with corner uv, corner normals, blink shapes, and the props where they sit at rest
import bpy,sys,numpy as np
RD=sys.argv[-1]=='ready';HERE='__WORK__/nrd/'
bpy.ops.wm.open_mainfile(filepath=HERE+'ready.blend' if RD else '__CHARS__/narda/work/m0.blend',load_ui=False,use_scripts=False)
D={};a=bpy.data.objects['C01_Narda_Armature']
def grab(k,o,M=None):
    me=o.data;n=len(me.vertices);v=np.empty(n*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);L=len(me.loops);u=np.empty(L*2);me.uv_layers[0].data.foreach_get('uv',u);cn=np.empty(L*3);(me.corner_normals.foreach_get('vector',cn) if len(me.corner_normals) else (me.calc_normals_split(),me.loops.foreach_get('normal',cn)));lv=np.empty(L,int);me.loops.foreach_get('vertex_index',lv)
    ps=np.array([p.loop_start for p in me.polygons]);pt=np.array([p.loop_total for p in me.polygons]);mi=np.array([p.material_index for p in me.polygons]);cn=cn.reshape(-1,3)
    if M is not None:
        M=np.array(M);v=v@M[:3,:3].T+M[:3,3];cn=cn@np.linalg.inv(M[:3,:3]);cn/=np.linalg.norm(cn,axis=1,keepdims=True)
    D.update({k+'_v':v,k+'_uv':u.reshape(-1,2),k+'_cn':cn,k+'_lv':lv,k+'_ps':ps,k+'_pt':pt,k+'_mi':mi})
b=bpy.data.objects['C01_Narda_LOD0'];grab('b',b)
for s in b.data.shape_keys.key_blocks[1:]:
    x=np.empty(len(b.data.vertices)*3);s.data.foreach_get('co',x);D['sk_'+s.name]=x.reshape(-1,3)
a.animation_data_clear()
for x in a.pose.bones:x.matrix_basis.identity()
for o in bpy.data.objects:
    if o.type=='ARMATURE' and o!=a:
        if o.animation_data:o.animation_data_clear()
        for x in o.pose.bones:x.matrix_basis.identity()
bpy.context.view_layer.update()
for k,n in(('sling','SM_Prop_Slingshot_LOD0'),('pouch','SM_Prop_AmmoPouch_LOD0'),('rope','SM_WaistRope_C01_Narda_LOD0')):
    o=bpy.data.objects[n];grab(k,o,o.matrix_world);print('OUT',k,D[k+'_v'].min(0).round(3),D[k+'_v'].max(0).round(3))
bpy.data.images['T_Slingshot_BC'].filepath_raw='__WORK__/nrd/sling.png';bpy.data.images['T_Slingshot_BC'].file_format='PNG';bpy.data.images['T_Slingshot_BC'].save()
if RD:
    from mathutils.kdtree import KDTree
    C=np.load('__CHARS__/narda/work/clips0.npz');X=np.load(HERE+'fix.npz');bn=[str(x) for x in C['names']]+[str(x) for x in np.load(HERE+'hair.npz')['names']];kd=KDTree(len(X['co']))
    for i,p in enumerate(X['co']):kd.insert(p,i)
    kd.balance();gn={g.index:bn.index(g.name) for g in b.vertex_groups};nv=len(b.data.vertices);wi=np.zeros((nv,4),int);ww=np.zeros((nv,4));sr=np.zeros(nv,int)
    for v in b.data.vertices:
        for q,g in enumerate([g for g in v.groups if g.weight>1e-4]):wi[v.index,q]=gn[g.group];ww[v.index,q]=g.weight
        p,i,d=kd.find(v.co);sr[v.index]=i if d<.0004 else -1
    D.update(b_wi=wi,b_ww=ww,b_sr=sr);print('OUT points',nv,'new',(sr<0).sum())
np.savez('__WORK__/nrd/'+('m_ready.npz' if RD else 'm.npz'),**D)
