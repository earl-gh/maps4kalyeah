from weights1 import *
import numpy as np
SF,SO=[*B1['keepS'],*B1['SF']],[tuple(t) for t in B1['sh']];Q0=pickle.load(open('q2.pkl','rb'));Sj=REST[IX['upperarm_r']][:3,3]
PS=['arm up','arm forward','aim','elbow 100','wrist turn 80']
def cross_two(X,A,B):
    T=np.r_[A,B];return cross_pairs(X,T)-cross_pairs(X,A)-cross_pairs(X,B)
RX=[skin(np.eye(1),np.eye(1),None) for _ in ()]
def m(F,W_,arm):
    T=tris(F);A=tris(arm);X0=skin(V,W_,Pose());k=(np.linalg.norm(V[T].mean(1)-Sj,axis=1)<14*cm)&(V[T][:,:,0].mean(1)<-.03);T_=T[k];e=np.unique(np.sort(np.r_[T_[:,[0,1]],T_[:,[1,2]],T_[:,[2,0]]],1),axis=0);l0=np.linalg.norm(X0[e[:,0]]-X0[e[:,1]],axis=1);out=[]
    A_=A[(V[A].mean(1)@du)<(E_@du)+2*cm]
    for n in PS:
        X=skin(V,W_,POSES[n](Pose()));l=np.linalg.norm(X[e[:,0]]-X[e[:,1]],axis=1);s=(np.maximum(l-l0*1.25,0)).sum()/cm;c=(np.maximum(l0*.6-l,0)).sum()/cm;out.append((s,c,np.percentile(l/l0,99),cross_pairs(X,T_),cross_two(X,T_,A_)))
    return np.array(out)
def smooth(it,rad,hold=.0):
    Q=Q0.copy();vs=np.unique(tris(SF));G=collections.defaultdict(set)
    for f in SF:
        for i in range(len(f)):a,b=f[i],f[(i+1)%len(f)];G[a].add(b);G[b].add(a)
    hemv=set(int(v) for t in B1['keepS'][-42:] for v in t)
    d=np.linalg.norm(V[vs]-Sj,axis=1)/cm;k=[(int(v),max(0,1-(x/rad)**4)) for v,x in zip(vs,d) if x<rad and V[v][0]<-.03 and v not in set(np.r_[B1['srows'][-1]].tolist())]
    fade={int(v):f for r,f in zip(B1['srows'],[1,1,.8,.5,.2,0]) for v in r};al=((V-Sj)@du)/cm
    hm=set(np.unique([v for f in B1['keepS'] for v in f if al[v]>8.5]).tolist());k=[(v,w*(0 if v in hm else fade.get(v,1))) for v,w in k]
    NB_={v:np.array(sorted(G[v])) for v,_ in k};NW={v:1/np.maximum(np.linalg.norm(V[NB_[v]]-V[v],axis=1),.05*cm) for v in NB_};NW={v:a/a.sum() for v,a in NW.items()}
    for _ in range(it):
        N=Q.copy()
        for v,w in k:N[v]=Q[v]*(1-.6*w)+.6*w*(Q[NB_[v]]*NW[v][:,None]).sum(0)
        Q=N
    o=np.argsort(-Q,1)[:,:4];w=np.take_along_axis(Q,o,1);w[w<.01]=0;w/=w.sum(1,keepdims=True);Z=np.zeros_like(Q);np.put_along_axis(Z,o,w,1);return Z
def job(a):
    n,F,Q,arm=a;return n,m(F,Q,arm)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    J=[('old',SO,W,FO),('new, weights carried over',SF,Q0,FN)]+[(f'new, smoothed {i} steps, {r} cm',SF,smooth(i,r),FN) for i in(4,10,20,40) for r in(10,12,14)]
    with X(4) as x:
        for n,r in x.map(job,J):print(f'{n:34s} overstretch cm {r[:,0].round(0)} squeeze {r[:,1].round(0)} worst stretch {r[:,2].round(1)} shirt cuts itself {r[:,3].astype(int)} arm cuts shirt {r[:,4].astype(int)}  sum {r[:,0].sum()+r[:,1].sum():.0f}')
    print(PS)
