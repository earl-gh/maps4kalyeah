import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from game import *
a,b=load('C01_Narda',fbx=f'{R}/game/C01_Narda.fbx');d=meta('C01_Narda')
rot,pos=clip('C01_Narda','CombatIdle_Loop')
for p in a.pose.bones:
    if not p.parent or p.name not in d or any(k in p.name for k in('index','middle','ring','pinky')):continue
    l=p.parent.bone.matrix_local.inverted()@p.bone.matrix_local;q=l.to_quaternion();v=l.to_translation();u=d[p.name]
    uq=Quaternion((u[6],u[3],-u[4],-u[5]));e=math.degrees(q.rotation_difference(uq).angle)
    print('B',p.name,'<',p.parent.name,[round(x,3) for x in v],[round(x,3) for x in u[:3]],'err',round(min(e,360-e),2))
