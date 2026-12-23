# joint test on whole closed volume, so no slice or reach has to be chosen
from armposes import *
import collections
cm=1/130;MB=lambda p:p.W@RINV
import functools
@functools.lru_cache(None)
def bent(deg,q):return elbow(Pose(),deg,q)
@functools.lru_cache(None)
def rest_():return Pose()
def skin(V,W,p):A=np.tensordot(W,MB(p),1);return (A[:,:3,:3]@V[:,:,None])[...,0]+A[:,:3,3]
def tris(F):return np.array([(f[0],f[k],f[k+1]) for f in F for k in range(1,len(f)-1)])
def cap(F):
    c=collections.Counter();d={}
    for f in F:
        for i in range(len(f)):a,b=f[i],f[(i+1)%len(f)];c[frozenset((a,b))]+=1;d[frozenset((a,b))]=(b,a)
    return [d[e] for e,n in c.items() if n==1]
def volume(X,T,B):
    c=X[[a for a,_ in B]].mean(0);v=lambda a,b,d:np.einsum('ij,ij->i',a-c,np.cross(b-c,d-c)).sum()/6
    return v(X[T[:,0]],X[T[:,1]],X[T[:,2]])
def cross_pairs(X,T):
    """triangles that cut through each other"""
    A=X[T];lo,hi=A.min(1),A.max(1);n=0
    I,J=np.where((lo[:,None]<=hi[None]).all(2)&(lo[None]<=hi[:,None]).all(2));k=I<J;I,J=I[k],J[k];sh=(T[I][:,:,None]==T[J][:,None,:]).any((1,2));I,J=I[~sh],J[~sh];hit=np.zeros(len(I),bool)
    for a,b in((I,J),(J,I)):
        for e in range(3):
            o=A[a][:,e];d=A[a][:,(e+1)%3]-o;v=A[b];e1,e2=v[:,1]-v[:,0],v[:,2]-v[:,0];p=np.cross(d,e2);det=(e1*p).sum(1);det=np.where(abs(det)<1e-16,1e-16,det);t=o-v[:,0];u=(t*p).sum(1)/det;q=np.cross(t,e1);w=(d*q).sum(1)/det;s=(e2*q).sum(1)/det;hit|=(u>0)&(w>0)&(u+w<1)&(s>0)&(s<1)
    return int(hit.sum())
def exitd(o,d,A):
    '''how far the skin is from the elbow bone, straight out through the elbow point'''
    e1=A[:,1]-A[:,0];e2=A[:,2]-A[:,0];p=np.cross(d,e2);det=(e1*p).sum(1);det=np.where(abs(det)<1e-15,1e-15,det);t=o-A[:,0];u=(t*p).sum(1)/det;q=np.cross(t,e1);v=(q@d)/det;h=(e2*q).sum(1)/det;m=(u>=0)&(v>=0)&(u+v<=1)&(h>0)&(h<9*cm);return h[m].max() if m.any() else np.nan
def joint(V,F,W,deg,q='r',near=10.):
    T=tris(F);B=cap(F);p0=rest_();p1=bent(deg,q);X0,X1=skin(V,W,p0),skin(V,W,p1);P=p0.pos('lowerarm_'+q);d1=P-p0.pos('upperarm_'+q);d1/=np.linalg.norm(d1);d2=p0.pos('hand_'+q)-P;d2/=np.linalg.norm(d2);e2=p1.pos('hand_'+q)-P;e2/=np.linalg.norm(e2)
    v0,v1=volume(X0,T,B),volume(X1,T,B);use=np.unique(T);c=np.linalg.norm(X0-P,axis=1)<near*cm;c&=np.isin(np.arange(len(V)),use)
    o0=(d1-d2);bk=p0.R('upperarm_'+q)@REST[IX['upperarm_'+q]][:3,:3].T@np.array(POLE['upperarm_'+q]);bk-=d1*(bk@d1);bk/=np.linalg.norm(bk);o1=d1-e2;o1/=np.linalg.norm(o1)
    r0,r1=exitd(P,bk,X0[T]),exitd(P,o1,X1[T]);unit=np.pi*(3.1*cm)**2*6.2*cm
    N=lambda X:(lambda n:n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-15))(np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]));ar=lambda X:np.linalg.norm(np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]),axis=1)
    k=c[T].all(1);E=collections.defaultdict(list)
    for i in np.where(k)[0]:
        for a in range(3):E[frozenset((T[i][a],T[i][(a+1)%3]))].append(i)
    pr=np.array([x for x in E.values() if len(x)==2]);n1=N(X1);ang=np.degrees(np.arccos(np.clip((n1[pr[:,0]]*n1[pr[:,1]]).sum(1),-1,1)));out=((X1[T[pr[:,0]]].mean(1)-P)@o1)>0
    return dict(volume=(v1-v0)/unit*100,tip=r1/r0*100,sharp=float(np.percentile(ang[out],97)),top=float(np.sort(ang[(((X1[T[pr[:,0]]].mean(1)-P)@o1)>2.2*cm)])[-3:].mean()),crush=float((ar(X1)[k]/ar(X0)[k]).min()*100),cuts=cross_pairs(X1,T[k]))
