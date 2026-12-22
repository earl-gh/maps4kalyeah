import bpy,sys
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.open_mainfile(filepath=f)
    print('OUT ==',f,bpy.context.scene.render.fps)
    for o in bpy.data.objects:
        print('OUT',o.type,o.name,'par',o.parent and o.parent.name,'dim',[round(v,2) for v in o.dimensions], (len(o.data.vertices),sum(len(p.vertices)-2 for p in o.data.polygons),[m.name for m in o.data.materials if m]) if o.type=='MESH' else '', 'hide' if o.hide_render else '')
    for a in bpy.data.actions: print('OUT ACT',a.name,[round(x) for x in a.frame_range])
    for i in bpy.data.images: print('OUT IMG',i.name,list(i.size),i.filepath,bool(i.packed_file))
