# sando, shorts with rolled cuffs and rope of Inggo as clean nets of quads on the surface of his ORIGINAL clothes, and the weights of the upper body
from fit import *
O=np.load('old_parts.npz');OV_=O['V'];SH=O['shirt'];SO=O['shorts'];HD=np.load('head.npz')
R=lambda T,o,d,m='near':ray(OV_,T,np.atleast_2d(o),np.atleast_2d(d),m)
def lowpass(a,k):f=np.fft.rfft(a);f[k+1:]=0;return np.fft.irfft(f,len(a))
# ---- outline of the shirt: radius over angle at each height, few waves only, both sides equal
NA=96;an=np.arange(NA)*2*np.pi/NA;CY=lambda z:np.interp(z,[70,80,95,108,120],[-1.2,-1.2,-.6,.8,1.4]);zs=np.arange(74,122,2.);RA=[]
for z in zs:
    d=np.c_[np.sin(an),-np.cos(an),0*an];r=R(SH,np.c_[0*an,np.full(NA,CY(z)),np.full(NA,z)],d,'far');RA.append(r)
RA=np.array(RA)
for j in range(NA):
    c=RA[:,j];o=np.isfinite(c);RA[~o,j]=np.interp(zs[~o],zs[o],c[o]) if o.any() else np.nan
for i in range(len(zs)):o=np.isfinite(RA[i]);RA[i]=np.interp(an,an[o],RA[i][o],period=2*np.pi)
RA=(RA+RA[:,(-np.arange(NA))%NA])/2;RA=np.array([lowpass(r,6) for r in RA])
for _ in range(3):RA[1:-1]=.25*RA[:-2]+.5*RA[1:-1]+.25*RA[2:]
from scipy.interpolate import RegularGridInterpolator as RG
_r=RG((zs,np.r_[an,2*np.pi]),np.c_[RA,RA[:,:1]],bounds_error=False,fill_value=None)
rad=lambda a,z:_r(np.stack([np.clip(z,74,119.9),np.mod(a,2*np.pi)],-1))
def on(a,z,off=0):a,z=np.broadcast_arrays(np.asarray(a,float),np.asarray(z,float));r=rad(a,z)+off;return np.stack([np.sin(a)*r,CY(z)-np.cos(a)*r,z],-1)
from scipy.interpolate import RBFInterpolator,PchipInterpolator as PC,CubicSpline
NM=names;IX={n:i for i,n in enumerate(NM)}
def W(d,n):      # weights: name -> array, at most four, sum one
    k=list(d);A=np.stack([np.broadcast_to(d[a],n) for a in k],1).astype(float);A[A<1e-3]=0;o=np.argsort(-A,1)[:,:4];w=np.take_along_axis(A,o,1);w/=w.sum(1)[:,None];wi=np.array([IX[a] for a in k])[o]
    if w.shape[1]<4:p=4-w.shape[1];w=np.c_[w,np.zeros((n,p))];wi=np.c_[wi,np.zeros((n,p),int)]
    return wi,w
SPN=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05'];SPZ=np.array([H[b][2] for b in SPN])
def spine(z):
    d={};z=np.asarray(z,float)
    for i,b in enumerate(SPN):lo=SPZ[i-1] if i else -1e9;hi=SPZ[i+1] if i<5 else 1e9;d[b]=np.where(z<=SPZ[i],1 if i==0 else np.clip((z-lo)/(SPZ[i]-lo),0,1),1 if i==5 else np.clip((hi-z)/(hi-SPZ[i]),0,1))
    return d
def torsoW(V,arm=1.,hip=1.,lift=1.):
    x,y,z=V.T;d=spine(z);n=len(V);rest=np.ones(n)
    for q,s in(('l',1),('r',-1)):
        X=x*s;c=sm((X-6)/8)*sm((z-107)/9)*.72*arm;u=sm((X-11.5)/5)*sm((z-101)/10)*(.30+.32*sm((X-14.5)/3.5))*arm*.72*(1-.55*sm((z-111)/6)*lift);t=sm((X+3)/6)*sm((79-z)/17)*(.55+.45*sm((-y+3)/9))*hip
        d['clavicle_'+q]=c*(1-u);d['upperarm_'+q]=u;d['thigh_'+q]=t;rest=rest-np.minimum(c*(1-u)+u+t,1)
    for b in SPN:d[b]=d[b]*np.clip(rest,0,1)
    return W(d,n)
