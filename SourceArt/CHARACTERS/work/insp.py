import bpy,re
R='/opt/kalyeah-hero-study/repo/characters/'
for p in('C06_Paeng/source/C06_Paeng_AllSkills_Animations','C05_Oriang/source/C05_Oriang_Skills_Showcase','C03_Inggo/source/C03_Inggo_Skills_Showcase','C04_Jopay/source/C04_Jopay_Skills_Showcase','C12_Domeng/source/C12_Domeng_AllSkills_Animations'):
    bpy.ops.wm.open_mainfile(filepath=R+p+'.blend',load_ui=False,use_scripts=False);print('INS ##',p.split('/')[-1],'handlers',len(bpy.app.handlers.frame_change_pre),'texts',[t.name for t in bpy.data.texts])
    for o in bpy.data.objects:
        if o.parent is None or 'PROP' in o.name or o.type in('CAMERA',):
            dr=len(o.animation_data.drivers) if o.animation_data else 0
            print('INS',o.name,o.type,'cons',[(c.type,getattr(c,'subtarget','')) for c in o.constraints],'ptype',o.parent_type,o.parent_bone,'drv',dr,'loc',[round(v,2) for v in o.location],'hid',o.hide_render)
