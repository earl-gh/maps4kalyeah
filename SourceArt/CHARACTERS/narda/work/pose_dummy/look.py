# contact sheet source: look.py out clip:start:end ...   ten moments each, camera follows the hips
from mocap import *;import sys
from poses import cam
X=[];C=[]
for a in sys.argv[2:]:
    n,s,e=a.split(':');J=retarget(n);e=min(int(e),len(J)-1);hr=[];fs=np.linspace(int(s),e,10).astype(int)
    for f in range(len(J)):
        if f in fs:
            r=fk(J[f]);X.append(skin(*r));p=J[f]['hips'];C.append(cam(-45,6,420,at=(p[0],p[1],62),fov=25))
    print(n,'frames',len(J),'at 30 a second; lowest point',min(x[:,2].min() for x in X[-10:]).round(1))
np.savez(sys.argv[1],X=np.array(X),pose=np.arange(len(X)),cam=np.array(C))