def lip(V,F,loop,ins,d1=.22,d2=.9):
    """the edge of a cloth turns inward: two more rows. ins gives for each edge point the way into the inside"""
    n=len(V);L=len(loop);a=V[loop]+ins*d1;t=np.zeros_like(a);nb=collections.defaultdict(list)
    for f in F:
        for u,v in zip(f,np.roll(f,-1)):nb[u].append(v);nb[v].append(u)
    S=set(loop);back=np.array([np.mean([V[j] for j in nb[i] if j not in S] or [V[i]],0) for i in loop]);b=back+(V[loop]-back)*max(0,1-d2/np.linalg.norm(V[loop]-back,axis=1).mean())+ins*d1*1.6
    V2=np.r_[V,a,b];A=np.arange(L);G=np.r_[np.c_[loop,np.roll(loop,-1),n+np.roll(A,-1),n+A],np.c_[n+A,n+np.roll(A,-1),n+L+np.roll(A,-1),n+L+A]];return V2,np.r_[F,G]
import collections
def orient(V,F,out_):      # all faces look to the outside
    c=V[F].mean(1);n=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);s=(n*out_(c)).sum(1)<0;F=F.copy();F[s]=F[s][:,::-1];return F
# ---- depth of the shirt in front and behind as smooth sheets
fr_=[];bk_=[]
for x in(0,2,4,6,7.5,8.5,9.5,10.5,11.5,12.5,13.5):
    for z in np.arange(98,120.5,1.5):
        a=-60+R(SH,[x,-60,z],[0,1,0])[0];b=60-R(SH,[x,60,z],[0,-1,0])[0]
        for s in(1,-1):
            if np.isfinite(a) and a<0:fr_.append((s*x,z,a))
            if np.isfinite(b) and b>0:bk_.append((s*x,z,b))
