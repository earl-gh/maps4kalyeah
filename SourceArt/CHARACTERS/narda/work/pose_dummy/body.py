# builds the gray dummy from the public domain MakeHuman base: kid.npz (points, faces, colors, bones, weights). Skin under clothes is removed.
import numpy as np,json,gzip
from scipy.spatial import cKDTree,ConvexHull
B='an/anny/data/mpfb2/';V=[];F=[];G=[];g=''
for l in open(B+'3dobjs/base.obj'):
    p=l.split()
    if not p:continue
    if p[0]=='v':V.append([float(x) for x in p[1:4]])
    elif p[0]=='g':g=p[1]
    elif p[0]=='f':F.append([int(x.split('/')[0])-1 for x in p[1:]]);G.append(g)
V=np.array(V);G=np.array(G)
def tgt(n,w):
    for l in gzip.open(B+'targets/macrodetails/'+n+'.target.gz','rt'):
        p=l.split()
        if len(p)==4 and p[0][0]!='#':V[int(p[0])]+=w*np.array([float(x) for x in p[1:]])
for s in('female','male'):tgt(f'asian-{s}-child',.5);tgt(f'universal-{s}-child-averagemuscle-averageweight',.5)
V=np.c_[V[:,0],-V[:,2],V[:,1]]*10                       # cm, z up, facing -y, own left is +x
body=G=='body';bv=np.unique(np.concatenate([F[i] for i in np.where(body)[0]]));V[:,2]-=V[bv,2].min();print('height cm',V[bv,2].max().round(1))
# bones
R=json.load(open(B+'rigs/standard/rig.game_engine.json'));cube={}
for f,k in zip(F,G):
    if k.startswith('joint'):cube.setdefault(k,set()).update(f)
def loc(e):
    s=e['strategy']
    if s=='CUBE':return V[list(cube[e['cube_name']])].mean(0)
    if s=='VERTEX':return V[e['vertex_index']]
    if s=='MEAN':return V[e['vertex_indices']].mean(0)
    raise SystemExit(s)
BN=list(R);H=np.array([loc(R[b]['head']) for b in BN]);T=np.array([loc(R[b]['tail']) for b in BN]);PA=[BN.index(R[b]['parent']) if R[b]['parent'] else -1 for b in BN];ix={b:i for i,b in enumerate(BN)}
Wj=json.load(open(B+'rigs/standard/weights.game_engine.json'))['weights'];W=np.zeros((len(V),len(BN)))
for b,l in Wj.items():
    for v,w in l:W[int(v),ix[b]]=w
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
print({b:H[ix[b]].round(1).tolist() for b in('pelvis','spine_01','spine_03','neck_01','head','upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','ball_l')})
def along(X,a,b):
    A,C=H[ix[a]],H[ix[b]];d=C-A;return (X-A)@d/(d@d)
grp=lambda *n:W[:,[ix[x] for x in n]].sum(1)
arm=np.maximum(along(V,'upperarm_l','lowerarm_l')*(V[:,0]>0),along(V,'upperarm_r','lowerarm_r')*(V[:,0]<0));armw=np.maximum.reduce([grp('upperarm_l','lowerarm_l','hand_l'),grp('upperarm_r','lowerarm_r','hand_r')])
fing=sum(W[:,ix[b]] for b in BN if any(k in b for k in('index','middle','ring','pinky','thumb')));armw=armw+fing
leg=np.maximum(along(V,'thigh_l','calf_l')*(V[:,0]>0),along(V,'thigh_r','calf_r')*(V[:,0]<0));waist=H[ix['spine_01'],2]+1.0;neck=H[ix['neck_01'],2]
def adj(Fs,n):
    import scipy.sparse as sp
    e=np.concatenate([np.c_[f,np.roll(f,-1)] for f in Fs]);e=np.r_[e,e[:,::-1]];A=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n));A.data[:]=1;return A,np.maximum(np.asarray(A.sum(1)).ravel(),1)
