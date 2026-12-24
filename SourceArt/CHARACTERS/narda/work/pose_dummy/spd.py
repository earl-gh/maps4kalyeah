import sys;from mocap import *
for n in sys.argv[1:]:
    W,Q,O=bvh(n);v=lambda k:np.linalg.norm(np.diff(Q[k],axis=0),axis=1)*7.2;r,l=v('RightHand'),v('LeftHand');print(n,len(r),'R top',[(int(i),int(r[i])) for i in np.argsort(-r)[:3]],'L top',[(int(i),int(l[i])) for i in np.argsort(-l)[:3]],'per s:',' '.join(str(int(max(r[i:i+15].max(),l[i:i+15].max()))) for i in range(0,len(r),15)))
