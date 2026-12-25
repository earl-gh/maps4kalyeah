# tank top, chest, shorts and rope of Jumong as clean grids on the outline of his old clothes
from fit import *
O=np.load('old_parts.npz');OV_=O['V'];SH=O['shirt'];SO=O['shorts'];HD=np.load('head.npz')
R=lambda T,o,d,m='near':ray(OV_,T,np.atleast_2d(o),np.atleast_2d(d),m)
def lowpass(a,k):f=np.fft.rfft(a);f[k+1:]=0;return np.fft.irfft(f,len(a))
# ---- outline of the shirt: radius over angle at each height, few waves only, both sides equal
NA=96;an=np.arange(NA)*2*np.pi/NA;CY=lambda z:np.interp(z,[60,80,100,112,122],[-2.6,-2.6,-1.0,.4,.8]);zs=np.arange(66,123,2.);RA=[]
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
rad=lambda a,z:_r(np.stack([np.clip(z,66,121),np.mod(a,2*np.pi)],-1))
def on(a,z,off=0):a,z=np.broadcast_arrays(np.asarray(a,float),np.asarray(z,float));r=rad(a,z)+off;return np.stack([np.sin(a)*r,CY(z)-np.cos(a)*r,z],-1)
from scipy.interpolate import RBFInterpolator,PchipInterpolator as PC,CubicSpline
NM=names;IX={n:i for i,n in enumerate(NM)}
def W(d,n):      # weights: name -> array, at most four, sum one
    k=list(d);A=np.stack([np.broadcast_to(d[a],n) for a in k],1).astype(float);A[A<1e-3]=0;o=np.argsort(-A,1)[:,:4];w=np.take_along_axis(A,o,1);w/=w.sum(1)[:,None];wi=np.array([IX[a] for a in k])[o]
    if w.shape[1]<4:p=4-w.shape[1];w=np.c_[w,np.zeros((n,p))];wi=np.c_[wi,np.zeros((n,p),int)]
    return wi,w
SPN=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05'];SPZ=np.array([78,86.7,91.3,96.3,100,106.5])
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
for x in(0,2.5,5,7.5,9,11,13,14.5,16,17.5):
    for z in np.arange(100,122.5,2):
        a=-60+R(SH,[x,-60,z],[0,1,0])[0];b=60-R(SH,[x,60,z],[0,-1,0])[0]
        for s in(1,-1):
            if np.isfinite(a) and a<0:fr_.append((s*x,z,a))
            if np.isfinite(b) and b>0:bk_.append((s*x,z,b))
fr_,bk_=np.array(fr_),np.array(bk_);YF=RBFInterpolator(fr_[:,:2],fr_[:,2],kernel='thin_plate_spline',smoothing=6);YB=RBFInterpolator(bk_[:,:2],bk_[:,2],kernel='thin_plate_spline',smoothing=6)
SEAM=lambda x:np.stack([x,0*x+1.3,np.interp(np.abs(x),[9.8,10.7,13,16.4,19.7],[122.3,122.2,121.8,121.0,119.6])],-1)
def tank():
    N1,NS=18,6;aF=np.radians(68);th=np.r_[np.linspace(-aF,aF,N1+1),np.linspace(aF,np.pi-aF,NS+1)[1:],np.linspace(np.pi-aF,np.pi+aF,N1+1)[1:],np.linspace(np.pi+aF,2*np.pi-aF,NS+1)[1:-1]];n=len(th);dip=lambda a:2.6*np.clip((np.abs(np.sin(a))-np.sin(aF))/(1-np.sin(aF)),0,1)**.6
    hem=66.6-1.7*np.sin(th)+.7*np.cos(th)*-1+.5*np.sin(2*th+.6);top=104.5-dip(th);nr=15;V=[];
    for r in range(nr+1):
        t=r/nr;z=hem+(top-hem)*t
        # room: loose cotton, drawn in by the rope at 88, a little fuller above and below it
        off=.35+.35*np.exp(-((z-94)/3.6)**2)-1.15*np.exp(-((z-88)/2.2)**2)+.15*np.exp(-((z-83)/3)**2)+.5*np.clip((78-z)/12,0,1)*np.cos(9*th+1)*.6
        V+=list(on(th,z,off))
    F=[[r*n+j,r*n+(j+1)%n,(r+1)*n+(j+1)%n,(r+1)*n+j] for r in range(nr) for j in range(n)];jn=5;kn=4;K=8;seam={}
    base=nr*n
    for side in(1,-1):
        L0=list(range(0,N1+1)) if side==1 else list(range(N1+NS,2*N1+NS+1));e0=np.array(V[base+L0[-1 if side==1 else 0]]);Yf=YF if side==1 else YB;yo_=-.35 if side==1 else .45
        A=np.array([e0,[15.2,0,107.6],[15.6,0,111],[17.1,0,114.3],[18.5,0,117.4],[19.7,1.3,119.6]]);A[0,0]=abs(A[0,0]);
        Nn=np.array([[5.2,0,115.2],[7.7,0,116.9],[9.4,0,118.8],[10.3,0,120.6],[10.7,1.3,122.2]]) if side==1 else np.array([[5.8,0,119.4],[7.7,0,120.0],[9.1,0,120.8],[10.1,0,121.6],[10.7,1.3,122.2]])
        cs=lambda P,m:(lambda s:CubicSpline(s,P)(np.linspace(0,s[-1],m+1)))(np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,[0,2]],axis=0),axis=1))])
        Ac=cs(A,K);Nc=cs(Nn,K-kn);zc=114.3 if side==1 else 119.2;rows=[[base+i for i in L0]]
        b0=np.array([V[base+i] for i in L0])
        def dep(x,z,k):
            y=Yf(np.c_[x,np.minimum(z,121.5)])+yo_;w=sm((k-(K-3))/3.);return y*(1-w)+1.3*w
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
    for l in loops:V,F=lip(V,F,l,-nrm[l])
    wi,ww=torsoW(V);return V,F,wi,ww