def normals(X,Fs):
    N=np.zeros_like(X)
    for f in Fs:
        p=X[f];n=np.cross(p[2]-p[0],p[-1]-p[1] if len(f)==4 else p[1]-p[0])*(1 if len(f)==4 else -1)
        for i in f:N[i]+=n
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
OV=[];OF=[];OC=[];OW=[];cnt=0
LG,DG=np.array([.36,.37,.38]),np.array([.075,.08,.085])
def add(X,Fs,col,w):
    global cnt
    u=np.unique(np.concatenate(Fs));m=np.full(len(X),-1);m[u]=np.arange(len(u))+cnt;OV.append(X[u]);OF.extend([[int(m[i]) for i in f] for f in Fs]);c=np.array(col,float);OC.append(np.tile(c,(len(u),1)) if c.ndim==1 else c[u]);OW.append(w[u]);cnt+=len(u)
BF=[F[i] for i in np.where(body)[0]];tight=[F[i] for i in np.where(G=='helper-tights')[0]]
# one smooth sealed shell for trunk, arms and legs: made from the body-suit layer, evened out, never from skin
A,d=adj(tight,len(V));u=np.unique(np.concatenate(tight));X=V.copy();trunk=np.clip(1.6-3.2*np.abs(np.maximum(leg,-.2)-.0)*(V[:,2]<waist),0,1);trunk=np.where((armw<.5)&(V[:,2]>H[ix['thigh_l'],2]-10),1.,.0)
for k in range(26):
    t=np.where(trunk[u]>.5,.5,.5 if k<3 else 0)[:,None];X[u]=(1-t)*X[u]+t*(A@X/d[:,None])[u]
N=normals(X,tight);X[u]+=N[u]*np.where(trunk[u]>.5,1.3,.15)[:,None]
for _ in range(2):X[u]=.6*X[u]+.4*(A@X/d[:,None])[u]
print('shell z',X[u][:,2].min().round(1),X[u][:,2].max().round(1),'arm reach',np.abs(X[u][:,0]).max().round(1))
W2=W.copy();W2[u]=.5*W[u]+.5*np.asarray(A@W)[u]/d[u,None]
# panels: dark rubber at the joints, light plates between
col=np.tile(LG,(len(V),1));shin=np.maximum(along(V,'calf_l','foot_l')*(V[:,0]>0),along(V,'calf_r','foot_r')*(V[:,0]<0));fore=np.maximum(along(V,'lowerarm_l','hand_l')*(V[:,0]>0),along(V,'lowerarm_r','hand_r')*(V[:,0]<0));isarm=armw>.5;isleg=(~isarm)&(V[:,2]<H[ix['thigh_l'],2]-2)
band=(isarm&(((arm>.90)&(fore<.10))|((fore>.90)&(fing<.1)&(fore<1.02))|((arm>.02)&(arm<.12))))|((~isarm)&(X[:,2]>waist-1.5)&(X[:,2]<waist+5))|(isleg&(((leg>.92)&(shin<.07))|((shin>.90)&(V[:,2]>4.5))))
col[band]=DG;add(X,tight,col,W2)
# hands from the hand shape, feet as smooth shoe-like blocks
Fh=[f for f in BF if (armw[f]>.5).all() and (fore[f]>.93).all()];Ah,dh=adj(Fh,len(V));uh=np.unique(np.concatenate(Fh));Xh=V.copy();Xh[uh]=.7*Xh[uh]+.3*(Ah@Xh/dh[:,None])[uh];ch=np.tile(LG,(len(V),1));ch[(fore<1.0)]=DG;add(Xh,Fh,ch,W)
footz=H[ix['foot_l'],2]+1.5;foot=(V[:,2]<footz)&~isarm
for s in 'lr':
    m=np.array([i for i in bv if foot[i] and (V[i,0]>0)==(s=='l')]);P=V[m];ax=H[ix['ball_'+s]]-H[ix['foot_'+s]];ax[2]=0;ax/=np.linalg.norm(ax);sd=np.array([-ax[1],ax[0],0]);t=P@ax;o=P@sd;n=22;K=16;X=[];lo,hi=t.min()-.4,t.max()+.4
    for q in np.linspace(0,1,n):
        tt=lo+(hi-lo)*(1-np.cos(np.pi*q))/2;b=np.abs(t-tt)<2.2;c=o[b].mean();r=(o[b].max()-o[b].min())/2+.3;h_=P[b,2].max()+.4;end=np.sqrt(max(1-(2*q-1)**14,0));r*=max(end,.05);h_=max(h_*(.45+.55*end),1.3)
        for j in range(K):
            an=2*np.pi*j/K;cx,sz=np.cos(an),np.sin(an);X.append(ax*tt+sd*(c+r*np.sign(cx)*abs(cx)**.6)+np.array([0,0,max(h_*(.5+.5*np.sign(sz)*abs(sz)**.75),0)]))
    X=np.array(X);Fs=[[a*K+j,a*K+(j+1)%K,(a+1)*K+(j+1)%K,(a+1)*K+j] for a in range(n-1) for j in range(K)]+[list(range(K))[::-1],list(range((n-1)*K,n*K))]
    w=np.zeros((len(X),len(BN)));k=(X-H[ix['ball_'+s]])@ax;v=np.clip((k+1.5)/3,0,1);w[:,ix['ball_'+s]]=v;w[:,ix['foot_'+s]]=1-v;add(X,Fs,np.where((np.abs(k)<1.0)[:,None],DG,LG),w)
