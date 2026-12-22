# Skeleton rest pose and every Narda clip to one numpy file, so clips can be edited without Blender.
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import n
a,b=opn('m0.blend');D={};bn=[x.name for x in a.data.bones]
D['names']=np.array(bn);D['parent']=np.array([bn.index(x.parent.name) if x.parent else -1 for x in a.data.bones]);D['rest']=np.array([np.array(x.matrix_local) for x in a.data.bones]);D['len']=np.array([x.length for x in a.data.bones])
modes=set(p.rotation_mode for p in a.pose.bones);print('OUT modes',modes);odd=set()
for ac in bpy.data.actions:
    if not ac.name.startswith('AN_C01_Narda_'):continue
    f0,f1=[int(v) for v in ac.frame_range];nF=f1-f0+1;act(ac.name);bag=ac.layers[0].strips[0].channelbag(a.animation_data.action_slot)
    Q=np.zeros((nF,len(bn),4));Q[...,0]=1;L=np.zeros((nF,len(bn),3))
    for fc in bag.fcurves:
        if not fc.data_path.startswith('pose.bones['):odd.add(fc.data_path);continue
        nm=fc.data_path.split('"')[1];k=fc.data_path.rsplit('.',1)[1]
        if nm not in bn:odd.add(nm);continue
        v=[fc.evaluate(f) for f in range(f0,f1+1)]
        if k=='rotation_quaternion':Q[:,bn.index(nm),fc.array_index]=v
        elif k=='location':L[:,bn.index(nm),fc.array_index]=v
        elif k=='scale':
            if abs(np.array(v)-1).max()>1e-3:odd.add(nm+'.scale')
        else:odd.add(fc.data_path)
    Q/=np.linalg.norm(Q,axis=2,keepdims=True);c=ac.name[13:];D['Q_'+c]=Q;D['L_'+c]=L
print('OUT odd',odd)
me=b.data;G={g.index:g.name for g in b.vertex_groups};W=np.zeros((len(me.vertices),4),int);w=np.zeros((len(me.vertices),4))
for v in me.vertices:
    gs=sorted([(g.weight,bn.index(G[g.group])) for g in v.groups if G[g.group] in bn and g.weight>0],reverse=True)[:4]
    for i,(x,k) in enumerate(gs):W[v.index,i]=k;w[v.index,i]=x
D['co']=np.array([v.co for v in me.vertices]);D['wi']=W;D['ww']=w/np.maximum(w.sum(1,keepdims=True),1e-9);D['tri']=np.array([p.vertices[:] for p in me.polygons])
uv=np.empty(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);D['triuv']=np.array([[uv[l] for l in p.loop_indices] for p in me.polygons])
a.animation_data_clear()
for x in a.pose.bones:x.matrix_basis.identity()
for o in bpy.data.objects:
    if o.type=='ARMATURE' and o!=a and o.animation_data:o.animation_data_clear()
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
for nm,on,bo in(('sling','SM_Prop_Slingshot_LOD0','hand_l'),('stone','SM_Prop_PikoStone_LOD0','hand_r'),('pouch','SM_Prop_AmmoPouch_LOD0','pouch_swing'),('rope','SM_WaistRope_C01_Narda_LOD0','pelvis')):
    e=bpy.data.objects[on].evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();D['p_'+nm+'_co']=np.array([e.matrix_world@v.co for v in m.vertices]);D['p_'+nm+'_tri']=np.array([t.vertices[:] for t in m.loop_triangles]);D['p_'+nm+'_b']=bn.index(bo);e.to_mesh_clear()
from skirt import Skirt
s=Skirt(a,b);D['legs']=np.array(s.legs);D['cloth']=np.array(s.cloth);D['rad']=np.array([s.R['thigh_l'],s.R['calf_l'],s.R['thigh_r'],s.R['calf_r']]);D['skrest']=s.rest
np.savez(N+'/work/clips0.npz',**D);print('OUT clips',sum(k.startswith('Q_') for k in D))