fr_,bk_=np.array(fr_),np.array(bk_);YF=RBFInterpolator(fr_[:,:2],fr_[:,2],kernel='thin_plate_spline',smoothing=6);YB=RBFInterpolator(bk_[:,:2],bk_[:,2],kernel='thin_plate_spline',smoothing=6)
SEAM=lambda x:np.stack([x,0*x+2.0,np.interp(np.abs(x),[9.1,10,11,12,12.8],[120.25,120.9,120.65,120.2,118.9])],-1)
ZR=82.3      # height of the rope
HEM=lambda th:(lambda b:np.interp(b,np.radians([0,20,47,67,80,100,180]),[71.75,72.1,73.3,74.8,75.2,75.45,75.5]))(np.abs(np.angle(np.exp(1j*np.asarray(th)))))
def tank():
    N1,NS=18,6;aF=np.radians(68);th=np.r_[np.linspace(-aF,aF,N1+1),np.linspace(aF,np.pi-aF,NS+1)[1:],np.linspace(np.pi-aF,np.pi+aF,N1+1)[1:],np.linspace(np.pi+aF,2*np.pi-aF,NS+1)[1:-1]];n=len(th);dip=lambda a:2.6*np.clip((np.abs(np.sin(a))-np.sin(aF))/(1-np.sin(aF)),0,1)**.6
    hem=HEM(th);top=103.6-dip(th)*.9;nr=15;V=[];
    for r in range(nr+1):
        t=r/nr;z=hem+(top-hem)*t
        # room: loose cotton, drawn in by the rope at 88, a little fuller above and below it
        off=.1-1.0*np.exp(-((z-ZR)/2.2)**2)
        V+=list(on(th,z,off))
    F=[[r*n+j,r*n+(j+1)%n,(r+1)*n+(j+1)%n,(r+1)*n+j] for r in range(nr) for j in range(n)];jn=5;kn=4;K=8;seam={}
    base=nr*n
    for side in(1,-1):
        L0=list(range(0,N1+1)) if side==1 else list(range(N1+NS,2*N1+NS+1));e0=np.array(V[base+L0[-1 if side==1 else 0]]);Yf=YF if side==1 else YB;yo_=-.35 if side==1 else .45
        A=np.array([e0,[12.5,0,105.4],[11.8,0,108],[11.65,0,110.8],[11.85,0,113.8],[12.25,0,116.9],[12.8,2.,118.9]]) if side==1 else np.array([e0,[12.3,0,105.4],[11.55,0,108],[11.2,0,111],[11.25,0,114],[11.7,0,117],[12.8,2.,118.9]]);A[0,0]=abs(A[0,0]);
        Nn=np.array([[5.0,0,112.1],[6.6,0,113.7],[8.1,0,116.4],[8.7,0,118.5],[9.1,2.,120.25]]) if side==1 else np.array([[4.9,0,118.0],[6.5,0,118.8],[7.8,0,119.7],[8.6,0,120.2],[9.1,2.,120.25]])
        cs=lambda P,m:(lambda s:CubicSpline(s,P)(np.linspace(0,s[-1],m+1)))(np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,[0,2]],axis=0),axis=1))])
        Ac=cs(A,K);Nc=cs(Nn,K-kn);zc=110.6 if side==1 else 117.15;rows=[[base+i for i in L0]]
        b0=np.array([V[base+i] for i in L0])
        def dep(x,z,k):
            y=Yf(np.c_[x,np.minimum(z,119.5)])+yo_;w=sm((k-(K-3))/3.);return y*(1-w)+2.0*w
        for k in range(1,K+1):
            full=k<=kn;js=range(N1+1) if full else [j for j in range(N1+1) if j<=jn or j>=N1-jn];ids=[None]*(N1+1)
            for j in js:
                s=(j-N1/2)/(N1/2);u=abs(s);sg=np.sign(s) if side==1 else -np.sign(s);un=(N1/2-jn)/(N1/2);a=Ac[k]
                if full:
                    g=k/kn;zcen=b0[N1//2][2]+(zc-b0[N1//2][2])*g;nx=un*abs(b0[-1][0])*(1-g)+Nn[0][0]*g;nzz=b0[jn][2]+(Nn[0][2]-b0[jn][2])*g
                    if u<=un:x=nx*u/un;z=zcen+(nzz-zcen)*(u/un)**2.2
                    else:m=(u-un)/(1-un);x=nx+(a[0]-nx)*m;z=nzz+(a[2]-nzz)*m
                else:q=Nc[k-kn];m=(u-un)/(1-un);x=q[0]+(a[0]-q[0])*m;z=q[2]+(a[2]-q[2])*m
                if k==K:p=SEAM(np.array(sg*x))
                else:p=np.array([sg*x,0,z]);p[1]=dep(np.array([p[0]]),np.array([z]),k)[0]
                if k==K:
                    key=(round(abs(float(x)),2),int(sg))
                    if key in seam:ids[j]=seam[key];continue
                    seam[key]=len(V)
                ids[j]=len(V);V.append(p)
            p0=rows[-1]
            for j in range(N1):
                q=[p0[j],p0[j+1],ids[j+1],ids[j]]
                if None not in q:F.append(q)
            rows.append(ids)
    V=np.array(V);F=np.array(F);
    # relax, the edge lines stay
    G=nbr(F,len(V));E=collections.Counter(tuple(sorted(e)) for f in F for e in zip(f,np.roll(f,-1)));bd=np.unique([e for e,c in E.items() if c==1]);fx=np.zeros(len(V),bool);fx[bd]=True;up_=V[:,2]>101
    for _ in range(12):V=np.where((up_&~fx)[:,None],V+.4*(G@V-V),V)
    F=orient(V,F,lambda c:c-np.c_[0*c[:,0],CY(c[:,2]),np.minimum(c[:,2],112)]);
    nx=collections.defaultdict(list)
    for f in F:
        for a,b in zip(f,np.roll(f,-1)):
            if E[tuple(sorted((a,b)))]==1:nx[a].append(b)
    left=set(nx);loops=[]
    while left:
        a=left.pop();l=[a]
        while nx[l[-1]][0]!=a:l.append(nx[l[-1]][0]);left.discard(l[-1])
        loops.append(np.array(l))
    for l in loops:
        for _ in range(6):q=V[l];d=(np.roll(q,1,0)+np.roll(q,-1,0))/2-q;V[l]=q+.5*d*(q[:,2:]>104)
    for _ in range(6):V=np.where((up_&~fx)[:,None],V+.45*(G@V-V),V)
    nrm=np.zeros_like(V);fn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);[np.add.at(nrm,F[:,i],fn) for i in range(4)];nrm=nz(nrm);print('tank edges',[len(l) for l in loops],'points',len(V))
    global NT;NT=len(V)
    for l in loops:V,F=lip(V,F,l,-nrm[l])
    wi,ww=torsoW(V);return V,F,wi,ww
