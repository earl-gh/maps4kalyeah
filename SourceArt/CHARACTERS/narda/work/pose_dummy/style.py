# from plain scan shape to a stylised action dummy: smoother mesh, longer limbs, bigger hands and feet, clear muscle and bone shapes. kid_scan.npz -> kid.npz
import numpy as np,scipy.sparse as sp
K=np.load('kid_scan.npz');V,W,H,PA=K['V'],K['W'],K['H'],K['PA'];K_T,K_N=K['T'],K['names'];BN=[str(x) for x in K['names']];ix={b:i for i,b in enumerate(BN)}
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
# hands built bone by bone: three segments for each finger with round joints, a real palm, a thumb that can oppose
nz=lambda v:np.asarray(v,float)/np.linalg.norm(v)
hw=sum(W[:,ix[b]] for b in BN if b.split('_')[0] in FNG);keep=~(hw[Q]>.5).all(1);PV,PQ,PW,PG=[V],[Q[keep]],[W],[np.zeros(len(V))];cnt=len(V)
def addm(X,Fs,bones,g):
    global cnt
    w=np.zeros((len(X),len(BN)))
    for b,v in bones.items():w[:,ix[b]]=v
    PV.append(np.array(X));PQ.append(np.array(Fs)+cnt);PW.append(w);PG.append(np.full(len(X),g) if np.isscalar(g) else g);cnt+=len(X)
def loft(rings):
    n=len(rings[0]);m=len(rings);return np.concatenate(rings),[[a*n+j,a*n+(j+1)%n,(a+1)*n+(j+1)%n,(a+1)*n+j] for a in range(m-1) for j in range(n)]
def capsule(p0,p1,r0,r1,up,flat=.9,K=14):
    d=nz(p1-p0);u=nz(up-d*(up@d));v=np.cross(d,u);L=np.linalg.norm(p1-p0);rg=[]
    for t in np.linspace(-1,1,17):
        if t<-.4:x=(t+.4)/.6;c,r=r0*x,r0*np.sqrt(max(1-x*x,.0004))
        elif t>.4:x=(t-.4)/.6;c,r=L+r1*x,r1*np.sqrt(max(1-x*x,.0004))
        else:x=(t+.4)/.8;c=L*x;r=r0+(r1-r0)*x-.045*np.sin(np.pi*x)
        rg.append([p0+d*c+(u*np.sin(an)*flat+v*np.cos(an))*r for an in np.linspace(0,2*np.pi,K,endpoint=False)])
    return loft(rg)
def ball(c,ax,r,K=16):
    rg=[[c+ax[2]*np.cos(b)*r[2]+(ax[0]*np.cos(an)*r[0]+ax[1]*np.sin(an)*r[1])*np.sin(b) for an in np.linspace(0,2*np.pi,K,endpoint=False)] for b in np.linspace(.02,np.pi-.02,12)];return loft(rg)
