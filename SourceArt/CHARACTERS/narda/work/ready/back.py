import sys,json;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
D='./';J=json.load(open(D+'bake.json'));C=np.load(N+'/work/clips0.npz');bn=[str(x) for x in C['names']]+[str(x) for x in np.load(D+'hair.npz')['names']]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=D+'Narda_ready/C01_Narda_Ready.fbx');A2=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];print('OUT same bone names and order',[x.name for x in A2.data.bones if x.name in bn[:114]]==bn[:114],len(A2.data.bones),'hair bones',[x.name for x in A2.data.bones if x.name in bn[114:]]==bn[114:])
for o in bpy.data.objects:
    if o.type=='MESH':print('OUT',o.name,'most bones on a point',max(sum(g.weight>1e-4 for g in v.groups) for v in o.data.vertices),'points without a bone',sum(not v.groups for v in o.data.vertices),'colour maps',len(o.data.uv_layers),'keys',[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else 0)
w=0
for nm in J:
    f=rl.anim(A2,D+f'Narda_ready/animations/AN_C01_Narda_M_{nm}.fbx');src=rl._src
    if J[nm]['loop']:
        n=int(f[1]-f[0]);Z=[]
        for t in(f[0],f[1]):bpy.context.scene.frame_set(int(t));Z.append(np.array([(src.matrix_world@src.pose.bones[x].matrix).translation for x in bn[1:]]))
        print('OUT',nm,'frames',n+1,'loop seam cm',round(np.linalg.norm(Z[0]-Z[1],axis=1).max()*130,2));continue
    bpy.context.scene.frame_set(int(f[0]));H=np.array([(src.matrix_world@src.pose.bones[x].matrix).translation for x in bn[1:]])*149.68;w=max(w,np.linalg.norm(H-np.array(J[nm]['j'][1:]),axis=1).max())
print('OUT after export the joints differ by cm',round(w,3))