# blank egg head with the real skull size, and a neck
hw=W[:,ix['head']]>.6;top=V[bv,2].max();hv=np.array([i for i in bv if hw[i] and V[i,2]>H[ix['head'],2]-9]);P=V[hv];wd=np.percentile(np.abs(P[:,0]),93);P=P[np.abs(P[:,0])<wd];c=np.array([0,(P[:,1].min()+P[:,1].max())/2+.3,(P[:,2].min()+top)/2+1.2]);nu,nv=28,20;dirs=np.array([[np.sin(b)*np.cos(a),np.sin(b)*np.sin(a),np.cos(b)] for b in np.linspace(.03,np.pi-.03,nv) for a in np.linspace(0,2*np.pi,nu,endpoint=False)]);Q=P-c;L=np.linalg.norm(Q,axis=1);cs=dirs@(Q/L[:,None]).T;wt=np.exp((cs-1)/.03);r=(wt*L).sum(1)/wt.sum(1)
R2=r.reshape(nv,nu)
for _ in range(3):p_=np.pad(R2,((1,1),(0,0)),'edge');R2=.4*R2+.15*(np.roll(R2,1,1)+np.roll(R2,-1,1)+p_[2:]+p_[:-2])
X=c+dirs*R2.ravel()[:,None]*1.03;Fs=[[a*nu+j,(a+1)*nu+j,(a+1)*nu+(j+1)%nu,a*nu+(j+1)%nu] for a in range(nv-1) for j in range(nu)]+[list(range(nu)),list(range((nv-1)*nu,nv*nu))[::-1]];w=np.zeros((len(X),len(BN)));w[:,ix['head']]=1;add(X,Fs,LG,w)
nk=[];K=18;zs=np.linspace(neck-6,c[2]-3,8)
for z in zs:
    q=(z-zs[0])/(zs[-1]-zs[0]);cy=H[ix['neck_01'],1]*(1-q)+(H[ix['head'],1]+1.8)*q+1.0;nk+=[[np.cos(a)*(4.7-.5*q),cy+np.sin(a)*(4.9-.5*q),z] for a in np.linspace(0,2*np.pi,K,endpoint=False)]
X=np.array(nk);w=np.zeros((len(X),len(BN)));q=np.repeat(np.linspace(0,1,8),K);hh=np.clip((q-.55)/.4,0,1);sp_=np.clip(.35-q,0,.35)/.35;w[:,ix['head']]=hh;w[:,ix['spine_03']]=sp_;w[:,ix['neck_01']]=1-hh-sp_;add(X,[[a*K+j,a*K+(j+1)%K,(a+1)*K+(j+1)%K,(a+1)*K+j] for a in range(7) for j in range(K)],DG,w)
OV=np.concatenate(OV);OC=np.concatenate(OC);OW=np.concatenate(OW)
np.savez('kid.npz',V=OV,C=OC,W=OW,H=H,T=T,PA=PA,names=np.array(BN),F=np.array([f if len(f)==4 else f+[-1] for f in OF if len(f)<=4]),FC=np.array([OC[f].mean(0) if 0 else (DG if np.mean([OC[i][0]<.2 for i in f])>.5 else LG) for f in OF if len(f)<=4]+[LG]*sum(len(f)>4 for f in OF)),caps=np.array([f+[-1]*(28-len(f)) for f in OF if len(f)>4]));print('points',len(OV),'faces',len(OF))
