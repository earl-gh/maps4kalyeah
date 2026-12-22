import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from game import *
P=[]
def go(az,z=.6,d=2.7,fov=30,elev=5):
    orbit(co,az,d,z,fov,elev);p=f'{R}/out/_g{len(P)}.png';shot(p);P.append(p)
h='C01_Narda'
a,b=load(h,fbx=f'{R}/game/C01_Narda.fbx');co=studio(400,500)
for c,t,az in(('CombatIdle_Loop',.3,30),('Run_Fwd_Loop',.1,90),('Run_Fwd_Loop',.3,90),('Run_Fwd_Loop',.5,60),('Run_Fwd_Loop',.3,180),('CrouchIdle_Loop',.3,60),('CrouchIdle_Loop',.3,180),('CrouchWalk_Loop',.3,90),('Jump',.35,60),('Aim_ADS_Loop',.3,30),('Plant_Defuse_Loop',.5,60),('Vault_Low',.15,60)):
    rot,pos=clip(h,c);gpose(a,rot,pos,t);go(az)
sheet(P,4,f'{R}/out/GAME_Narda.jpg')
