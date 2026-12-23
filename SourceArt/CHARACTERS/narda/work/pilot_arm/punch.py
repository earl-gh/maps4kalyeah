# how strong is the acting of a skill clip: wind up, speed contrast, holds, hip and chest turn, crouch, stride
from used2 import *
S=['Piko_Throw','Piko_RunThrow','Piko_BlinkDepart','Piko_BlinkArrive','PitikBulag_FlickL','PitikBulag_FlickR','Ult_BatoPik_CastWave','Target_BatoPik_Throw_Rock','Target_BatoPik_Throw_Paper','Target_BatoPik_WinCelebrate','ShootRelease','Slide','Jump','Run']
def pj(n):
    P=[Pose(a,b) for a,b in zip(z['Q_'+n],z['L_'+n])];g=lambda b:np.array([p.pos(b) for p in P])*130
    B=['head','hand_l','hand_r','pelvis','foot_l','foot_r','lowerarm_l','lowerarm_r','calf_l','calf_r'];A=np.stack([g(b) for b in B],1);sp=np.linalg.norm(np.diff(A,axis=0),axis=2);h='hand_r' if sp[:,2].max()>=sp[:,1].max() else 'hand_l';H=A[:,B.index(h)]-A[:,3];v=np.diff(H,axis=0);s=np.linalg.norm(v,axis=1);k=int(s.argmax());d=v[k]/s[k];wind=(H[0]@d-(H[:k+1]@d).min())
    yaw=lambda b:np.array([(lambda m:np.degrees(np.arctan2(m[1,0],m[0,0])))(p.R(b)@REST[IX[b]][:3,:3].T) for p in P]);py,cy=np.unwrap(yaw('pelvis'),period=360),np.unwrap(yaw('spine_05'),period=360)
    body=sp.mean(1);hold=(body<.12*body.max()).mean() if body.max() else 1
    return f'{n:28s} fr {len(P):3d} fastest hand {h[-1]} {s[k]:5.1f} cm/frame at {k:2d}  wind up back {wind:5.1f} cm  held still {hold*100:3.0f}%  hips turn {np.ptp(py):4.0f}  chest against hips {np.ptp(cy-py):4.0f} deg  hips drop {A[0,3,2]-A[:,3,2].min():5.1f}  widest feet {np.linalg.norm(A[:,4,:]-A[:,5,:],axis=1).max():5.1f} cm'
if __name__=='__main__':
    with X(4) as x:print('\n'.join(x.map(pj,S)))
