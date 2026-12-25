# the hair behind the band, new: long locks that run from the band over the crown and down the back. Broad ones close the shape, narrower ones lie on them, thin ones break the outline
import numpy as np
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
sm=lambda t:(lambda c:c*c*(3-2*c))(np.clip(t,0,1))
CN=np.array([0,.4,136.]);RD=np.array([12.7,12.9,13.7])
bandy=lambda z:np.interp(z,[130,134,138,142,146,149.5],[3.2,2.6,1.6,.2,-1.2,-2.2])-.9      # back edge of the band
def onskull(d,o=0):d=nz(np.asarray(d,float));return CN+d*(RD+o)
def start(ph):
    # where the arc of the band has this angle from the top
    p=np.array([np.sin(ph),0,np.cos(ph)])
    for _ in range(12):q=onskull(p);p=np.array([np.sin(ph),(bandy(q[2])-CN[1])/RD[1],np.cos(ph)]);p[[0,2]]*=np.sqrt(max(1-p[1]**2,.05))
    return nz(p)
def slerp(a,b,t):w=np.arccos(np.clip(a@b,-1,1));return (np.sin((1-t)*w)[:,None]*a+np.sin(t*w)[:,None]*b)/np.sin(w)
def spline(P,n):
    P=np.array(P);k=np.r_[0,np.cumsum(np.sqrt(np.linalg.norm(np.diff(P,axis=0),axis=1)))];from scipy.interpolate import CubicSpline;f=CubicSpline(k,P,bc_type='natural');q=f(np.linspace(0,k[-1],400));s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];return np.array([np.interp(np.linspace(0,s[-1],n),s,q[:,i]) for i in range(3)]).T
def guide(ph,al,ztip,lift,wave,seed,sdf,n=40,curl=1.):
    """ph angle on the band, al angle round the back (0 the middle), lift over the skull"""
    r=np.random.default_rng(seed);a=start(ph);b=nz(np.array([np.sin(al)*1.,np.cos(al)*1.,-.30]));S=onskull(slerp(a,b,np.linspace(0,1,9)),0);o_=nz(S-CN);S+=o_*(lift*sm(np.linspace(0,1,9)/.4)-2.3*(1-sm(np.linspace(0,1,9)/.20))+.5*np.sin(np.linspace(0,np.pi,9)))[:,None]
    aq=lambda z:al*np.interp(z,[98,108,116,126],[.60,.66,.80,1.]);E=lambda z,k:np.array([np.sin(aq(z))*(13.2+k),1.4+np.cos(aq(z))*(12.4+k),z])
    P=list(S)+[E(122,lift*.8+.2),E(113,lift*.8+.9),E((113+ztip)/2,lift+1.0),E(ztip,lift+.4+r.uniform(-.3,.9))];G=spline(P,n);t=np.linspace(0,1,n);out=nz(np.stack([np.full(n,np.sin(al)),np.full(n,np.cos(al)),np.zeros(n)],1));sd=np.stack([out[:,1],-out[:,0],0*t],1)
    k=sm((t-.38)/.45);p0=al*1.6+r.uniform(-.7,.7);G+=sd*(wave*1.45*k*np.sin(t*13+p0))[:,None]+out*(wave*.95*k*np.cos(t*13+p0+.6))[:,None]
    c=sm((t-.80)/.2)**1.5;G+=out*(1.15*curl*c)[:,None]+sd*(r.choice([-1,1])*.4*curl*c)[:,None]+np.array([0,0,1.])*(.5*curl*c)[:,None]      # the ends turn out a little and together, they do not fray
    # never into the shirt
    for _ in range(12):
        d,nn=sdf(G);w=np.clip(1.5-d,0,3)*sm((121-G[:,2])/6);G+=out*(w*.6)[:,None];G[1:-1]=.6*G[1:-1]+.2*(G[2:]+G[:-2]) if w.max()>.05 else G[1:-1]
    for _ in range(3):G[1:-1]=.5*G[1:-1]+.25*(G[2:]+G[:-2])
    return G,out