for q in 'lr':
    s=1 if q=='l' else -1;w0=h('hand_'+q);fa=nz(w0-h('lowerarm_'+q));g=nz(nz(h('middle_01_'+q)-w0)*.5+fa*.5);k=h('index_01_'+q)-h('pinky_01_'+q);k=nz(k-g*(k@g));pn=-nz(np.cross(k,g))*s
    at=lambda f,l,p:w0+g*f+k*l+pn*p
    SP=dict(index=(7.5,2.35,.05,(3.5,2.2,1.55),.74,5),middle=(7.9,.80,-.12,(3.9,2.5,1.65),.77,1),ring=(7.5,-.75,.0,(3.6,2.35,1.6),.73,-3),pinky=(6.7,-2.2,.28,(2.8,1.7,1.4),.63,-8))
    # palm: rings from the wrist to the knuckles, wider and flatter toward the front, heel pads on the palm side
    rg=[];K=24
    for t in np.linspace(0,1,13):
        hwid=np.interp(t,[0,.25,.6,.9,1],[1.95,2.45,2.95,3.05,2.75]);th=np.interp(t,[0,.3,.7,.92,1],[1.5,1.55,1.25,.98,.55]);R_=[]
        for an in np.linspace(0,2*np.pi,K,endpoint=False):
            c,z=np.cos(an),np.sin(an);l=hwid*np.sign(c)*abs(c)**.75;p=th*np.sign(z)*abs(z)**.85;tip=np.interp(l,[-3,-.7,.8,2.6],[6.6,7.55,7.9,7.5]);p+=(-.12*(1-(l/3.1)**2)*t+(.35*np.exp(-((l-1.5)/1.1)**2)+.25*np.exp(-((l+1.6)/1.0)**2))*np.exp(-((t-.33)/.25)**2)*(z>0));R_.append(at(-.5+t*(tip+.45),l,p))
        rg.append(R_)
    rg.append([sum(rg[-1])/K+(x-sum(rg[-1])/K)*.05+g*.25 for x in rg[-1]]);X,Fs=loft(rg);addm(X,Fs,{'hand_'+q:1},0.)
    X,Fs=ball(w0-g*.3,(k,pn,g),(1.85,1.45,1.5));addm(X,Fs,{'hand_'+q:.5,'lowerarm_'+q:.5},1.)
    for fn,(f,l,p,ln,r,fan) in SP.items():
        d=nz(g*np.cos(np.radians(fan))+k*np.sin(np.radians(fan)));p0=at(f,l,p);r_=[r*1.04,r*.96,r*.88,r*.74]
        for i in range(3):
            p1=p0+d*ln[i];b=f'{fn}_0{i+1}_{q}';NH[ix[b]]=p0;X,Fs=capsule(p0,p1,r_[i],r_[i+1],-pn);addm(X,Fs,{b:1},0.)
            X,Fs=ball(p0,(k,pn,g),(r_[i]*1.05,r_[i]*1.06,r_[i]*1.02),12);par_=f'{fn}_0{i}_{q}' if i else 'hand_'+q;addm(X,Fs,{b:.5,par_:.5},.55);p0=p1
    d=nz(g*.70+k*.62+pn*.36);p0=at(1.5,1.75,.55);ln=(3.3,2.5,1.75);r_=[1.12,.92,.86,.72]
    for i in range(3):
        if i==1:d=nz(d+g*.22-k*.10)
        p1=p0+d*ln[i];b=f'thumb_0{i+1}_{q}';NH[ix[b]]=p0;X,Fs=capsule(p0,p1,r_[i],r_[i+1],-pn);addm(X,Fs,{b:1},0.)
        if i:X,Fs=ball(p0,(k,pn,g),(r_[i]*1.05,)*3,12);addm(X,Fs,{b:.5,f'thumb_0{i}_{q}':.5},.55)
        p0=p1
    X,Fs=ball(at(2.4,1.7,.75),(k,pn,g),(1.35,.95,2.1));addm(X,Fs,{'hand_'+q:.6,f'thumb_01_{q}':.4},0.)
V=np.concatenate(PV);Q=np.concatenate(PQ);W=np.concatenate(PW);GJ=np.concatenate(PG);H=NH
use=np.unique(Q);mp=np.full(len(V),-1);mp[use]=np.arange(len(use));V,W,GJ,Q=V[use],W[use],GJ[use],mp[Q]
# colours: light plates, dark joints with soft clean edges. No face.
LG,DG=np.array([.36,.37,.38]),np.array([.06,.065,.07]);D_=GJ.copy()
def fld(a,b):d=h(b)-h(a);return (V-h(a))@d/(d@d),np.linalg.norm(d)
sm=lambda x:np.clip(x/.9+.5,0,1);wv_=lambda *n:W[:,[ix[x] for x in n]].sum(1)>.5
def band(m,lo,hi):D_[m]=np.maximum(D_[m],np.minimum(sm(lo),sm(hi))[m])        # lo, hi: cm inside the band edges
for q in 'lr':
    ua,Lu=fld('upperarm_'+q,'lowerarm_'+q);la,Ll=fld('lowerarm_'+q,'hand_'+q);tu,Lt=fld('thigh_'+q,'calf_'+q);ca,Lc=fld('calf_'+q,'foot_'+q);nh=hw_=sum(W[:,ix[b]] for b in BN if b.split('_')[0] in FNG)<.5
    band(wv_('upperarm_'+q,'lowerarm_'+q),(ua-1)*Lu+2.0,2.0-la*Ll);band(wv_('thigh_'+q,'calf_'+q),(tu-1)*Lt+2.6,2.6-ca*Lc);band(wv_('calf_'+q,'foot_'+q)&(V[:,2]>7),(ca-.92)*Lc,(1.1-ca)*Lc)
z0=h('spine_01')[2];band(wv_('pelvis','spine_01','spine_02','spine_03'),V[:,2]-z0+.5,z0+4.5-V[:,2]);D_[wv_('neck_01')]=1
C=LG+(DG-LG)*D_[:,None]
np.savez('kid.npz',V=V,C=C,W=W,H=H,T=K_T,PA=PA,names=K_N,F=Q,caps=np.zeros((0,4),int));print('points',len(V),'height',V[:,2].max().round(1))
