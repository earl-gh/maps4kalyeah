import bpy,sys,json,numpy as np
c=sys.argv[-1]; import os; H=os.environ['HEROES'].rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{H}characters/{c}/exports/{c}_Unity.fbx',use_anim=False)
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; b=[o for o in bpy.data.objects if o.name.endswith('LOD0') and not o.name.startswith('SM_')][0]
M=np.array(b.matrix_world); P=np.array([v.co for v in b.data.vertices])@M[:3,:3].T+M[:3,3]; z0=P[:,2].min(); S=130/np.ptp(P[:,2])
W=np.array(A.matrix_world); B={k.name:((W@np.append(np.array(k.head_local),1))[:3]*S) for k in A.data.bones}
d=lambda x,y: float(np.linalg.norm(B[x]-B[y]))
gn=[g.name for g in b.vertex_groups]; dom=np.array([gn[max(v.groups,key=lambda g:g.weight).group] for v in b.data.vertices])
Q=P*S; hd=Q[dom=='head']; hb=B['head']
# chin: lowest point near mid line in front of head bone, weighted to head
f=-1 if B['ball_l'][1]<B['foot_l'][1] else 1
mid=hd[(abs(hd[:,0]-hb[0])<1.0)&((hd[:,1]-hb[1])*f>2)]; chin=mid[:,2].min() if len(mid) else np.nan; z=z0*S
hand=Q[[('hand_l'==x) or (x.endswith('_l') and any(s in x for s in('index','middle','ring','pinky'))) for x in dom]]; 
ft=Q[[x in('foot_l','ball_l') for x in dom]]
r=dict(c=c,chin=round(chin-z,1),heads=round(130/(130-(chin-z)),2),headw=round(float(np.ptp(hd[abs(hd[:,2]-(chin+8))<3][:,0])),1),shoulder=round(d('upperarm_l','upperarm_r'),1),uarm=round(d('upperarm_l','lowerarm_l'),1),farm=round(d('lowerarm_l','hand_l'),1),hand=round(float(np.linalg.norm(hand-B['hand_l'],axis=1).max()),1),hip=round(B['thigh_l'][2]-z,1),thigh=round(d('thigh_l','calf_l'),1),calf=round(d('calf_l','foot_l'),1),foot=round(float(np.ptp(ft[:,1])),1),footw=round(float(np.ptp(ft[:,0])),1))
print('OK',json.dumps(r,default=float))
