import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import n
a,b=opn('m0.blend')
for o in bpy.data.objects:
    if o.type=='MESH':o.hide_viewport=True
V={}
# gait numbers: for each cycle clip, feet heights and forward speed while planted, pelvis height, arm use
for c in['Run','Walk','WalkBack','StrafeL','StrafeR','CrouchWalk','CrouchWalkBack','CrouchStrafeL','CrouchStrafeR','Idle','CrouchIdle','ShootHold','Piko_HoldLoop','PitikBulag_HoldLoop','Ult_BatoPik_HoldLoop','Run_ShootHold','Walk_ShootHold']:
    f0,f1=act(c);P=[]
    for f in range(f0,f1+1):
        bpy.context.scene.frame_set(f);P.append([list(A_ .head) for A_ in (n.A.pose.bones[x] for x in('pelvis','ball_l','ball_r','foot_l','foot_r','hand_l','hand_r','head'))])
    P=np.array(P);d=np.diff(P,axis=0)*30*1.3
    print('OUT',c,'n',f1-f0,'pelvis z',P[:,0,2].min().round(3),P[:,0,2].max().round(3),'x',np.ptp(P[:,0,0]).round(3),'ball_l y',P[:,1,1].min().round(3),P[:,1,1].max().round(3),'z',P[:,1,2].min().round(3),P[:,1,2].max().round(3),'x',P[:,1,0].min().round(3),P[:,1,0].max().round(3))
    if c in('Run','Walk','StrafeL'):
        print('OUT  ballz',P[:,1,2].round(3).tolist());print('OUT  bally',P[:,1,1].round(3).tolist())
