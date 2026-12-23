# how alive is a clip? act3 clips against real people. Speeds in degrees or cm a frame
from act3 import *;import mocap
def st(S,a,b):
    S=S[a:b];n=len(S);T=lambda x:np.array([aa(s[0][x],u[0][x]) for s,u in zip(S,S[1:])]);rel=lambda x,y:np.array([aa(s[0][x].T@s[0][y],u[0][x].T@u[0][y]) for s,u in zip(S,S[1:])])
    parts=[T('pelvis'),rel('pelvis','spine_03'),rel('spine_03','head'),rel('spine_03','upperarm_l'),rel('spine_03','upperarm_r'),rel('upperarm_l','lowerarm_l'),rel('upperarm_r','lowerarm_r'),rel('pelvis','thigh_l'),rel('pelvis','thigh_r')]
    dead=np.mean([np.mean(p<1.) for p in parts]);feet=np.mean([np.linalg.norm(s[1]['ball_l']-u[1]['ball_l'])<.3 and np.linalg.norm(s[1]['ball_r']-u[1]['ball_r'])<.3 for s,u in zip(S,S[1:])]);lean=np.mean([np.degrees(np.arctan2(*(lambda d:(-d[1],d[2]))(s[1]['neck_01']-s[1]['pelvis']))) for s in S]);return f'joints asleep {dead:.0%}, both feet glued {feet:.0%}, body lean {lean:.0f}, hip speed {np.mean(parts[0]):.1f}, off arm {np.mean(parts[3]):.1f}, back twist {np.mean(parts[1]):.1f}'
C_=clips()
for k in('toss','flick','duel','round','sling','jump'):print('mine ',k,st(solved(C_[k]),0,99))
for n,a,b in(('124_13',135,170),('124_01',90,125),('127_06',4,40),('75_13',12,50)):print('real ',n,st([mocap.fk(j) for j in mocap.retarget(n)[a:b]],0,99))
