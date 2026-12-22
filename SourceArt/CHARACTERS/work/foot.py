from os import sys
sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from game import *
# While a foot is planted it must travel backward at exactly the running speed. Reports the speed each clip is really made for.
def rep(tag,F,dt,want):
    F=np.array(F);out=[]
    for k in(0,1):
        z=F[:,k,2];g=z<z.min()+.02;v=np.diff(F[:,k,1])/dt;m=g[:-1]&g[1:]
        if m.sum():out+=list(v[m])
    out=np.array(out);print('FOOT',tag,'planted samples',len(out),'clip speed m/s mean',round(float(np.mean(out)),2),'min',round(float(out.min()),2),'max',round(float(out.max()),2),'game speed',want)
for h in('C01_Narda','C05_Oriang','C08_Karding'):
    a,b=load(h);s=1.3
    f0,f1=anim(a,f'{R}/repo/characters/{h}/animations/AN_{h}_Run.fbx');F=[]
    for f in range(f0,f1+1):
        pose(a,f);F.append([list(s*(a.matrix_world@a.pose.bones['ball_'+l].head)) for l in'lr'])
    rep(h+' repo Run',F,1/30,5.2)
a,b=load('C01_Narda',fbx=f'{R}/game/C01_Narda.fbx')
for c,w in(('Run_Fwd_Loop',5.2),('Walk_Silent_Loop',3.0),('CrouchWalk_Loop',2.4),('Run_Back_Loop',-5.2)):
    rot,pos=clip('C01_Narda',c);T=max(v[-1,0] for v in rot.values());F=[]
    for i in range(int(round(T*30))+1):
        gpose(a,rot,pos,i/30);F.append([list(a.matrix_world@a.pose.bones['ball_'+l].head) for l in'lr'])
    rep('C01_Narda game '+c,F,1/30,w)