SHN={}
def shorts():
    """waist rows, crotch, two legs. Each leg goes down INSIDE the cuff, turns at the bottom and comes up outside: a real rolled cuff in one net"""
    HW=22;n=2*HW;CJ_=5;a=np.arange(n)*2*np.pi/n;V=[];F=[];zc=59.5;zz=[87,84.2,81.4,78.6,76,73.6,71.2,68.8,66.4,64.2];ip=lambda z,*v:np.interp(-z,[-87,-78,-74,-70,-66,-64],v)
    sg=lambda v,p=2.35:np.sign(v)*np.abs(v)**(2/p);rows=[]
    for z in zz:
        rx,f,b=ip(z,13.4,14.6,15.6,16.3,16.9,17.1),ip(z,9.6,11.2,12.2,11.6,10.6,9.8),ip(z,9.6,10.4,11.6,12.0,11.3,10.4);c,s_=np.cos(a),np.sin(a);rows.append(list(range(len(V),len(V)+n)));V+=list(np.c_[rx*sg(s_),-.8-np.where(c>0,f,b)*sg(c),np.full(n,z)-np.where(z<66,1.2,0)*np.abs(c)**8])
    for r in range(len(zz)-1):F+=[[rows[r][j],rows[r][(j+1)%n],rows[r+1][(j+1)%n],rows[r+1][j]] for j in range(n)]
    SHN['waist']=len(F);top=np.array(V[rows[-1][0]:rows[-1][0]+n]);f0,b0=top[0],top[HW];c=[]
    for k in range(1,CJ_+1):t=k/(CJ_+1);p=b0+(f0-b0)*t;p[2]=zc+(p[2]-zc)*abs(2*t-1)**2.4;c.append(len(V));V.append(p)
    m=HW+1+CJ_;al=np.r_[np.linspace(0,np.pi,HW+1),np.linspace(np.pi,2*np.pi,CJ_+2)[1:-1]]
    for _ in range(4):al=al+0      # columns of the leg, front, outside, back, inside
    # evenly round the leg from the first free row on
    ae=np.linspace(0,2*np.pi,m,False)-(2*np.pi*HW/m-np.pi)/2;cx,cy=11.8,-1.2;zt=lambda x:47.7+(np.abs(x)-3.7)/16.2*3.5;zb=lambda x:42.7+(np.abs(x)-4.)/15.5*2.2
    CU=OT[np.isin(COMP,[7,8])];vs=np.array([.1,.3,.55,.8]);RC=[]
    for v in vs:
        r_=[]
        for s in(1,-1):
            d=np.c_[np.sin(ae)*s,-np.cos(ae),0*ae];x=cx+8.3*np.sin(ae);z=zt(x)*(1-v)+zb(x)*v;h=ray(OV,CU[OV[CU].mean(1)[:,0]*s>0],np.c_[np.full(m,cx*s),np.full(m,cy),z]+d*30,-d,'near');r_.append(30-h)
        r_=np.nanmean(r_,0);k=np.isfinite(r_);r_=np.interp(ae,ae[k],r_[k],period=2*np.pi);r_=np.array(r_);RC.append(lowpass(r_,4))
    # long denim pants folded up twice: the band goes from above the knee cap up the thigh
    ZT=lambda x:54.6+(np.abs(x)-3.7)/16.2*2.6;ZB=lambda x:47.0+(np.abs(x)-4.)/15.5*1.6;SHN['z']=(47.0,54.6)
    RC=np.array(RC);RC=RC+np.array([.55,.35,.15,0])[:,None];rc=lambda v:np.array([np.interp(v,vs,RC[:,j]) for j in range(m)]);SHN['cols']=m;SHN['first']=len(V);SHN['rings']=[]
    for s in(1,-1):
        half=[rows[-1][j%n] for j in range(0,HW+1)] if s==1 else [rows[-1][j%n] for j in range(n,HW-1,-1)];L=half+c;P0=np.array([V[i] for i in L]);pr=L;NL=4;SHN['NL']=NL;rr=[]
        def ring(P):
            nonlocal pr
            q=list(range(len(V),len(V)+m));V.extend(P);F.extend([[pr[j],pr[(j+1)%m],q[(j+1)%m],q[j]] for j in range(m)]);pr=q;rr.append(q)
        at=lambda r_,v,dz=0.:(lambda x,y:np.c_[x*s,y,ZT(x)*(1-v)+ZB(x)*v+dz])(cx+r_*np.sin(ae),cy-r_*np.cos(ae))
        H1=at(rc(.1)-.72,.12)
        for r in range(1,NL+1):
            t=r/NL;e=t**.85;P=P0*(1-t)+H1*t;P[:,:2]=P0[:,:2]*(1-e)+H1[:,:2]*e;P[HW+1:,0]=P0[HW+1:,0]*(1-t**.55)+H1[HW+1:,0]*t**.55;ring(P)
        for v in(.32,.55,.77,.95):ring(at(rc(v)-.95,v))
        ring(at(rc(.85)-.42,1.035));ring(at(rc(.85)+.22,.965));SHN['rings'].append(rr)
        # the second fold: its edge is not level, a child folds by hand. Above it the first fold looks out
        ve=.36+.045*np.sin(ae+1.1+s*.6)+.022*np.sin(2*ae+.4-s);wv=.10*np.sin(3*ae+s)
        for t in(.30,.62,.90):v=.965+(ve-.965)*t;ring(at(rc(.6)+.46+wv*t+.10*np.sin(np.pi*t),v))
        ring(at(rc(.5)+.26+wv,ve-.035));ring(at(rc(.4)-.10,ve-.015))
        for v in(.20,.07):ring(at(rc(v)+.02+.06*np.sin(2*ae+s),v))
        ring(at(rc(.1)-.20,-.015));ring(at(rc(.1)-.66,.035))
    V=np.array(V);F=np.array(F);G=nbr(F,len(V));fx=np.zeros(len(V),bool);fx[rows[0]]=True
    for rr in SHN['rings']:
        for q in rr[NL-1:]:fx[q]=True
    for _ in range(14):V=np.where(fx[:,None],V,V+.4*(G@V-V))
    F=orient2(V,F)
    from stick import stick
    free=~fx;SOO=np.concatenate([SO,CU]);k=sm((74.5-V[:,2])/2.5)*free
    for _ in range(3):
        V=stick(V,F,OV_,SO,k,rounds=4,even=2);
        for _ in range(3):V=np.where((free&(V[:,2]<76))[:,None],V+.35*(G@V-V),V)
    V=stick(V,F,OV_,SO,k,rounds=5,even=1);SHN['n0']=len(V)
    x,y,z=V.T;t=sm((80-z)/17);L=sm((x+3)/6);wi,ww=W({'pelvis':1-t,'thigh_l':t*L,'thigh_r':t*(1-L)},len(V));return V,F,wi,ww
