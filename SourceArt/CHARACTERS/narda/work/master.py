# Collect Narda, her props and every Narda clip from the three source files into one working file.
import bpy
R='/opt/kalyeah-hero-study/narda'
bpy.ops.wm.open_mainfile(filepath=R+'/src/C01_Narda_Skill1_Piko.blend',load_ui=False,use_scripts=False)
A=bpy.data.objects['C01_Narda_Armature']
def kids(o):
    r=[o]
    for c in o.children:r+=kids(c)
    return r
K=kids(A);print('OUT kids',[o.name for o in K if not o.name.startswith('FX')])
s=bpy.data.scenes.new('Narda');bpy.context.window.scene=s;s.render.fps=30
keep=[o for o in K if not o.name.startswith('FX')]
for o in keep:s.collection.objects.link(o)
for o in list(bpy.data.objects):
    if o not in keep:bpy.data.objects.remove(o)
for x in list(bpy.data.scenes):
    if x!=s:bpy.data.scenes.remove(x)
for x in list(bpy.data.actions):
    if not x.name.startswith(('AN_C01_Narda','AN_Prop_Slingshot')) or x.name.endswith('.001') : bpy.data.actions.remove(x)
for f in('Skill2_PitikBulag','Ult_BatoPik'):
    with bpy.data.libraries.load(f'{R}/src/C01_Narda_{f}.blend') as(a,b):b.actions=[n for n in a.actions if n.startswith('AN_C01_Narda') and n not in bpy.data.actions]
for x in bpy.data.actions:x.use_fake_user=True
if A.animation_data:
    A.animation_data_clear()
A.location=(0,0,0);A.rotation_euler=(0,0,0)
for b in A.pose.bones:b.matrix_basis.identity()
im=bpy.data.images.load(R+'/src/T_C01_Narda_Albedo.png')
print('OUT mat',[ (n.type,n.name,n.image.name if n.type=='TEX_IMAGE' and n.image else '') for n in bpy.data.materials['MAT_C01_Narda'].node_tree.nodes])
for i in list(bpy.data.images):
    if i.name.startswith('T_C01_Narda_Albedo') and i!=im:i.user_remap(im)
bpy.data.orphans_purge(do_recursive=True)
print('OUT constraints',[(b.name,[c.type for c in b.constraints]) for b in A.pose.bones if b.constraints],'actions',len(bpy.data.actions))
print('OUT xf',A.matrix_world, 'scale',A.scale)
for b in A.data.bones:
    print('OUT B',b.name,'<',b.parent and b.parent.name,[round(v,3) for v in b.head_local],[round(v,3) for v in b.tail_local],'dir',[round(v,2) for v in b.matrix_local.col[1][:3]],b.use_deform)
for o in keep:
    if o.type=='EMPTY':print('OUT E',o.name,o.parent_type,o.parent_bone)
b=bpy.data.objects['C01_Narda_LOD0'];print('OUT mods',[(m.type,m.name) for m in b.modifiers],'groups',len(b.vertex_groups),'uv',[u.name for u in b.data.uv_layers],'attrs',[x.name for x in b.data.attributes],'sk',b.data.shape_keys)
a=bpy.data.actions['AN_C01_Narda_Run'];print('OUT act',[ (s.name_display,s.target_id_type) for s in a.slots])
bpy.ops.wm.save_as_mainfile(filepath=R+'/work/m0.blend',compress=False)