def shorts():
    n=36;a=np.arange(n)*2*np.pi/n;V=[];F=[];zc=55.8
    def oval(a,cx,cy,rx,f,b,p=2.35):      # rounded box: rx half width, f front, b back
        c,s_=np.cos(a),np.sin(a);sg=lambda v:np.sign(v)*np.abs(v)**(2/p);return cx+rx*sg(s_),cy-np.where(c>0,f,b)*sg(c)
    rows=[];zz=[80,77.5,75,72.5,70,67.6]
    for z in zz:
        t=(80-z)/12.4;x,y=oval(a,0,-2.6,15.4+2.6*t,10.6+1.6*t,9.6+1.0*t);k=np.abs(np.cos(a))**8;rows.append(list(range(len(V),len(V)+n)));V+=list(np.c_[x,y,z-1.6*t*k*(1 if z<70 else .4)])
    for r in range(5):F+=[[rows[r][j],rows[r][(j+1)%n],rows[r+1][(j+1)%n],rows[r+1][j]] for j in range(n)]
    top=np.array(V[rows[-1][0]:rows[-1][0]+n]);f0,b0=top[0],top[18];c=[];
    for k in range(1,6):t=k/6;p=b0+(f0-b0)*t;p[2]=zc+(p[2]-zc)*abs(2*t-1)**2.6;c.append(len(V));V.append(p)
    for s in(1,-1):
        half=[rows[-1][j%n] for j in range(0,19)] if s==1 else [rows[-1][j%n] for j in range(36,17,-1)];L=half+c;m=24;P0=np.array([V[i] for i in L]);al=np.r_[np.linspace(0,np.pi,19),np.linspace(np.pi,2*np.pi,7)[1:-1]];pr=L
        for r in range(1,8):
            t=r/7;cx,cy=11.6,-2.3;x,y=oval(al,cx,cy,1,1,1);x=np.where(np.sin(al)>=0,cx+(x-cx)*9.7,cx+(x-cx)*10.2);y=np.where(np.cos(al)>0,cy+(y-cy)*10.9,cy+(y-cy)*10.4);z=51.4+.5*np.cos(al*2)+2.3*np.clip(1-np.abs(al-np.pi/2)/.26,0,1);H1=np.c_[x*s,y,z];e=t**.8;P=P0*(1-t)+H1*t;P[:,:2]=P0[:,:2]*(1-e)+H1[:,:2]*e
            P[19:,0]=P0[19:,0]*(1-t**.55)+H1[19:,0]*t**.55
            f=.16*np.sin(3*al+1.2*s+t*2)*np.sin(np.pi*t);P[:,:2]+=(np.c_[np.sin(al)*s,-np.cos(al)]*f[:,None]);q=list(range(len(V),len(V)+m));V+=list(P);F+=[[pr[j],pr[(j+1)%m],q[(j+1)%m],q[j]] for j in range(m)];pr=q
    V=np.array(V);F=np.array(F);G=nbr(F,len(V));E=collections.Counter(tuple(sorted(e)) for f in F for e in zip(f,np.roll(f,-1)));bd=np.unique([e for e,c_ in E.items() if c_==1]);fx=np.zeros(len(V),bool);fx[bd]=True
    for _ in range(5):V=np.where(fx[:,None],V,V+.4*(G@V-V))
    F=orient(V,F,lambda c:c-np.c_[np.where(c[:,2]<66,np.sign(c[:,0])*11.6,0*c[:,0]),0*c[:,0]-2.4,c[:,2]]);n0=len(V)
    from stick import stick
    V=stick(V,F,OV_,SO,sm((69-V[:,2])/3)*(np.abs(V[:,0])>1.5),rounds=8,even=2)
    nrm=np.zeros_like(V);fn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);[np.add.at(nrm,F[:,i],fn) for i in range(4)];nrm=nz(nrm)
    for l in(np.arange(n0-24,n0),np.arange(n0-24*8,n0-24*7)):V,F=lip(V,F,l,-nrm[l],.2,1.6)
    x,y,z=V.T;t=sm((79-z)/17);L=sm((x+3)/6);wi,ww=W({'pelvis':1-t,'thigh_l':t*L,'thigh_r':t*(1-L)},len(V));return V,F,wi,ww
