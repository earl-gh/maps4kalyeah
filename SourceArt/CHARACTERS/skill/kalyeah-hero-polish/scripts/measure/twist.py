# Do the twist bones turn in a clip? Run: blender -b -P twist.py -- clip.fbx
import bpy,sys,json,numpy as np
f=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene; a=A.animation_data.action if A.animation_data else None
r0,r1=map(int,a.frame_range); tw=[b.name for b in A.pose.bones if 'twist' in b.name]; ref=['hand_l','hand_r','lowerarm_l','upperarm_l']
R={k:[] for k in tw+ref}
import math
def twist(q): return math.degrees(2*math.atan2(q.y,q.w)) # about bone axis
for fr in range(r0,r1+1,max(1,(r1-r0)//20)):
    sc.frame_set(fr)
    for k in R:
        b=A.pose.bones.get(k)
        if b: R[k].append(b.matrix_basis.to_quaternion())
o={}
for k,v in R.items():
    if v: o[k]=(round(max(math.degrees(q.angle) if q.angle<math.pi else 360-math.degrees(q.angle) for q in v),1),round(max(abs((twist(q)+180)%360-180) for q in v),1))
print('OK',f.split('/')[-1],r0,r1,json.dumps({k:o[k] for k in ref if k in o}),'TWISTmax',max([o[k][0] for k in tw if k in o],default=None),len(tw))