def ribbon(G,out,wid,dep,m,seed):
    # C-shaped cross section, the ridge faces out, both borders turn in. wid(t) half width, ends in a point
    n=len(G);t=np.linspace(0,1,n);T=nz(np.gradient(G,axis=0));q=nz(G-CN);k=sm((128-G[:,2])/14)[:,None];N=nz(q*(1-k)+out*k);N=nz(N-T*(N*T).sum(1)[:,None]);X=np.cross(N,T)
    for _ in range(4):N[1:-1]=nz(.5*N[1:-1]+.25*(N[2:]+N[:-2]))
    N=nz(N-T*(N*T).sum(1)[:,None]);X=np.cross(N,T);r=np.random.default_rng(seed+99);tw=np.radians(r.uniform(-9,9))*sm((t-.4)/.6);N,X=N*np.cos(tw)[:,None]+X*np.sin(tw)[:,None],X*np.cos(tw)[:,None]-N*np.sin(tw)[:,None]
    u=np.linspace(-1,1,m);w=wid(t);V=[];P=[]
    for i in range(n):
        prof=np.cos(u*np.pi*.62);V.append(G[i]+np.outer(u*w[i],X[i])+np.outer((prof-.35)*min(dep,w[i]*.75)*(.12+.88*sm((t[i]-.05)/.22)),N[i]));P.append(np.c_[u,np.full(m,t[i])])
    V=np.concatenate(V);F=[[i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j] for i in range(n-1) for j in range(m-1)];f=np.array(F[len(F)//2]);nn=np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])
    if nn@N[n//2]<0:F=[x[::-1] for x in F]
    return V,F,np.concatenate(P),np.repeat(np.arange(n),m)
def under_band(V,BV,BF,lk):
    # the band holds the hair: roots lie under it, and the hair rises slowly behind it
    from mats import borders
    from scipy.spatial import cKDTree
    E=borders(BV,BF);p=np.concatenate([BV[a]+(BV[b]-BV[a])*np.linspace(0,1,12,False)[:,None] for a,b in E]);c=BV.mean(0);ph=lambda q:np.arctan2(q[:,0],q[:,2]-136)
    # back edge: for each angle over the head the border point that lies furthest back
    A=np.linspace(-2.2,2.2,90);bk=[]
    for a in A:
        k=np.abs(ph(p)-a)<.07;bk.append(p[k][p[k][:,1].argmax()] if k.any() else [np.nan]*3)
    bk=np.array(bk);g=np.isfinite(bk[:,0]);A,bk=A[g],bk[g];a=np.clip(ph(V),A[0],A[-1]);e=np.stack([np.interp(a,A,bk[:,i]) for i in range(3)],1);r=np.linalg.norm(V-CN,axis=1);re=np.linalg.norm(e-CN,axis=1);d=V[:,1]-e[:,1];lim=re-.32+np.clip(d,-3,9)*np.where(d>0,.62,.05)
    lim=lim+np.where(lk==0,-.45,((lk*7)%11)/11*.42-.14)      # each lock in its own thin layer, never two on one surface
    k=(V[:,2]>118)&(d<6);n=np.where(k&(r>lim),lim/r,1.);n=1-(1-n)*sm((V[:,2]-119)/15);print('locks held under the band, points',int((n<1).sum()));return CN+(V-CN)*n[:,None]
def build(sdf,seed=4,band=None):
    r=np.random.default_rng(seed);out=dict(V=[],F=[],par=[],lock=[],gc=[]);of=0;nl=0
    def put(G,o,wid,dep,m,s):
        nonlocal of,nl
        V,F,P,g=ribbon(G,o,wid,dep,m,s);out['V'].append(V);out['F']+=[[a+of for a in f] for f in F];out['par'].append(P);out['lock']+=[nl]*len(F);out['gc'].append(G[g]);of+=len(V);nl+=1
    A=np.radians
    # closed layer under everything, so that no skin and no gap shows
    K=17;gs=[guide(A(-84+168*i/(K-1)),A(-86+172*i/(K-1)),112,-.95,0,1,sdf,18,0)[0] for i in range(K)];V=np.array(gs).transpose(1,0,2).reshape(-1,3);F=[[i*K+j,i*K+j+1,(i+1)*K+j+1,(i+1)*K+j] for i in range(17) for j in range(K-1)];f=F[8*(K-1)+8];nn=np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])
    if nn@(V[f[0]]-CN)<0:F=[x[::-1] for x in F]
    out['V'].append(V);out['F']+=F;out['par'].append(np.c_[np.tile(np.linspace(-1,1,K)*6,18),np.repeat(np.linspace(0,1,18),K)*.85]);out['lock']+=[0]*len(F);out['gc'].append(V);of=len(V);nl=1
    # broad locks
    n1=12
    for i in range(n1):
        x=-1+2*i/(n1-1);x+=r.uniform(-.02,.02);W=r.uniform(3.1,3.7);G,o=guide(A(84*x),A(86*x),r.uniform(98.5,103)+3.5*abs(x)**3,.10+.22*(i%2),r.uniform(.5,.9),int(r.integers(1e6)),sdf,30)
        put(G,o,lambda t,W=W:W*(.60+.40*sm(t/.35))*(1-np.clip((t-.62)/.38,0,1)**1.9*.985),.95,9,i)
    # narrower locks on top, they rise out of the broad ones behind the band
    n2=13
    for i in range(n2):
        x=-1+2*(i+.5)/n2+r.uniform(-.05,.05);W=r.uniform(1.5,2.3);G,o=guide(A(84*x),A(88*x+r.uniform(-6,6)),r.uniform(97,105)+4*abs(x)**3,.75+r.uniform(0,.4),r.uniform(.8,1.3),int(r.integers(1e6)),sdf,28);t=np.linspace(0,1,28);G-=nz(G-CN)*(1.5*(1-sm(t/r.uniform(.22,.45))))[:,None]
        put(G,o,lambda t,W=W:W*(.45+.55*sm(t/.4))*(1-np.clip((t-.6)/.4,0,1)**1.8*.985),.8,7,50+i)
    n3=8
    for i in range(n3):
        x=-1+2*(i+.5)/n3+r.uniform(-.07,.07);W=r.uniform(.85,1.25);G,o=guide(A(82*x),A(90*x+r.uniform(-8,8)),r.uniform(100,109),1.2+r.uniform(0,.7),r.uniform(1.,1.7),int(r.integers(1e6)),sdf,24,1.1);t=np.linspace(0,1,24);G-=nz(G-CN)*(2.2*(1-sm(t/r.uniform(.35,.6))))[:,None]
        put(G,o,lambda t,W=W:W*(.35+.65*sm(t/.45))*(1-np.clip((t-.55)/.45,0,1)**1.7*.97),.5,5,90+i)
    V=np.concatenate(out['V']);lk_=np.zeros(len(V),int);F_=np.array(out['F']);L_=np.array(out['L'] if 'L' in out else out['lock']);lk_[F_.ravel()]=np.repeat(L_,F_.shape[1]) if len(L_)==len(F_) else L_[F_.ravel()];V=under_band(V,*band,lk_) if band else V;return V,out['F'],np.concatenate(out['par']),np.array(out['lock']),np.concatenate(out['gc'])
CHZ=[134.,124.6,115.6,106.8,98.4]      # joints of the hair chains, crown to tips
def chains():
    from scipy.interpolate import PchipInterpolator as PI
    o={}
    for c,p in(('l',[[10.6,6.0,134],[12.6,8.0,117],[11.4,10.2,98.4]]),('b',[[.3,12.2,134],[.3,14.2,117],[.3,12.8,97.5]]),('r',[[-10.0,6.0,134],[-12.0,8.0,117],[-10.8,10.2,98.4]])):
        p=np.array(p)[::-1];o[c]=[[float(PI(p[:,2],p[:,0])(max(z,p[0,2]))),float(PI(p[:,2],p[:,1])(max(z,p[0,2]))),z] for z in CHZ]
    return o
HB=['head']+[f'hair_{c}_0{k}' for c in'lbr' for k in(1,2,3,4)]
def weights(g):
    # taken at the middle line of the lock: a lock bends as one. Along the hair the four joints melt into each other, so the bend is a curve
    x,y,z=g.T;b=sm(1-np.abs(x-.3)/11.5);l=(1-b)*(x>.3);r=(1-b)*(x<=.3);top=sm((144-z)/22)*sm((y+4)/5);W=np.zeros((len(g),13));W[:,0]=1-top;c=np.array([(a+b_)/2 for a,b_ in zip(CHZ,CHZ[1:])])
    u=np.clip(np.interp(-z,-c,np.arange(4.)),0,3);hat=np.stack([np.clip(1-np.abs(u-k),0,1) for k in range(4)],1)
    for q,w in enumerate((l,b,r)):W[:,1+4*q:5+4*q]=(top*w)[:,None]*hat
    return W

def tie(V,F,lock,W):
    # the under layer sits a little deeper than the locks, and what lies on it sways with it, so no lock comes through to the inside
    from scipy.spatial import cKDTree
    V=V.copy();W=W.copy();u=np.unique(F[lock==0]);o=np.setdiff1d(np.arange(len(V)),u);ax=np.array([0,.4,0.]);d=(V[u]-ax)*[1,1,0];k=1-sm((V[u][:,2]-124)/8);V[u]-=nz(d)*(.75*k)[:,None]
    dd,i=cKDTree(V[u]).query(V[o],k=4);g=1/(dd+.05);g/=g.sum(1)[:,None];w0=(W[u[i]]*g[...,None]).sum(1);t=(1-sm((dd[:,0]-1.6)/2.2))*sm((V[o][:,2]-110)/4);W[o]=W[o]*(1-t[:,None])+w0*t[:,None];return V,W
HL=lambda al:118.7+4.6*(np.abs(al)/70.)**2      # hairline at the nape, higher behind the ears
def nape(HV,HF,V,F,par,lock,W):
    # short hair that grows on the back of the head down to the nape. It stays on the head, so when the long hair flies no bare skin shows
    from geo import ray
    T=np.array([f[:3] for f in HF]+[[f[0],f[2],f[3]] for f in HF if len(f)>3]);A=np.linspace(-78,78,27);Z=np.arange(116,134.1,1.5);R=np.full((len(Z),len(A)),np.nan)
    for i,z in enumerate(Z):
        a=np.radians(A);d=np.stack([np.sin(a),np.cos(a),0*a],1);t=ray(HV,T,np.array([0,-1.,z])+d*30,-d,'near');r=30-t;R[i]=np.where((r>2)&(r<12.2),r,np.nan)
    for i in range(len(Z)):
        g=np.isfinite(R[i])&(np.abs(A)<71);R[i]=np.interp(A,A[g],R[i][g]) if g.sum()>3 else np.nan
    g=np.isfinite(R[:,0]);R=np.stack([np.interp(Z,Z[g],R[g,j]) for j in range(len(A))],1)
    for _ in range(3):R[1:-1]=.5*R[1:-1]+.25*(R[2:]+R[:-2]);R[:,1:-1]=.5*R[:,1:-1]+.25*(R[:,2:]+R[:,:-2])
    def rad(al,z):
        z=np.clip(z,Z[0],Z[-1]);i=np.clip(((z-Z[0])/1.5).astype(int),0,len(Z)-2);u=(z-Z[i])/1.5;r0=np.array([np.interp(a,A,R[k]) for a,k in zip(al,i)]);r1=np.array([np.interp(a,A,R[k+1]) for a,k in zip(al,i)]);return r0*(1-u)+r1*u
    n=9;m=9;k=13;r_=np.random.default_rng(2);nv=len(V);VV=[V];FF=list(F);PP=[par];LL=list(lock);nl=max(lock)+1
    for q in range(n):
        ac=-62+124*q/(n-1);x=np.linspace(-1,1,m);al=ac+x*10.6;t=np.linspace(0,1,k);tip=2.5+r_.uniform(-.5,.6);sh=r_.uniform(-.25,.25);P=[]
        for tt in t:
            zb=HL(al)-tip*(1-np.abs(x-sh)**1.4/(1+abs(sh)));z=134.5+(zb-134.5)*tt;off=.38+.16*(q%2)+.20*(1-x**2)-.18*tt**3;r=rad(al,z)+off;a=np.radians(al);P.append(np.stack([np.sin(a)*r,-1+np.cos(a)*r,z],1))
        P=np.concatenate(P);f=[[i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j] for i in range(k-1) for j in range(m-1)];c=P[f[40]];nn=np.cross(c[2]-c[0],c[3]-c[1])
        if nn@(c.mean(0)-[0,-1,c[:,2].mean()])<0:f=[a[::-1] for a in f]
        FF+=[[a+nv for a in e] for e in f];VV.append(P);PP.append(np.c_[np.tile(x,k),np.repeat(t,m)*.9]);LL+=[nl]*len(f);nv+=len(P);nl+=1
    w=np.zeros((nv-len(V),W.shape[1]));w[:,0]=1;return np.concatenate(VV),FF,np.concatenate(PP),np.array(LL),np.concatenate([W,w])