CR=9
def chest():
    """skin between the neck and the shirt: from the lowest ring of the neck out under the collar"""
    F=HD['F'];HV=HD['V'];E=collections.Counter(tuple(sorted(e)) for f in F for e in zip([a for a in f if a>=0],np.roll([a for a in f if a>=0],-1)));ed=[e for e,c in E.items() if c==1 and HV[list(e)][:,2].max()<125];nx=collections.defaultdict(list)
    for a,b in ed:nx[a].append(b);nx[b].append(a)
    l=[ed[0][0]];pv=None
    while True:
        c=[x for x in nx[l[-1]] if x!=pv][0];pv=l[-1]
        if c==l[0]:break
        l.append(c)
    l=np.array(l);P=HV[l];an=np.arctan2(P[:,0],-(P[:,1]));up=np.array([HV[[j for j in np.unique(F[(F==i).any(1)]) if j>=0 and j not in set(l)]].mean(0) for i in l]);t0=P-up;t0/=np.linalg.norm(t0,axis=1)[:,None]
    ca=np.cos(an);sa=np.sin(an);k=(1+ca)/2;x=sa*np.where(ca>0,8.7,11.0);z=np.where(ca>0,107+(119.8-107)*np.abs(sa)**2.3,117+(119.8-117)*np.abs(sa)**1.5);y=np.array([(YF([[a,min(b,120)]])[0]+.7 if c>0 else YB([[a,min(b,120)]])[0]-.7) for a,b,c in zip(x,z,ca)]);w=np.abs(sa)**3;y=y*(1-w)+1.0*w;Q=np.c_[x,y,z];rows=[P];n=CR;D=np.linalg.norm(Q-P,axis=1)[:,None]
    ou=np.c_[sa,-ca*.8,-.25-.75*np.maximum(ca,0)];ou=nz(ou)
    for r in range(1,n+1):t=r/n;h1=t**3-2*t**2+t;h2=t**3-t**2;h=3*t*t-2*t**3;rows.append(P*(1-h)+Q*h+t0*D*h1*.75+ou*D*h2*.9)
    m=len(l);V=np.concatenate(rows);F2=[[r*m+j,r*m+(j+1)%m,(r+1)*m+(j+1)%m,(r+1)*m+j] for r in range(n) for j in range(m)];F2=orient(V,np.array(F2),lambda c:c-np.array([0,2,108.]));d=spine(V[:,2]);d['neck_01']=sm((V[:,2]-112)/9)*sm(1-(np.hypot(V[:,0],V[:,1])-5)/7);
    for b in SPN:d[b]=d[b]*(1-d['neck_01'])
    for q,s in(('l',1),('r',-1)):d['clavicle_'+q]=.5*sm((V[:,0]*s-5)/8)*sm((V[:,2]-110)/7)
    # the first row carries the weights of the neck itself
    wi,ww=W(d,len(V));wn=np.array([[IX.get(bn[i],0) for i in r] for r in HD['wi'][l]]);wi[:m]=wn;ww[:m]=HD['ww'][l];return V,F2,wi,ww,l
