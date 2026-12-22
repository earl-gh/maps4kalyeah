# For each clip: does it move, which bones move, is the foot sliding, does it loop
import bpy,sys,glob,json,os
import numpy as np
root=sys.argv[sys.argv.index('--')+1]
for f in sorted(glob.glob(root+'/repo/characters/*/animations/*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];s=bpy.context.scene
    act=a.animation_data.action;f0,f1=map(int,act.frame_range);P=[];Q=[]
    names=[b.name for b in a.pose.bones]
    for fr in range(f0,f1+1):
        s.frame_set(fr);P.append([list(a.matrix_world@b.head) for b in a.pose.bones]);Q.append([list(b.matrix_basis.to_quaternion()) for b in a.pose.bones])
    P=np.array(P);Q=np.array(Q)
    dq=np.degrees(2*np.arccos(np.clip(np.abs((Q*Q[:1]).sum(-1)),0,1))).max(0)
    st=[n for n,d in zip(names,dq) if d<0.05]
    tw={n:round(float(d),1) for n,d in zip(names,dq) if 'twist' in n}
    sec={n:round(float(d),1) for n,d in zip(names,dq) if n.split('_')[0] in('skirt','cape','hair','pigtail','bag','pouch')}
    fg=max(d for n,d in zip(names,dq) if n.startswith(('index','middle','thumb')))
    b=[names.index('ball_l'),names.index('ball_r')]
    loop=np.linalg.norm(P[-1]-P[0],axis=1).max()
    print(os.path.basename(f),'fps',s.render.fps,'len',f1-f0,'mesh',sum(o.type=='MESH' for o in bpy.data.objects),'static',len(st),'/',len(names),'loopgap',round(float(loop),4),'twistmax',max(tw.values()),'sec',(max(sec.values()) if sec else None),'finger',round(float(fg),1),'pelvisZ',P[:,names.index('pelvis'),2].min().round(3),P[:,names.index('pelvis'),2].max().round(3),'ballminZ',P[:,b,2].min(0).round(3))
