# Final files, same export settings as the ones the game already loads. Nothing here touches the repo.
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
a,b=opn('m2.blend');s=bpy.context.scene;K=dict(use_selection=True,global_scale=1.0,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',use_armature_deform_only=False,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X')
for o in s.objects:o.hide_viewport=False;o.hide_set(False);o.select_set(False)
if a.animation_data:a.animation_data_clear()
for p in a.pose.bones:p.matrix_basis.identity()
a.select_set(True);M=[bpy.data.objects[f'C01_Narda_LOD{i}'] for i in range(4)]+[o for o in s.objects if o.type=='MESH' and 'WaistRope' in o.name]
for o in M:o.select_set(True)
bpy.context.view_layer.objects.active=a;bpy.ops.export_scene.fbx(filepath=N+'/final/C01_Narda_Unity.fbx',object_types={'ARMATURE','MESH'},bake_anim=False,mesh_smooth_type='FACE',**K);print('OUT body',[(o.name,sum(len(p.vertices)-2 for p in o.data.polygons)) for o in M])
for o in M:o.select_set(False)
Z=np.load(N+'/work/new.npz');n_=0;t=time.time()
for k in sorted(Z):
    if k[:2]!='Q_':continue
    f0,f1=act(k[2:]);s.frame_start=1;s.frame_end=len(Z[k]);s.render.fps=30
    bpy.ops.export_scene.fbx(filepath=f'{N}/final/animations/AN_C01_Narda_{k[2:]}.fbx',object_types={'ARMATURE'},bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0.0,**K);n_+=1
print('OUT clips',n_,round(time.time()-t),'s')
# read one back: the file must hold the same motion
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=N+'/final/C01_Narda_Unity.fbx');A2=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];B2=next(o for o in bpy.data.objects if o.name.startswith('C01_Narda_LOD0'));import rl
f=rl.anim(A2,N+'/final/animations/AN_C01_Narda_Run.fbx');print('OUT read back frames',f,'bones',len(A2.data.bones),'keys',[k.name for k in B2.data.shape_keys.key_blocks] if B2.data.shape_keys else None)
sys.path.insert(0,N+'/work');import rig;src=rl._src
P=rig.nclip('Run');bpy.context.scene.frame_set(5+f[0]);H=np.array([(src.matrix_world@src.pose.bones[x].matrix).translation for x in('hand_r','ball_l','head','skirt_b_04')]);G=np.array([P[5].pos(x) for x in('hand_r','ball_l','head','skirt_b_04')]);print('OUT motion difference after export, cm',(np.linalg.norm(H-G,axis=1)*130).round(2))