def shoulders(B_):
    V,F,wi,ww=B_['leg'][:4];h=V[:,2];V=V+np.c_[np.sign(V[:,0])*1.1*sm((h-52)/8),0*h,0*h];kf_=(np.where(F>=0,V[F][...,2],0)<63).all(1);F=F[kf_];FI['leg']=FI['leg'][kf_];u_=np.unique(F[F>=0]);m_=np.full(len(V)+1,-1);m_[u_]=np.arange(len(u_));B_['leg']=(V[u_],np.where(F>=0,m_[F],-1),wi[u_],ww[u_]);LMAP['leg']=(LMAP['leg'][0],m_[LMAP['leg'][1]])
    """the arm goes on over the joint to the inside of the shirt"""
    for q,s in(('l',1),('r',-1)):
        V,F,wi,ww=B_['arm_'+q];E=collections.Counter(tuple(sorted(e)) for f in F for e in zip([a for a in f if a>=0],np.roll([a for a in f if a>=0],-1)));nx=collections.defaultdict(list)
        for (a,b),c in E.items():
            if c==1:nx[a].append(b);nx[b].append(a)
        l=[next(iter(nx))];pv=None
        while True:
            c=[x for x in nx[l[-1]] if x!=pv][0];pv=l[-1]
            if c==l[0]:break
            l.append(c)
        l=np.array(l);P=V[l];U,E_=H['upperarm_'+q],H['lowerarm_'+q];u=nz(E_-U);cen=P.mean(0);e2=np.array([0,1.,0]);e3=nz(np.cross(u,e2));e3=e3*np.sign(e3[2]);an=np.arctan2((P-cen)@e3,(P-cen)@e2);rows=[P]
        for c,nrm,ry,ru,rd in(((15.6,.7,115.2),(.70,0,-.71),5.1,4.35,5.2),((13.9,.9,115.7),(.86,0,-.5),5.5,3.75,6.9),((12.2,1.0,115.3),(.96,0,-.28),5.6,3.2,8.4),((10.0,1.0,115.0),(1,0,0),5.2,2.4,9.0)):
            nn=nz(np.array(nrm)*[s,1,1]);f3=nz(np.cross(nn,e2));f3*=np.sign(f3[2]);c=np.array(c)*[s,1,1];rows.append(c+np.outer(np.cos(an)*ry,e2)+np.outer(np.sin(an)*np.where(np.sin(an)>0,ru,rd),f3))
        # first new row half way between a smooth line and the oval
        n0=len(V);m=len(l);N=np.concatenate(rows[1:]);F2=[];pr=l
        for r in range(len(rows)-1):
            q_=np.arange(n0+r*m,n0+(r+1)*m);F2+=[[pr[j],pr[(j+1)%m],q_[(j+1)%m],q_[j]] for j in range(m)];pr=q_
        V2=np.r_[V,N];F2=np.array(F2);F2=orient(V2,F2,lambda c:c-(U+np.outer((c-U)@u,u)) if False else c-np.where(((c-U)@u>0)[:,None],U+np.outer((c-U)@u,u),np.c_[c[:,0],0*c[:,0]+.9,0*c[:,0]+115]));F=np.r_[F,F2];G=nbr(F,len(V2));mv=np.zeros(len(V2),bool);mv[n0:n0+3*m]=True;mv[l]=True
        for _ in range(5):V2=np.where(mv[:,None],V2+.4*(G@V2-V2),V2)
        X=(V2-U)@u;k=((X<9)|(np.arange(len(V2))>=n0));up=sm((X+4.5)/11);z=V2[:,2];d={'upperarm_'+q:up*1.,'clavicle_'+q:(1-up)*.62,'spine_05':(1-up)*.38};wi2=np.array([[IX.get(bn[i],0) for i in r] for r in wi]);w1,w2=W(d,len(V2));wi2=np.r_[wi2,np.zeros((len(N),4),int)];ww2=np.r_[ww,np.zeros((len(N),4))]
        tw=np.r_[(ww*np.isin(wi,[bn.index('upperarm_'+q)])).sum(1),np.zeros(len(N))];k2=k&((np.arange(len(V2))>=n0)|(X<7.5));wi2[k2]=w1[k2];ww2[k2]=w2[k2];B_['arm_'+q]=(V2,F,wi2,ww2,'81')
    return B_
def side():
    """skin of the ribs, seen through the armhole"""
    VV=[];FF=[];n=0
    for s in(1,-1):
        a=np.radians(np.linspace(42,140,10));z=np.linspace(93,117.5,9);V=np.concatenate([on(np.radians(np.linspace(42+24*sm((k-104)/8),140,10)),k,-1.0-1.6*sm((k-108)/10)) for k in z])*[s,1,1];F=np.array([[r*10+j,r*10+j+1,(r+1)*10+j+1,(r+1)*10+j] for r in range(8) for j in range(9)]);F=orient(V,F,lambda c:c*[1,1,0]);VV.append(V);FF.append(F+n);n+=len(V)
    V=np.concatenate(VV);F=np.concatenate(FF);x,y,z=V.T;d=spine(z)
    for q,s in(('l',1),('r',-1)):
        c=.35*sm((x*s-6)/8)*sm((z-106)/10);d['clavicle_'+q]=c
        for b in SPN:d[b]=d[b]*(1-c)
    wi,ww=W(d,len(V));return V,F,wi,ww