def orient2(V,F):
    """one direction for all faces, by neighbours. The first face (front waist) looks to the front"""
    E=collections.defaultdict(list);F=np.array(F)
    for i,f in enumerate(F):
        for x,y in zip(f,np.roll(f,-1)):E[tuple(sorted((x,y)))].append((i,x,y))
    fl=np.zeros(len(F),int);st=[0];fl[0]=1
    while st:
        i=st.pop();f=F[i][::fl[i]]
        for x,y in zip(f,np.roll(f,-1)):
            for k,u,v in E[tuple(sorted((x,y)))]:
                if k!=i and fl[k]==0:fl[k]=-1 if (u,v)==(x,y) else 1;st.append(k)
    assert (fl!=0).all();F=np.array([f[::s] for f,s in zip(F,fl)]);n=np.cross(V[F[0,2]]-V[F[0,0]],V[F[0,3]]-V[F[0,1]]);return F if n[1]<0 else F[:,::-1]
def tubeuv(n,m,rep,L0=0):return np.c_[np.tile(np.arange(n),m)*rep/n+L0,np.repeat(np.arange(m),n)/m]
def rope():
    """a tight cord round the waist, two strands, a flat knot in front with two ends"""
    n=96;a=np.arange(n)*2*np.pi/n;z=ZR+.35*np.cos(a)*-1;c=on(a,z,-.42);P=[];
    def tube(C,r,m=8,cl=True,ph=0,tw=0):
        n=len(C);t=nz(np.roll(C,-1,0)-np.roll(C,1,0)) if cl else nz(np.gradient(C,axis=0));u=nz(np.cross(t,[0,0,1.])+1e-6);v=np.cross(t,u);r=np.broadcast_to(r,n);V=np.concatenate([C+np.outer(np.cos(x)*r,1*np.ones(1))*u+np.outer(np.sin(x)*r,np.ones(1))*v for x in 2*np.pi*np.arange(m)/m]);F=[[j*n+i,j*n+(i+1)%n,((j+1)%m)*n+(i+1)%n,((j+1)%m)*n+i] for j in range(m) for i in range(n if cl else n-1)];UV=np.c_[np.tile(np.arange(n)/n,m),np.repeat(np.arange(m)/m,n)];return V,orient(V,np.array(F),lambda c_:c_-C[cKDTree(C).query(c_)[1]]),UV
    V,F,_=tube(c,.62);VV=[V];FF=[F];UU=[tubeuv(n,8,60)];k0=c[0]+[0,-.75,0]
    def add(C,r,cl=False):V,F,_=tube(np.array(C),r,8,cl);FF.append(F+sum(len(v) for v in VV));VV.append(V);UU.append(tubeuv(len(C),8,4.2*len(C)/12))
    t=np.linspace(0,2*np.pi,20,False);add(np.c_[1.25*np.cos(t),0*t-.15*np.cos(2*t),.95*np.sin(t)]+k0,.52,True)
    for s,l,b in((1,8.2,1.7),(-1,7.2,-1.9)):
        t=np.linspace(0,1,12);C=np.c_[b*t**.8+.5*s,-.35-.0*t,-l*t]+k0;ot=on(np.arctan2(C[:,0],12.),C[:,2],1.05);C[:,1]=np.minimum(ot[:,1],C[:,1]*0+ot[:,1]);add(C,np.r_[np.full(9,.42),.62,.62,.5])
    V=np.concatenate(VV);F=np.concatenate(FF);wi,ww=torsoW(V,0,1.);global ROPEUV;ROPEUV=np.concatenate(UU);return V,F,wi,ww
