# from plain scan shape to a stylised action dummy: smoother mesh, longer limbs, bigger hands and feet, clear muscle and bone shapes. kid_scan.npz -> kid.npz
import numpy as np,scipy.sparse as sp
K=np.load('kid_scan.npz');V,W,H,PA=K['V'],K['W'],K['H'],K['PA'];BN=[str(x) for x in K['names']];ix={b:i for i,b in enumerate(BN)}
F=[[int(i) for i in f if i>=0] for f in K['F']]+[[int(i) for i in f if i>=0] for f in K['caps']]
# one round of Catmull-Clark, as a matrix, so points and weights move the same way
n=len(V);E={};EF={}
for k,f in enumerate(F):
    for a,b in zip(f,f[1:]+f[:1]):
        e=(min(a,b),max(a,b));E.setdefault(e,len(E));EF.setdefault(e,[]).append(k)
m=len(F);ne=len(E);r,c,v=[],[],[]
def put(i,j,x):r.append(i);c.append(j);v.append(x)
FP=sp.csr_matrix((np.concatenate([[1/len(f)]*len(f) for f in F]),(np.repeat(range(m),[len(f) for f in F]),np.concatenate(F))),(m,n))
ei=np.array(list(E));bd=np.array([len(EF[e])!=2 for e in E]);A=sp.csr_matrix((np.full(2*ne,.5),(np.r_[range(ne),range(ne)],np.r_[ei[:,0],ei[:,1]])),(ne,n))
ff=sp.lil_matrix((ne,m))
for k,e in enumerate(E):
    if not bd[k]:
        for q in EF[e]:ff[k,q]=.25
sc=sp.diags(np.where(bd,1,.5));EP=sc@A+ff.tocsr()@FP
nf=np.zeros(n);ed=np.zeros(n);isb=np.zeros(n,bool)
for f in F:nf[f]+=1
for k,(a,b) in enumerate(ei):
    ed[a]+=1;ed[b]+=1
    if bd[k]:isb[a]=isb[b]=True
VF=sp.csr_matrix((np.ones(sum(map(len,F))),(np.concatenate(F),np.repeat(range(m),[len(f) for f in F]))),(n,m));VE=sp.csr_matrix((np.ones(2*ne),(np.r_[ei[:,0],ei[:,1]],np.r_[range(ne),range(ne)])),(n,ne));VB=VE@sp.diags(bd.astype(float))
inn=sp.diags(np.where(isb,0,1/np.maximum(nf,1)**2))@(VF@FP)+sp.diags(np.where(isb,0,2/np.maximum(ed*nf,1)))@(VE@A)+sp.diags(np.where(isb,0,(nf-3)/np.maximum(nf,1)));bo=sp.diags(np.where(isb,.25,0))@(VB@A)+sp.diags(np.where(isb,.5,0))
M=sp.vstack([inn+bo,EP,FP]).tocsr();X=M@V;W2=M@W;W2/=W2.sum(1,keepdims=True);Q=[]
for k,f in enumerate(F):
    for i in range(len(f)):
        a,b,z=f[i],f[(i+1)%len(f)],f[i-1];Q.append([a,n+E[(min(a,b),max(a,b))],n+ne+k,n+E[(min(a,z),max(a,z))]])
Q=np.array(Q);h=lambda b:H[ix[b]];V=X;W=W2
# muscle and bone shapes in the resting pose
def seg(a,b):d=h(b)-h(a);L=np.linalg.norm(d);d=d/L;t=(V-h(a))@d/L;o=V-h(a)-np.outer((V-h(a))@d,d);return t,o,d
bump=lambda t,c,w:np.exp(-((t-c)/w)**2);D=np.zeros_like(V)
for q in 'lr':
    wu,wf,wt,wc=W[:,ix['upperarm_'+q]],W[:,ix['lowerarm_'+q]],W[:,ix['thigh_'+q]],W[:,ix['calf_'+q]];fd=h('hand_'+q)-h('lowerarm_'+q)
    t,o,d=seg('upperarm_'+q,'lowerarm_'+q);s=.16*bump(t,.16,.18)+.10*bump(t,.55,.2)-.10*bump(t,.36,.08)-.06*bump(t,.88,.10);D+=o*(wu*s)[:,None]
    t,o,d=seg('lowerarm_'+q,'hand_'+q);D+=o*(wf*(.20*bump(t,.24,.2)-.10*bump(t,.85,.25)))[:,None]
    bk=-(fd-d*0);t2,o2,d2=seg('upperarm_'+q,'lowerarm_'+q);bk=-(fd-d2*(fd@d2));bk/=np.linalg.norm(bk);D+=np.outer(np.clip((V-h('lowerarm_'+q))@bk,0,None)*bump(t2,1.0,.10)*(wu+wf)*.35,bk)       # elbow point
    t,o,d=seg('thigh_'+q,'calf_'+q);fw=np.array([0,-1.,0]);D+=o*(wt*(-.07*bump(t,.86,.14)))[:,None]+np.outer(wt*np.clip(o@fw,0,None)*.10*bump(t,.5,.25),fw)
    t,o,d=seg('calf_'+q,'foot_'+q);D+=np.outer(wc*np.clip(-o@fw,0,None)*.30*bump(t,.26,.2),-fw)+o*(wc*(.05*bump(t,.28,.2)-.12*bump(t,.82,.2)))[:,None]
    t,o,d=seg('thigh_'+q,'calf_'+q);D+=np.outer(np.clip((V-h('calf_'+q))@fw,0,None)*bump(t,1.,.10)*(wt+wc)*.16,fw)                                                            # kneecap