def bands(B_):
    """black wristband on the left, three rubber bracelets on the right. They lie on the skin of the arm"""
    out={};R_=lambda V,F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
    def girth(q,t,m):
        V,F=B_['arm_'+q][:2];E_,W_=H['lowerarm_'+q],H['hand_'+q];u=nz(W_-E_);e2=nz(np.array([0,1.,0])-u*u[1]);e3=np.cross(u,e2);a=np.arange(m)*2*np.pi/m;d=np.outer(np.cos(a),e2)+np.outer(np.sin(a),e3);c=E_+u*np.linalg.norm(W_-E_)*t;T=R_(V,F);T=T[(np.linalg.norm(V[T].mean(1)-c,axis=1)<9)]
        for _ in range(3):h=ray(V,T,np.repeat(c[None],m,0),d,'far');p=d*np.nan_to_num(h,nan=np.nanmedian(h))[:,None];c=c+(p.max(0)+p.min(0))/2*.9
        return c,d,np.nan_to_num(h,nan=np.nanmedian(h)),u
    def arm(V,q):
        E_,W_=H['lowerarm_'+q],H['hand_'+q];t=(V-E_)@nz(W_-E_)/np.linalg.norm(W_-E_);n=len(V);a=np.clip((t-.33)/.34,0,1);h=sm((t-.94)/.10)*.6;return W({'lowerarm_twist_02_'+q:(1-a)*(1-h),'lowerarm_twist_01_'+q:a*(1-h),'hand_'+q:h},n)
    m=24;V=[];prof=((.61,.02),(.602,.30),(.625,.56),(.70,.66),(.80,.64),(.885,.60),(.915,.34),(.91,.02))
    for t,o in prof:c,d,h,u=girth('l',t,m);h=lowpass(h,3);V+=list(c+d*(h+o)[:,None])
    F=np.array([[r*m+j,r*m+(j+1)%m,(r+1)*m+(j+1)%m,(r+1)*m+j] for r in range(len(prof)-1) for j in range(m)]);V=np.array(V);c0,_,_,u=girth('l',.75,m);F=orient(V,F,lambda c:(c-c0)-np.outer((c-c0)@u,u));out['wrist']=(V,F,*arm(V,'l'))
    VV=[];FF=[];k=0
    # three thin rubber bands: flat, a bit slack and wavy, each with one twist, they lie over each other
    for b_,(t,til,a0) in enumerate(((.835,.10,.6),(.868,-.085,2.6),(.90,.055,4.7))):
        c,d,h,u=girth('r',t,m);h=lowpass(h,2);a=np.arange(m)*2*np.pi/m;w_=lambda x:np.angle(np.exp(1j*(a-x)));C=c+d*(h+.12+.13*b_+.05*np.sin(3*a+b_*2)+.16*np.exp(-(w_(a0+2.2)/.6)**2))[:,None]+np.outer(np.cos(a+a0)*til*4+.10*np.sin(2*a+b_*1.7)+.07*np.sin(5*a+b_),u)
        tn=nz(np.roll(C,-1,0)-np.roll(C,1,0));e=nz(C-c-np.outer((C-c)@u,u));f=np.cross(tn,e);g=8;tw=(1.5*np.exp(-(w_(a0)/.42)**2)+.18*np.sin(2*a+b_))[:,None];e,f=e*np.cos(tw)+f*np.sin(tw),f*np.cos(tw)-e*np.sin(tw);V=np.concatenate([C+.115*np.sign(np.cos(x)+1e-9)*np.abs(np.cos(x))**.5*e+.27*np.sign(np.sin(x)+1e-9)*np.abs(np.sin(x))**.5*f for x in (np.arange(g)+.5)*2*np.pi/g]);F=np.array([[j*m+i,j*m+(i+1)%m,((j+1)%g)*m+(i+1)%m,((j+1)%g)*m+i] for j in range(g) for i in range(m)]);F=orient(V,F,lambda x:x-C[cKDTree(C).query(x)[1]]);VV.append(V);FF.append(F+k);k+=len(V)
    V=np.concatenate(VV);out['bracelets']=(V,np.concatenate(FF),*arm(V,'r'));return out
