# Lists what every .blend holds: clips, frames, armature, effect meshes, images (packed or not). Writes out/inventory.json
import bpy,json,sys,time
R='/opt/kalyeah-hero-study';out={}
for l in open(R+'/work/download_list.txt'):
    p=l.strip()
    if not p:continue
    t=time.time();bpy.ops.wm.open_mainfile(filepath=f'{R}/repo/{p}',load_ui=False,use_scripts=False);s=bpy.context.scene
    d=dict(fps=s.render.fps,range=[s.frame_start,s.frame_end],scenes=[x.name for x in bpy.data.scenes],
     actions={a.name:[round(v) for v in a.frame_range]+[sorted({('obj' if sl.target_id_type=='OBJECT' else sl.target_id_type) for sl in a.slots})] for a in bpy.data.actions},
     markers=[(m.name,m.frame) for m in s.timeline_markers],
     objs=[dict(n=o.name,t=o.type,par=o.parent.name if o.parent else None,tri=(sum(len(f.vertices)-2 for f in o.data.polygons) if o.type=='MESH' else 0),
        dim=[round(v,2) for v in o.dimensions],hid=o.hide_render,act=(o.animation_data.action.name if o.animation_data and o.animation_data.action else None),
        nla=[st.name for tr in o.animation_data.nla_tracks for st in tr.strips] if o.animation_data else [],
        mats=[m.material.name if m.material else None for m in o.material_slots],scene=[x.name for x in o.users_scene],bones=len(o.data.bones) if o.type=='ARMATURE' else 0,
        mods=[m.type for m in o.modifiers]) for o in bpy.data.objects],
     imgs=[(i.name,list(i.size),bool(i.packed_file),i.filepath) for i in bpy.data.images],cols=[c.name for c in bpy.data.collections])
    out[p]=d
    A=[o for o in d['objs'] if o['t']=='ARMATURE']
    print('INV',p.split('/')[-1],round(time.time()-t,1),'s fps',d['fps'],'| arm',[(o['n'],o['bones'],o['dim'][2]) for o in A],'| meshes',sum(o['t']=='MESH' for o in d['objs']),'| actions',len(d['actions']),'| imgs packed',sum(i[2] for i in d['imgs']),'/',len(d['imgs']))
json.dump(out,open(R+'/out/inventory.json','w'))