def tri(F):F=np.asarray(F);t=F[:,:3];q=F[F[:,3]>=0][:,[0,2,3]];return np.r_[t,q]
def near(P,V,T,k=24):
    """nearest point on a surface: point, outside direction, true when it lies on the open edge"""
    A,B,C=V[T[:,0]],V[T[:,1]],V[T[:,2]];fn=nz(np.cross(B-A,C-A));vn=np.zeros_like(V);[np.add.at(vn,T[:,i],fn) for i in range(3)];vn=nz(vn)
    E=collections.Counter(tuple(sorted(e)) for f in T for e in zip(f,np.roll(f,-1)));bd=np.zeros(len(V),bool);bd[np.unique([e for e,c in E.items() if c==1] or [[0]])]=any(c==1 for c in E.values())
    ix=cKDTree((A+B+C)/3).query(P,k=k)[1];p=P[:,None];a,b,c=A[ix],B[ix],C[ix];ab,ac,ap=b-a,c-a,p-a;d1=(ab*ap).sum(-1);d2=(ac*ap).sum(-1);bp=p-b;d3=(ab*bp).sum(-1);d4=(ac*bp).sum(-1);cp=p-c;d5=(ab*cp).sum(-1);d6=(ac*cp).sum(-1);va=d3*d6-d5*d4;vb=d5*d2-d1*d6;vc=d1*d4-d3*d2;s_=va+vb+vc+1e-12;v=vb/s_;w=vc/s_
    e=lambda n,d:n/np.where(np.abs(d)<1e-12,1e-12,d)
    for m,vv,ww in(((va<=0)&(d4-d3>=0)&(d5-d6>=0),1-e(d4-d3,(d4-d3)+(d5-d6)),e(d4-d3,(d4-d3)+(d5-d6))),((vb<=0)&(d2>=0)&(d6<=0),0*v,e(d2,d2-d6)),((vc<=0)&(d1>=0)&(d3<=0),e(d1,d1-d3),0*v),((d6>=0)&(d5<=d6),0*v,0*v+1),((d3>=0)&(d4<=d3),0*v+1,0*v),((d1<=0)&(d2<=0),0*v,0*v)):v=np.where(m,vv,v);w=np.where(m,ww,w)
    Q=a+v[...,None]*ab+w[...,None]*ac;d=np.linalg.norm(P[:,None]-Q,axis=-1);j=d.argmin(1);r=np.arange(len(P));t=T[ix[r,j]];b3=np.stack([1-v[r,j]-w[r,j],v[r,j],w[r,j]],1);return Q[r,j],nz((vn[t]*b3[...,None]).sum(1)),(b3*bd[t]).sum(1)>.98
def tuck(V,F,cl,gap,mask,it=8,side=-1,reach=6,soft=False):
    """side -1: keep under the cloth, side 1: keep above it"""
    G=nbr(F,len(V));V=V.copy();CV,CT=cl
    for i in range(it):
        q,n,ed=near(V,CV,CT);d=((V-q)*n).sum(1);l=np.linalg.norm(V-q,axis=1);need=(gap-side*d);m=mask&(need>1e-4)&(l<reach)&~ed;D=np.where(m[:,None],n*side*need[:,None],0)
        if not m.any():break
        if soft:
            V=V+D
            if i<it-2:V=V+.3*(G@V-V)*mask[:,None]
            continue
        if i<it-2:        # the push fades out over the neighbours, the shape itself stays
            E=D
            for _ in range(3):E=np.where(m[:,None],D,(G@E)*.9)
            D=E*mask[:,None]
        V=V+D
    return V
