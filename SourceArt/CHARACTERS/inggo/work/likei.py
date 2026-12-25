from like import *;import pickle
from fit import OT,COMP
P=pickle.load(open('parts.pkl','rb'))['P'];z=np.load('old_parts.npz');OV=z['V'];tr=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];f=lambda n:(P[n][0],tr(P[n][1]))
g=lambda n,p,o,b=None:gate(n,*f(p),OV,o,b)
g('face','head',z['face'],lambda a:(a[:,1]<-3)&(a[:,2]>124)&(a[:,2]<146));g('head','head',z['face'],lambda a:a[:,2]<146);g('upper','upper',z['skin']);g('upper seen','upper',z['skin'],lambda a:a[:,2]>112);g('arm','arm_l',z['skin'],lambda a:a[:,2]>83);g('leg','leg',z['skin'],lambda a:(a[:,2]<48)&(a[:,2]>8));g('sando','tank',z['shirt']);g('shorts','shorts',np.r_[z['shorts'],z['cuff']],lambda a:a[:,2]<72);g('sole','sole_l',OT[COMP==12])
