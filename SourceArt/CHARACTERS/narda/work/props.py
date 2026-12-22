import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
a,b=opn('m1.blend');co=review(420,420);s=bpy.context.scene;GO={'SM_Prop_Slingshot_LOD0':1200,'SM_Prop_PikoStone_LOD0':320,'SM_Prop_AmmoPouch_LOD0':900,'SM_WaistRope_C01_Narda_LOD0':320};act('Idle');s.frame_set(1);P=[]
V={n:bpy.data.objects[n] for n in GO}
def pic(tag):
    for n,o in V.items():
        for x in s.objects:
            if x.type=='MESH' and x.name!='ground':x.hide_render=x!=o
        bpy.context.view_layer.update();bb=[o.matrix_world@Vector(c) for c in o.bound_box];c=sum(bb,Vector())/8;r=max((x-c).length for x in bb);cam(co,c+Vector((.5,-1,.45)).normalized()*r*4.2,c,30);p=f'{N}/out/_pr{len(P)}.png';shot(p);P.append(p)
pic(0)
for n,t in GO.items():
    o=V[n]
    if o.data.shape_keys:print('OUT keys on',n);continue
    if o.data.users>1:o.data=o.data.copy()
    for e in o.data.edges:
        pass
    o.data.calc_loop_triangles();k=len(o.data.loop_triangles);bm=__import__('bmesh').new();bm.from_mesh(o.data);__import__('bmesh').ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bm.to_mesh(o.data);bm.free()
    d=o.modifiers.new('d','DECIMATE');d.ratio=t/k;d.use_collapse_triangulate=True
    while o.modifiers[0]!=d:o.modifiers.move(len(o.modifiers)-1,0)
    with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='d')
    for f in o.data.polygons:f.use_smooth=True
    o.data.calc_loop_triangles();print('OUT',n,k,'>',len(o.data.loop_triangles),'mods',[(m.type,getattr(m,'object',None) and m.object.name) for m in o.modifiers],'parent',o.parent and o.parent.name)
pic(1);jsheet(P,4,N+'/out/BA_PROPS.jpg')
for x in s.objects:x.hide_render=False
bpy.ops.wm.save_as_mainfile(filepath=N+'/work/m2.blend')
os.makedirs(N+'/final',exist_ok=True)
for x in s.objects:x.hide_viewport=False;x.hide_set(False);x.select_set(False)
for n,o in V.items():
    if 'Rope' in n:continue
    o.select_set(True)
    for m in o.modifiers:
        if m.type=='ARMATURE' and m.object!=a:m.object.select_set(True)
bpy.context.view_layer.objects.active=V['SM_Prop_Slingshot_LOD0'];bpy.ops.export_scene.fbx(filepath=N+'/final/Props_C01_Narda.fbx',use_selection=True,object_types={'MESH','ARMATURE'},bake_anim=False,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,mesh_smooth_type='FACE');print('OUT props saved')
