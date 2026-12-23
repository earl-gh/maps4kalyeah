# at 120 frames a second: when does each body part turn or move fastest before the hand's top speed?
from mocap import *
for n,a,b in(('124_01',330,480),('124_02',330,450),('124_13',540,660),('124_13',200,330)):
    W_,Q,O=bvh(n,1);an=lambda k:np.array([ang(W_[k][i][:,0],W_[k][i+4][:,0]) for i in range(a,b)]);v=lambda k:np.linalg.norm(Q[k][a+4:b+4]-Q[k][a:b],axis=1);p=[int(np.argmax(x)) for x in(an('Hips'),an('Spine1'),v('RightForeArm'),v('RightHand'))];print(n,'ms before the hand: hips',round((p[3]-p[0])*8.33),'chest',round((p[3]-p[1])*8.33),'elbow',round((p[3]-p[2])*8.33))