def bodyW(V,F,lab,ne,arm,B_,HW_):
    """weights of the upper body: spine by height, collar bones, neck, and the arm along its own axis. Rings shared with head and arms take the same weights"""
    n=len(V);nb=len(NM);D=np.zeros((n,nb));d=spine(V[:,2])
    nk=sm((V[:,2]-113.5)/8)*sm(1-(np.hypot(V[:,0],V[:,1]-.3)-6)/6)
    for b in SPN:D[:,IX[b]]=d[b]
    D*=(1-nk)[:,None];D[:,IX['neck_01']]+=nk
    for q,s in(('l',1),('r',-1)):
        U,E_=H['upperarm_'+q],H['lowerarm_'+q];u=nz(E_-U);X=(V-U)@u;c=sm((V[:,0]*s-5.5)/8)*sm((V[:,2]-103)/9)*.66*(1-nk);D*=(1-c)[:,None];D[:,IX['clavicle_'+q]]+=c
        a=sm((X+3.6)/9.5)*sm((V[:,0]*s-10.5)/4.);D*=(1-a)[:,None];D[:,IX['upperarm_'+q]]+=a
    G=nbr(F,n)
    for _ in range(3):D=.5*D+.5*(G@D)
    ih,ib=ne[1],ne[0];D[ib]=0
    for c in range(4):np.add.at(D,(ib,np.array([IX.get(bn[i],0) for i in HW_[0][ih][:,c]])),HW_[1][ih][:,c])
    # soft change from the ring of the neck
    fx=np.zeros(n,bool);fx[ib]=True
    for _ in range(4):
        E=.5*D+.5*(G@D);k=sm((V[:,2]-111)/5)[:,None];D=np.where(fx[:,None],D,D*(1-k)+E*k)
    o=np.argsort(-D,1)[:,:4];w=np.take_along_axis(D,o,1);return o,w/w.sum(1)[:,None]
def dense(wi,ww):
    D=np.zeros((len(wi),len(NM)));[np.add.at(D,(np.arange(len(wi)),wi[:,c]),ww[:,c]) for c in range(4)];return D
def top4(D):o=np.argsort(-D,1)[:,:4];w=np.take_along_axis(D,o,1);return o,w/w.sum(1)[:,None]
def ride(V,F,SV,SW,k,it=5):
    """a cloth takes the bones of the skin under it, even over the neighbours. k 1 = all from the skin"""
    d,i=cKDTree(SV).query(V,k=4);w=1/(d+.3)**2;w/=w.sum(1)[:,None];M=(SW[i]*w[...,None]).sum(1);G=nbr(F,len(V))
    for _ in range(it):M=.5*M+.5*(G@M)
    return M*k[:,None]
