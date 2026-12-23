# the three skills in motion. Every joint moves by its own angle; hips start first, then chest, then arm.
from poses import *
from concurrent.futures import ProcessPoolExecutor as X
e_in=lambda t:t*t;e_io=lambda t:t*t*(3-2*t)
def cl(t):return min(max(t,0),1)
def seg(f,lag):
    """returns (from, to, share): 0 stand, 1 wind up, 2 hit"""
    g=f-lag
    if g<=5:return 0,1,e_io(cl(g/5))
    if g<=7:return 1,2,-.05*e_io(cl((g-5)/2))            # sinks a little deeper before the snap
    if g<=10:return 1,2,-.05+1.05*cl((g-7)/3)**1.6
    if g<=11:return 1,2,1+.06*cl(g-10)
    if g<=14:return 1,2,1.06-.06*e_io(cl((g-11)/3))
    if g<=19:return 1,2,1-.025*cl((g-14)/5)
    return 2,0,e_io(cl((g-19)/9))*.975+.025
N=30
def mixc(C,f):
    o={};LAG=dict(pel=0,hip=0,back=.45,look=.2,up=.9,an=1.1,leg=0)
    for k in C[0]:
        n=k.split('_')[0]
        if n=='arm':continue
        a,b,t=seg(f,LAG.get(n,0) if f>5 else 0);x,y=C[a][k],C[b][k]
        if n in('hip','look','up'):o[k]=slerpR(x,y,t)
        elif n=='leg':
            t=cl(t);x,y=np.array(x,float),np.array(y,float);v=x+(y-x)*t;v[2]+=np.sin(np.pi*t)*min(7,np.hypot(*(y-x)[:2])*.28)*(b!=2 or 0) ;o[k]=v
        else:
            v=np.array(x,float)+(np.array(y,float)-np.array(x,float))*t
            if n=='an':
                for i,l in enumerate(('elbow','pron','wrist')):v[i]=np.clip(v[i],*LIM[l])
                v[3:5]=np.clip(v[3:5],0,1)
            o[k]=v
    return o
def job(k):
    C=[controls(p) for p in (STAND,)+SK[k]];HIT.clear();Y=[];S=[]
    for f in range(N):r=solve(mixc(C,f));Y.append(skin(*r));S.append(r)
    out={}
    for q in 'lr':
        up=[s[0]['spine_03'].T@s[0]['upperarm_'+q] for s in S];hd=[s[0]['lowerarm_'+q].T@s[0]['hand_'+q] for s in S];g=lambda M:max(np.degrees(np.arccos(np.clip((np.trace(a.T@b)-1)/2,-1,1))) for a,b in zip(M,M[1:]));bow=[]
        for s in S:
            u=nz(s[1]['hand_'+q]-s[1]['upperarm_'+q]);b=s[1]['lowerarm_'+q]-s[1]['upperarm_'+q];b=b-u*(b@u);bow.append((s[0]['spine_03'].T@b,np.linalg.norm(b)))
        out[q]=dict(elbow_side=round(max([ang(a[0],b[0]) for a,b in zip(bow,bow[1:]) if min(a[1],b[1])>2.6] or [0])),hand_on_wrist=round(g(hd)),wrist=round(max(ang(s[0]['lowerarm_'+q]@A[q]['f'],s[0]['hand_'+q]@A[q]['f']) for s in S)),elbow=round(max(ang(s[1]['lowerarm_'+q]-s[1]['upperarm_'+q],s[1]['hand_'+q]-s[1]['lowerarm_'+q]) for s in S)))
    v=np.array([s[1]['hand_r'] for s in S]);return k,np.array(Y,dtype='f4'),out,round(float(np.linalg.norm(np.diff(v,axis=0),axis=1).max())),sorted(set(HIT))[:6]
if __name__=='__main__':
    with X(3) as x:R=list(x.map(job,SK))
    P=np.concatenate([r[1] for r in R]);pose=[];C=[]
    for i in range(len(P)):
        for a in((-160,11,400),(-42,5,400)):pose.append(i);C.append(cam(*a,at=(0,-10,62),fov=25))
    np.savez('film.npz',X=P,pose=np.array(pose),cam=np.array(C))
    hi=[];hc=[]
    for s in range(3):
        for a in((-42,5,385),(-160,11,385)):
            for f in(7,14):hi.append(s*N+f);hc.append(cam(*a,at=(0,-10,68),fov=29))
    np.savez('still.npz',X=P,pose=np.array(hi),cam=np.array(hc))
    for r in R:print(r[0],'per frame / most:',r[2],'fastest hand cm a frame',r[3],'limits',r[4])
