# the tight fist, solved on the real skin: no air between the fingers, every tip in the palm, knuckles 90/110/80 at most, thumb locked over the middle bones
import json
import numpy as np
from scipy.optimize import least_squares
import gaps as Q,hpose as H,hsdf as S
from hsdf import FN,nz
G=Q.G;al=lambda i,r:(G[:,0]==i)&np.isin(G[:,1],r)
M=[[al(i,(0,1,2)),al(i,(3,4,5)),al(i,(6,7,8,9,10,11,99))] for i in range(5)];PM=(G[:,0]<0)&(Q.P[:,0]>1.2)&(Q.P[:,2]<.2);WB=(G[:,0]<0)&(np.linalg.norm(Q.P-np.array([4.7,2.1,-1.5]),axis=1)<1.7)&(Q.P[:,2]<-.2);TA=[al(i,(9,10,11,99)) for i in range(5)]
lo=np.array([80,100,58]*4+[4,10]+[-3,-8,-18,-32]+[20,-8,-23,0,10.]);hi=np.array([94,117,85]*4+[8,15]+[8,3,-4,-12]+[60,45,-4,48,75.])
wish=np.array([88,112,76, 90,114,78, 91,113,77, 90,110,75, 7,14, 1,-3,-10,-20, 46,14,-17,16,42.]);sc=np.array([8,8,10]*4+[3,3]+[3,2,4,5]+[22,22,8,22,24.])
def pose(x):
    H.CONV.update(zip(FN,x[14:18]));p={f:[*x[i*3:i*3+3],0.] for i,f in enumerate(FN)};p['cup']=[x[12],x[13]];p['thumb']=list(x[18:23]);return p
def st(d):       # soft lowest value: many points count, so the skin lies on and does not only touch with one point
    s=np.sort(d);return s[:max(6,len(s)//40)]
def res(x,full=False):
    V=H.skin(Q.P,Q.W,H.fk(pose(x)),G=G);D=[[Q.dense(V,m,3) for m in M[i]] for i in range(5)];J=lambda L:(np.concatenate([a[0] for a in L]),np.concatenate([a[1] for a in L]));r=[];g={}
    def near(A,B):
        d=Q.near(A,B);return np.where(np.abs(d)>.7,.7,d)
    A=[J(D[i]) for i in range(5)]
    for i in range(3):
        for k in(0,1,2):
            if k==0:B=D[i][0][0];n=len(B);
            s=st(near(D[i][k],A[i+1])).mean();g[f'{FN[i]}/{FN[i+1]} {k}']=s;r.append((2.2 if k else .6)*(s+.03) if s>-.03 else 3.5*(s+.03))
    pm=Q.dense(V,PM,3)
    for i in range(4):
        s=st(near(Q.dense(V,TA[i],3),pm)).mean();g[FN[i]+' tip to palm']=s;r.append((2.6 if s>-.05 else 2.5)*(s+.05))
    for i in(0,1):
        s=st(near(D[4][2],D[i][1])).mean();g['thumb to '+FN[i]]=s;r.append((4. if s>-.06 else 3)*(s+.06))
    for i in range(4):
        # the end of the finger lies against its own first bone, the back of the middle joint turns into the palm: no tunnel
        s=st(near(Q.dense(V,TA[i],3),D[i][0])).mean();g[FN[i]+' tip to own root']=s;r.append((1.6 if s>-.05 else 1.4)*(s+.05))
    s=st(near(Q.dense(V,WB,3),J([D[0][1],D[0][2]]))).mean();g['web to index']=s;r.append((2.4 if s>-.05 else 1.6)*(s+.05))
    s=st(near(D[4][0],J([D[0][1],D[0][2]]))).mean();g['thumb root to index']=s;r.append((3. if s>-.05 else 2.)*(s+.05))
    s=st(near(D[4][2],J([D[0][2],D[1][2],D[2][1],D[0][0]]))).mean();r.append(3*min(s+.05,0));s=st(near(D[4][1],J([D[0][1],D[0][2],D[0][0]]))).mean();g['thumb 2 to index']=s;r.append((1.5 if s>-.04 else 8)*(s+.04));s=st(near(D[4][2],D[0][1])).mean();r.append(.8*max(s,0))
    # the pad of the thumb looks at the fingers
    T=H.fk(pose(x));n=T['thumb_3'][0]@S.UP['thumb'][2];c=T['middle_2'][1]-T['thumb_3'][1];r.append(.35*(1+nz(c)@n));g['thumb pad faces the fingers']=-nz(c)@n
    r+=list(.06*(x-wish)/sc*3);return (np.array(r),g,V) if full else np.array(r)
def go(x):return least_squares(res,x,bounds=(lo,hi),diff_step=.0012,max_nfev=30)
if __name__=='__main__':
    from multiprocessing import Pool
    rg=np.random.default_rng(2);X=[np.clip(wish,lo+.1,hi-.1)]
    for _ in range(15):x=X[0].copy();x[18:]=rg.uniform(lo[18:]+.5,hi[18:]-.5)*.6+x[18:]*.4;X.append(x)
    with Pool(4) as p:R=p.map(go,X,1)
    b=min(R,key=lambda q:q.cost);print([round(q.cost,3) for q in R]);x=b.x;_,g,V=res(x,True);import void;print('empty space inside',void.void(V,pose(x),pic='void_fist.png'))
    for k,v in g.items():print('  %-26s %.2f'%(k,v))
    p={k:np.round(v,1).tolist() for k,v in pose(x).items()};print(p,'CONV',np.round(x[14:18],1).tolist());json.dump([p,np.round(x[14:18],1).tolist()],open('fist45.json','w'))