def build():
    from stick import stick
    from upper import upper
    B_=body();S0=O['skin'];A=list(B_['leg']);z=A[0][:,2];A[0]=stick(A[0],A[1],OV_,S0,sm((z-6.5)/3)*sm((64-z)/3),rounds=6)
    kf_=(np.where(A[1]>=0,A[0][A[1]][...,2],0)<67).all(1);F=A[1][kf_];FI['leg']=FI['leg'][kf_];u_=np.unique(F[F>=0]);m_=np.full(len(A[0])+1,-1);m_[u_]=np.arange(len(u_));B_['leg']=(A[0][u_],np.where(F>=0,m_[F],-1),A[2][u_],A[3][u_]);LMAP['leg']=(LMAP['leg'][0],m_[LMAP['leg'][1]])
    for q in 'lr':
        A=list(B_['arm_'+q]);E_,W_=H['lowerarm_'+q],H['hand_'+q];d=nz(W_-E_);t=(A[0]-E_)@d;A[0]=stick(A[0],A[1],OV_,S0,sm((np.linalg.norm(W_-E_)*1.06-t)/9),rounds=6);B_['arm_'+q]=tuple(A)
    V,F,lab,ne,arm=upper(HD['V'],HD['F'],{q:B_['arm_'+q][:2] for q in 'lr'});wi,ww=bodyW(V,F,lab,ne,arm,B_,(HD['wi'],HD['ww']))
    # arms: names of the bones of the new list, the first rings share the change at the shoulder
    for q in 'lr':
        A=list(B_['arm_'+q]);w2=np.array([[IX.get(bn[i],0) for i in r] for r in A[2]]);D=dense(w2,A[3]);U,E_=H['upperarm_'+q],H['lowerarm_'+q];X=(A[0]-U)@nz(E_-U);s=1 if q=='l' else -1;a=sm((X+3.6)/9.5)*sm((A[0][:,0]*s-10.5)/4.);near_=(X<9);DU=np.zeros_like(D);DU[:,IX['clavicle_'+q]]=.66;DU[:,IX['spine_05']]=.34
        D=np.where(near_[:,None],D*a[:,None]+DU*(1-a)[:,None],D);A[2],A[3]=top4(D);B_['arm_'+q]=tuple(A);ib,ia=arm[q];wi[ib],ww[ib]=A[2][ia],A[3][ia]
    P={'upper':(V,F,wi,ww)};SD=dense(wi,ww);SV=np.r_[V,B_['arm_l'][0],B_['arm_r'][0]];SK=np.r_[SD,dense(*B_['arm_l'][2:4]),dense(*B_['arm_r'][2:4])]
    T=tank();TV=T[0];TF=T[1][(T[1]<NT).all(1)];z=TV[:NT,2];k=1-.9*np.exp(-((z-ZR)/3.2)**2);nv=TV[:NT].copy();E=collections.Counter(tuple(sorted(e)) for f in TF for e in zip(f,np.roll(f,-1)));bd=np.unique([e for e,c in E.items() if c==1]);G=nbr(TF,NT)
    fr_=np.ones(NT,bool);fr_[bd]=False
    for _ in range(3):
        nv=stick(nv,TF,OV_,SH,k,rounds=4,even=3)
        for _ in range(3):nv=np.where(fr_[:,None],nv+.35*(G@nv-nv),nv)
    nv=stick(nv,TF,OV_,SH,k*.9,rounds=4,even=2);nv=tuck(nv,TF,(V,tri(F)),.45,nv[:,2]>96,10,1)
    d=nv-TV[:NT];i=cKDTree(TV[:NT]).query(TV)[1];TV=TV+d[i];TW_=dense(*torsoW(TV,0.,1.));k=sm((TV[:,2]-93)/8);M=TW_*(1-k)[:,None]+ride(TV,T[1],SV,SK,k);G=nbr(T[1],len(TV))
    for _ in range(4):M=.5*M+.5*(G@M)
    M=M/M.sum(1)[:,None];T=(TV,T[1],*top4(M));cl=(T[0],tri(TF));P['tank']=T
    Y=list(shorts());Y[0]=tuck(Y[0],Y[1],cl,.7,Y[0][:,2]>69,14);P['shorts']=tuple(Y);P['rope']=rope()
    A=list(P['upper']);A[0]=tuck(A[0],A[1],cl,.35,~np.isin(lab,['neck','arml','armr'])&(A[0][:,2]<119.5),6,-1,3.);P['upper']=tuple(A)
    # thighs stay under the shorts
    A=list(B_['leg']);ys=(P['shorts'][0],tri(np.concatenate([P['shorts'][1][:SHN['waist']]]+[P['shorts'][1][SHN['waist']+q_*((len(P['shorts'][1])-SHN['waist'])//2):][:SHN['cols']*(SHN['NL']+2)] for q_ in(0,1)])));A[0]=tuck(A[0],A[1],(ys[0],ys[1]),.8,A[0][:,2]>49,8,-1,5.);B_['leg']=tuple(A)
    P.update(B_);P['head']=(HD['V'],HD['F'],HD['wi'],HD['ww']);P['_seam']=dict(neck=ne,arm=arm);return P
if __name__=='__main__':
    from mj import out
    import pickle
    P=build();SEAMS=P.pop('_seam');pickle.dump(dict(P=P,FI=FI,LMAP=LMAP,ROPEUV=ROPEUV,H=H,RH=RH,KH=KH,names=names,MP=MP,SHN=SHN,NT=NT,SEAMS=SEAMS),open('parts.pkl','wb'));VV=[];FF=[];C=[];o=0;col=dict(tank=(.62,.2,.2),shorts=(.35,.45,.62),rope=(.75,.6,.38),strap=(.9,.87,.87),sole_l=(.85,.65,.2),sole_r=(.85,.65,.2))
    for p,q in P.items():VV.append(q[0]);FF.append(np.where(q[1]>=0,q[1]+o,-1));C.append(np.tile(col.get(p,(.85,.62,.47)),(len(q[0]),1)));o+=len(q[0])
    out('c1.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C));print({k:len(v[0]) for k,v in P.items()})
