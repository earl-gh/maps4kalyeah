import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import json
D='./';O=D+'Narda_ready/';os.makedirs(O+'animations',exist_ok=True);part=argv[0];a,b=opn(D+'ready.blend');s=bpy.context.scene;K=dict(use_selection=True,global_scale=1.0,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',use_armature_deform_only=False,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',path_mode='STRIP')
for o in s.objects:o.hide_viewport=False;o.hide_set(False);o.select_set(False)
if a.animation_data:a.animation_data_clear()
for p in a.pose.bones:p.matrix_basis.identity()
a.select_set(True);bpy.context.view_layer.objects.active=a
if part=='body':
    M=[bpy.data.objects[f'C01_Narda_LOD{i}'] for i in range(4)]+[o for o in s.objects if o.type=='MESH' and 'WaistRope' in o.name]
    for o in M:o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=O+'C01_Narda_Ready.fbx',object_types={'ARMATURE','MESH'},bake_anim=False,mesh_smooth_type='FACE',**K);import shutil;os.makedirs(O+'textures',exist_ok=True);shutil.copy(D+'a_new.png',O+'textures/T_C01_Narda_Albedo.png');print('OUT body',[(o.name,sum(len(p.vertices)-2 for p in o.data.polygons)) for o in M])
else:
    n=0
    for i,k in enumerate(sorted(x.name for x in bpy.data.actions if x.name.startswith('AN_C01_Narda_M_'))):
        if i%3!=int(part):continue
        f0,f1=act(k);s.frame_start=1;s.frame_end=f1;s.render.fps=30;bpy.ops.export_scene.fbx(filepath=O+f'animations/{k}.fbx',object_types={'ARMATURE'},bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0.0,**K);n+=1
    print('OUT clips',n)