V=V+D
# proportions: length and thickness of each part (kid stays a kid: head big, hips and chest plain)
LEN=dict(thigh=1.10,calf=1.13,upperarm=1.05,lowerarm=1.08,neck=.96,spine=.97,clavicle=1.08);HAND,FOOT,HEAD=1.26,1.17,1.22
def par(b):
    k=b.split('_')[0];return k
NH=H.copy();SM=[]
FNG=('hand','index','middle','ring','pinky','thumb')
dep=lambda i:0 if PA[i]<0 else 1+dep(PA[i])
SM=[None]*len(BN)
for i in sorted(range(len(BN)),key=dep):
    b=BN[i];k=par(b);p=PA[i]
    if p<0:NH[i]=H[i]
    else:
        pk=par(BN[p]);NH[i]=NH[p]+(H[i]-H[p])*(HAND if pk in FNG else FOOT if pk in('foot','ball') else LEN.get(pk,1))
    if k in FNG:S=np.eye(3)*HAND
    elif k in('foot','ball'):S=np.eye(3)*FOOT
    elif k=='head':S=np.eye(3)*HEAD
    elif k in LEN and any(PA[j]==i for j in range(len(BN))):
        ch=[j for j in range(len(BN)) if PA[j]==i][0];d=H[ch]-H[i];d/=np.linalg.norm(d);S=np.eye(3)*(.98 if k!='neck' else .88)+np.outer(d,d)*(LEN[k]-(.98 if k!='neck' else .88))
    else:S=np.eye(3)
    SM[i]=S
Y=np.zeros_like(V)
for i in range(len(BN)):
    w=W[:,i:i+1]
    if w.max()>0:Y+=w*((V-H[i])@SM[i].T+NH[i])
z=Y[:,2].min();Y[:,2]-=z;NH[:,2]-=z;NH[ix['Root']]=0;V0,V,H=V,Y,NH
# colours: light plates, dark joints, clean edges; a thin line on the head shows where it looks
def fld(a,b):d=h(b)-h(a);return (V-h(a))@d/(d@d)
LG,DG,AC=[.36,.37,.38],[.06,.065,.07],[.80,.36,.05];col=np.tile(LG,(len(Q),1)).astype(float);c=lambda f:f[Q].mean(1);wq=lambda *n:c(W[:,[ix[x] for x in n]].sum(1))
for q in 'lr':
    ua,la,th,ca=c(fld('upperarm_'+q,'lowerarm_'+q)),c(fld('lowerarm_'+q,'hand_'+q)),c(fld('thigh_'+q,'calf_'+q)),c(fld('calf_'+q,'foot_'+q));A_=wq('upperarm_'+q,'lowerarm_'+q);L_=wq('thigh_'+q,'calf_'+q)
    col[(A_>.5)&(ua>.90)&(la<.10)]=DG;col[(wq('lowerarm_'+q,'hand_'+q)>.5)&(la>.92)&(la<1.03)]=DG;col[(L_>.5)&(th>.93)&(ca<.07)]=DG;col[(wq('calf_'+q,'foot_'+q)>.5)&(ca>.90)&(c(V[:,2])>8)]=DG
sz=c(V[:,2]);tr=wq('pelvis','spine_01','spine_02','spine_03')>.5;col[tr&(sz>h('spine_01')[2]-1)&(sz<h('spine_01')[2]+5)]=DG
col[wq('neck_01')>.5]=DG
hd=wq('head')>.9;hc=V[W[:,ix['head']]>.9];cx=c(V[:,0]);cy=c(V[:,1]);mid=(hc[:,1].min()+hc[:,1].max())/2;top=hc[:,2].max();bot=hc[:,2].min();ez=bot+(top-bot)*.50;col[hd&(cy<mid-2)&(np.abs(sz-ez)<1.1)&(np.abs(cx)<6.2)]=AC
np.savez('kid.npz',V=V,C=np.tile(LG,(len(V),1)),W=W,H=H,T=K['T'],PA=PA,names=K['names'],F=Q,FC=col,caps=np.zeros((0,4),int));hh=top-bot;print('points',len(V),'height',V[:,2].max().round(1),'heads tall',(V[:,2].max()/hh).round(2),'leg share',(h('thigh_l')[2]/V[:,2].max()).round(2))