TWN,TWM=26,24      # the towel: points across and down
def towel_rest(P):
    """one end is tucked into the shirt behind the neck, the other end folds out over the collar and lies flat on the back"""
    def SF(x,y):      # what lies under the towel at this place: shirt, chest or neck
        z=[131-ray(P[k][0],tri(P[k][1]),[[x,y,131.]],[[0,0,-1.]],'near')[0] for k in('tank','chest')];z=[q for q in z if np.isfinite(q) and q>112];return max(z) if z else 121.
    V=np.zeros((TWM+1,TWN+1,3));f=lambda u:np.sin(u*np.pi*3.1+.6)*.52+np.sin(u*np.pi*6.3+2)*.20
    for j in range(TWN+1):
        u=j/TWN*2-1;xt=np.sign(u)*np.interp(abs(u),[0,.52,.76,1],[0,6.8,10.4,14.6]);xb=u*14.5+.25;cz=np.interp(abs(xt),[0,4,6.4,8,10,14],[119.3,119.9,121.2,122.4,122.8,122.1]);cy=np.interp(abs(xt),[0,2.8,4.1,6.4,8,10,14],[8.8,8.7,8.2,5.6,4.2,3.4,2.8]);yb=lambda x,z:YB([[x,min(z,119.2)]])[0]+.45
        sp=lambda z:np.clip((cz+1.5-z)/8.5,0,1);X=lambda z:xt+(xb-xt)*np.sin(sp(z)*np.pi/2)**.9;ga=lambda z:1+1.9*(1-sp(z))**1.5;f0=np.sin(u*np.pi*3.5+.6)*.62
        sd=sm((abs(u)-.55)/.22);zt=np.interp(abs(xt),[0,3.5,7,10,12.6],[121.9,123.6,126.4,125.5,123.4]);h_=zt-cz
        # sides: a soft roll that lies on the shoulder; its front goes down into the shirt line, so no raw edge shows. Middle: tucked behind the collar
        ax_=abs(xt);hs=np.interp(ax_,[6.5,8,10,12,14.6],[3.5,3.3,2.8,2.0,.55]);y0=np.interp(ax_,[6.5,9,11.5,13.4,14.6],[-2.3,-3.0,-2.7,-1.5,.6]);sf=0
        S_=[(y,SF(xt,y)+d) for y,d in((y0+1.3,.35),(y0+.1,.32),(y0-.25,.32+.22*hs),(y0+.6,.3+.66*hs),(.3,.95*hs),(2.0,hs),(3.8,.85*hs))]
        dq=1-.93*sm((abs(u)-.34)/.2);M_=[(cy-1.0,cz+.3-4.9*dq),(cy-.9,cz+.3-3.5*dq),(cy-.75,cz+.3-2.1*dq),(cy-.6,cz+.3-.8*dq),(cy-.3+f0*.6,cz+h_*.85+f0*.35),(cy+.6+f0*.7,cz+h_+f0*.4),(cy+1.6+f0*.9,cz+h_*.6+f0*.25)]
        fs=(np.sin(u*np.pi*3.5+.6)*.22)*sd;pts=np.array([(xt*(.98+.005*k),M_[k][0]*(1-sd)+(S_[k][0]+(fs if k>3 else 0))*sd,M_[k][1]*(1-sd)+(sf+S_[k][1])*sd) for k in range(7)])
        KT=9;s1=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))];A_=PC(s1,pts)(np.linspace(0,s1[-1],KT));V[:KT,j]=A_
        e_=A_[-1];zz=np.linspace(e_[2],97.4+.5*np.cos(u*2),TWM+2-KT)[1:];zz[0]-=.0
        for r,z in enumerate(zz):
            g=sm((r+1)/3.);y=yb(X(z),z)+.85+.35*(1-sp(z))+f(u)*ga(z)*np.clip((cz-z)/5,.55,1)+.4*sm((z-115)/4);V[KT+r,j]=(X(z)*g+e_[0]*(1-g),y*g+(e_[1]+.5*(r+1))*(1-g),z)
    return V
def towel(P):
    V0=towel_rest(P);m,n=TWM+1,TWN+1;V=V0.reshape(-1,3);F=np.array([[r*n+j,r*n+j+1,(r+1)*n+j+1,(r+1)*n+j] for r in range(m-1) for j in range(n-1)]);G=nbr(F,len(V))
    for _ in range(2):V=V+.3*(G@V-V)
    R_=[(k*n+j) for k in range(8) for j in range(n) if abs(j/TWN*2-1)>.55]
    tz=[131-ray(P['tank'][0],tri(P['tank'][1]),[[V[i,0],V[i,1],131.]],[[0,0,-1.]],'near')[0] for i in R_]
    for i,z in zip(R_,tz):
        if np.isfinite(z) and z>112:V[i,2]=max(V[i,2],z+.32)
    fn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);F=F if fn[-200:,1].mean()>0 else F[:,::-1];nr=np.zeros_like(V);fn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);[np.add.at(nr,F[:,i],fn) for i in range(4)];nr=nz(nr);wi,ww=torsoW(np.c_[V[:,:2],np.minimum(V[:,2],119)]);return V,F,wi,ww,nr
def tubeuv(n,m,rep,L0=0):return np.c_[np.tile(np.arange(n),m)*rep/n+L0,np.repeat(np.arange(m),n)/m]
def rope():
    """a tight cord round the waist, two strands, a flat knot in front with two ends"""
    n=96;a=np.arange(n)*2*np.pi/n;z=88+.35*np.cos(a)*-1;c=on(a,z,-.42);P=[];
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
def raise_(V,fr,k=1.):
    """his shoulders sit as high as on his own model, close under the ears: skin and shirt rise together, the front of the chest is as deep as his"""
    V=V.copy();x=np.abs(V[:,0]);t=sm((V[:,2]-105.5)/11.5)*k;V[:,2]+=t*np.interp(x,[0,5.5,8,10,12,14,16,18,20.5,23,27],[0,.5,2.0,2.7,3.3,3.6,3.3,2.7,1.7,.7,0]);V[:,0]*=1+fr*.045*t*sm((x-9)/5)
    V[:,1]-=.95*sm((V[:,2]-109)/6)*sm((-V[:,1]-.5)/3.5);return V
