from anime import *;import sys
def go(a):
    n,x,y,c=a.split(',');x,y,c=int(x),int(y),int(c);J=mocap_(n)[x:y];f=J[len(J)//2]['pelvis']@np.array([0,-1.,0]);J=yaw_all(J,-np.degrees(np.arctan2(f[0],-f[1])),J[0]['hips']);S=[fk(J[i]) for i in np.linspace(0,len(J)-1,c).astype(int)];return [skin(*s).astype('f4') for s in S],[s[1]['pelvis'] for s in S]
mocap_=retarget
if __name__=='__main__':
    with X_(4) as x:R=list(x.map(go,sys.argv[1:]))
    X=[p for r in R for p in r[0]];B=[b for r in R for b in r[1]];np.savez('pv.npz',X=np.array(X),pose=np.arange(len(X)),cam=np.array([cam(-70,4,400,(b[0],b[1],62),26) for b in B]))
