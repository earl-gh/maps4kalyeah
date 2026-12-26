# Reads one hero file (FBX or blend) and never changes it: joints, skin mesh, weights, UV. Run: blender -b -P read_hero.py -- hero.fbx out.npz
import bpy,sys,os,numpy as np
f,out=sys.argv[-2:]
if f.lower().endswith('.fbx'):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=f,use_anim=False)
else:bpy.ops.wm.open_mainfile(filepath=f,load_ui=False,use_scripts=False)
arms=[o for o in bpy.data.objects if o.type=='ARMATURE' and 'pelvis' in o.data.bones];assert len(arms)==1,('need exactly one hero skeleton',[a.name for a in arms]);a=arms[0]
a.data.pose_position='REST';bpy.context.view_layer.update()
ms=[o for o in bpy.data.objects if o.type=='MESH' and o.name.endswith('LOD0')]
body=[o for o in ms if not o.name.startswith('SM_')];assert len(body)==1,('need exactly one body with LOD0',[o.name for o in ms])
names=[b.name for b in a.data.bones];ix={n:i for i,n in enumerate(names)};A=np.array(a.matrix_world)
H=np.array([(A@np.r_[np.array(b.head_local),1])[:3] for b in a.data.bones]);pa=np.array([ix[b.parent.name] if b.parent else -1 for b in a.data.bones])
P=[]
for o in body+[o for o in ms if o.name.startswith('SM_WaistRope')]:
    me=o.data;me.calc_loop_triangles();W=np.array(o.matrix_world);n=len(me.vertices);v=np.empty(n*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)@W[:3,:3].T+W[:3,3]
    L=len(me.loops);u=np.empty(L*2);me.uv_layers[0].data.foreach_get('uv',u);cn=np.empty(L*3);(me.corner_normals.foreach_get('vector',cn) if len(me.corner_normals) else (me.calc_normals_split(),me.loops.foreach_get('normal',cn)));cn=cn.reshape(-1,3)@np.linalg.inv(W[:3,:3]);cn/=np.linalg.norm(cn,axis=1,keepdims=True)
    lv=np.empty(L,int);me.loops.foreach_get('vertex_index',lv);T=np.array([t.loops for t in me.loop_triangles]);wi=np.zeros((n,4),int);ww=np.zeros((n,4));g={q.index:q.name for q in o.vertex_groups};lost=0
    if o in body or o.vertex_groups:
        for q in me.vertices:
            e=sorted([(x.weight,ix[g[x.group]]) for x in q.groups if g[x.group] in ix and x.weight>1e-4],reverse=True)[:4]
            if not e:lost+=1;e=[(1,ix['pelvis'])]
            for k,(w,b) in enumerate(e):wi[q.index,k]=b;ww[q.index,k]=w
        ww/=ww.sum(1,keepdims=True)
    else:wi[:,0]=ix['pelvis'];ww[:,0]=1
    P.append((o.name,v,u.reshape(-1,2),cn,lv,T,wi,ww));print('OUT',o.name,'points',n,'triangles',len(T),'points without a bone',lost)
D=dict(names=names,pa=pa,H=H,parts=[p[0] for p in P])
for k,(_,v,u,cn,lv,T,wi,ww) in enumerate(P):D.update({f'v{k}':v,f'uv{k}':u,f'cn{k}':cn,f'lv{k}':lv,f'T{k}':T,f'wi{k}':wi,f'ww{k}':ww})
np.savez(out,**D);print('OUT saved',out,len(names),'bones')