def build():
    from stick import stick
    B_=shoulders(body());S0=O['skin']
    # polish: the clean limbs and clothes go to the ORIGINAL surface
    A=list(B_['leg']);z=A[0][:,2];A[0]=stick(A[0],A[1],OV_,S0,sm((z-13.5)/3)*sm((48.5-z)/3),rounds=6);B_['leg']=tuple(A)
    for q in 'lr':
        A=list(B_['arm_'+q]);E_,W_,U_=H['lowerarm_'+q],H['hand_'+q],H['upperarm_'+q];d=nz(W_-E_);t=(A[0]-E_)@d;A[0]=stick(A[0],A[1],OV_,S0,sm((np.abs(A[0][:,0])-19.5)/3)*sm((np.linalg.norm(W_-E_)*.62-t)/3),rounds=6);B_['arm_'+q]=tuple(A)
    T=tank();n0=1004;TF=T[1];TF=TF[(TF<n0).all(1)];T=(raise_(T[0],1.),)+tuple(T[1:]);cl=(T[0],tri(TF));
    TV=T[0];n_=1004;z=TV[:n_,2];k=1-.85*np.exp(-((z-87.5)/4.2)**2);nv=stick(TV[:n_],TF,OV_,SH,k*sm((np.abs(TV[:n_,0])<30)*1.),rounds=8,even=3);d=nv-TV[:n_];i=cKDTree(TV[:n_]).query(TV)[1];T=(TV+d[i],)+tuple(T[1:]);cl=(T[0],tri(TF));P={'tank':T,'shorts':shorts(),'rope':rope()}
    C=list(chest());r_=np.arange(len(C[0]))//len(C[4])/CR;q_=raise_(C[0],0,sm((np.abs(C[0][:,0])-8.2)/2.6));C[0]=C[0]+(q_-C[0])*sm(r_)[:,None];m0=len(C[4]);mk=np.arange(len(C[0]))>=m0
    # the skin in the collar is his ORIGINAL chest and neck base: every point goes out from the middle of the chest until it meets it. Under the shirt it stays just below the cloth
    c0_=np.array([0,.4,112.]);AL_=np.concatenate([O['skin'],SH]);G_=nbr(C[1],len(C[0]))
    # the last ring of the neck goes to his own neck first, then the rows are spread evenly from it
    rg_=C[0][:m0]-c0_;Lr_=np.linalg.norm(rg_,axis=1);hr_=ray(OV_,AL_,np.repeat(c0_[None],m0,0),rg_/Lr_[:,None],'near');er_=np.clip(np.where(np.isfinite(hr_),hr_-Lr_,0),-.3,1.3);er_=np.where(np.abs(np.nan_to_num(hr_,nan=99)-Lr_)>3,0,er_);C[0][:m0]+=rg_/Lr_[:,None]*er_[:,None];HVN=HD['V'].copy();HVN[C[4]]=C[0][:m0]
    HG_=nbr(HD['F'],len(HVN));dr_=HVN-HD['V'];nk_=(HD['V'][:,2]<127)&(HD['V'][:,2]>119)&~np.isin(np.arange(len(HVN)),C[4])
    for _ in range(12):dr_=np.where(nk_[:,None],HG_@dr_,dr_)
    HVN=HD['V']+dr_
    for it in range(12):
        d_=C[0]-c0_;L_=np.linalg.norm(d_,axis=1);d_/=L_[:,None];h_=ray(OV_,AL_,np.repeat(c0_[None],len(d_),0),d_,'near');h_=np.array([np.nan if not np.isfinite(x) or abs(x-l)>5 else x for x,l in zip(h_,L_)]);m_=(d_*[-1,1,1]);j_=cKDTree(d_).query(m_)[1];h_=np.nanmean([h_,h_[j_]],0);ok_=np.isfinite(h_)&mk;e_=np.where(ok_,h_-L_,0)
        for _ in range(4):w_=G_@(ok_*1.);e_=np.where(ok_,e_,(G_@(e_*ok_))/np.maximum(w_,1e-6)*(w_>0));ok_=ok_|((w_>0)&mk)
        e_=.6*e_+.4*(G_@e_);C[0]=C[0]+d_*(e_*mk*np.clip(np.arange(len(e_))//m0,0,1))[:,None]
        if it<9:
            C[0]=np.where((mk&(np.arange(len(e_))<CR*m0))[:,None],C[0]+.3*(G_@C[0]-C[0]),C[0]);PL=C[0].reshape(CR+1,m0,3)
            for j in range(m0):
                p_=PL[:,j].copy();p_[1]=(p_[0]+p_[2])/2;s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p_,axis=0),axis=1))];PL[:,j]=np.stack([np.interp(np.linspace(0,s_[-1],CR+1),s_,p_[:,c]) for c in range(3)],1)
            C[0]=PL.reshape(-1,3)
    C[0]=tuck(C[0],C[1],cl,.40,mk,12)
    # from the collar on the skin rides on the same bones as the shirt over it, so no gap opens
    TK=P['tank'];dc_,ic_=cKDTree(TK[0]).query(C[0]);nb=max(int(TK[2].max()),int(C[2].max()))+1;MA=np.zeros((len(ic_),nb));MB=MA.copy()
    for c in range(4):np.add.at(MA,(np.arange(len(ic_)),TK[2][ic_][:,c]),TK[3][ic_][:,c]);np.add.at(MB,(np.arange(len(ic_)),C[2][:,c]),C[3][:,c])
    k_=sm((3.6-dc_)/3)*mk;M_=MB*(1-k_)[:,None]+MA*k_[:,None]
    for _ in range(4):M_=np.where(mk[:,None],.5*M_+.5*(G_@M_),M_)
    C[2]=np.argsort(-M_,1)[:,:4];C[3]=np.take_along_axis(M_,C[2],1);C[3]=C[3]/C[3].sum(1,keepdims=True);P['chest']=C[:4];Y=list(P['shorts']);Y[0]=tuck(Y[0],Y[1],cl,.75,Y[0][:,2]>62,12);P['shorts']=tuple(Y)
    S=list(side());S[0]=raise_(S[0],1.);S[0]=tuck(S[0],S[1],cl,.6,np.ones(len(S[0]),bool));P['side']=S
    for q in 'lr':
        A=list(B_['arm_'+q]);A[0]=raise_(A[0],0);X=np.abs(A[0][:,0]);z=A[0][:,2];A[0]=tuck(A[0],A[1],cl,.80,(X<19.5)&(z>100),soft=True);B_['arm_'+q]=tuple(A)
    P.update(bands(B_));W_=list(towel(P));sk=[(P[k][0],tri(P[k][1])) for k in('chest','rope')]+[(B_['arm_'+q][0],tri(B_['arm_'+q][1])) for q in 'lr'];ft=np.arange(len(W_[0]))>=9*(TWN+1)
    for r in range(3):
        for c in [cl]+sk:W_[0]=tuck(W_[0],W_[1],c,.7,ft,3,1,3.5)
    TK=P['tank'];q_=cKDTree(TK[0]).query(W_[0])[1];nb=int(TK[2].max())+1;M_=np.zeros((len(q_),nb));[np.add.at(M_,(np.arange(len(q_)),TK[2][q_][:,c]),TK[3][q_][:,c]) for c in range(4)];G_=nbr(W_[1],len(q_))
    for _ in range(6):M_=.4*M_+.6*(G_@M_)
    W_[2]=np.argsort(-M_,1)[:,:4];W_[3]=np.take_along_axis(M_,W_[2],1);W_[3]=W_[3]/W_[3].sum(1,keepdims=True);W_[2]=W_[2].astype(TK[2].dtype)      # the towel rides on the same bones as the shirt under it
    P['towel']=tuple(W_)
    # the buried end of the arm stays with the body, so it never swings out through skin or shirt
    TS=[(P[k][0],tri(P[k][1]),P[k][2],P[k][3]) for k in('side','chest')]
    for q in 'lr':
        A=list(B_['arm_'+q]);v=A[0];nB=len(NM);D=np.zeros((len(v),nB));[np.add.at(D,(np.arange(len(v)),A[2][:,c]),A[3][:,c]) for c in range(4)];best=np.full(len(v),1e9);dep=np.zeros(len(v));TW_=np.zeros((len(v),nB))
        for sv,st,swi,sww in TS:
            qn,nq,_=near(v,sv,st);d=np.linalg.norm(v-qn,axis=1);i=cKDTree(sv).query(v)[1];X_=np.zeros((len(v),nB));[np.add.at(X_,(np.arange(len(v)),swi[i][:,c]),sww[i][:,c]) for c in range(4)];m=d<best;best[m]=d[m];dep[m]=-((v-qn)*nq).sum(1)[m];TW_[m]=X_[m]
        s_=1 if q=='l' else -1;zone=(v[:,0]*s_<19)&(v[:,2]>97);k=sm((dep+.1)/2.6)*zone*(best<9);G_=nbr(A[1],len(v))
        for _ in range(8):k=np.where(k>.98,k,np.maximum(k*0,.6*k+.4*(G_@k)))
        D=D*(1-k)[:,None]+TW_*k[:,None];o=np.argsort(-D,1)[:,:4];w=np.take_along_axis(D,o,1);A[2],A[3]=o,w/w.sum(1)[:,None];B_['arm_'+q]=tuple(A);print('arm',q,'held by the body',(k>.5).sum(),'of',len(v))
    P.update(B_);P['head']=(HVN,HD['F'],HD['wi'],HD['ww']);return P
if __name__=='__main__':
    from mj import out
    import pickle
    P=build();pickle.dump(dict(P=P,FI=FI,LMAP=LMAP,ROPEUV=ROPEUV,H=H,RH=RH,KH=KH,names=names,MP=MP),open('parts.pkl','wb'));VV=[];FF=[];C=[];o=0;col=dict(tank=(.33,.34,.36),shorts=(.62,.63,.68),rope=(.75,.6,.38),strap=(.4,.3,.25),towel=(.95,.94,.9),wrist=(.2,.2,.22),bracelets=(.8,.3,.2),sole_l=(.4,.3,.25),sole_r=(.4,.3,.25))
    for p,q in P.items():VV.append(q[0]);FF.append(np.where(q[1]>=0,q[1]+o,-1));C.append(np.tile(col.get(p,(.85,.62,.47)),(len(q[0]),1)));o+=len(q[0])
    out('c1.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C));print({k:len(v[0]) for k,v in P.items()})
