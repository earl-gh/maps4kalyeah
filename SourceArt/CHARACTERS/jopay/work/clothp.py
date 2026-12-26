# T-shirt off the left shoulder, shorts with one rolled hem, strap and wrist bands of Jopay as clean nets of quads on the surface of his ORIGINAL clothes, and the weights of the upper body
from fit import *
O=dict(V=OV,shirt=OT[COMP==3],shorts=OT[COMP==4],skin=OT[np.isin(COMP,[0,1])]);OV_=O['V'];SH=O['shirt'];SO=O['shorts'];HD=np.load('head.npz')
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
SHN={}
def shorts():
    """waist rows, crotch, two legs. Each leg goes down INSIDE the cuff, turns at the bottom and comes up outside: a real rolled cuff in one net"""
    HW=22;n=2*HW;CJ_=5;a=np.arange(n)*2*np.pi/n;V=[];F=[];zc=61.0;zz=[84,82,80,78,76,73.8,71.6,69.4,67.2,65.2];ip=lambda z,*v:np.interp(-z,[-87,-78,-74,-70,-66,-64],v)
    sg=lambda v,p=2.35:np.sign(v)*np.abs(v)**(2/p);rows=[]
    for z in zz:
        rx,f,b=ip(z,14.4,15.6,16.4,17.1,17.7,18.2),ip(z,8.6,8.9,9.0,9.0,8.6,7.9),ip(z,11.2,12.0,12.9,13.6,13.4,12.6);c,s_=np.cos(a),np.sin(a);rows.append(list(range(len(V),len(V)+n)));V+=list(np.c_[rx*sg(s_),-.8-np.where(c>0,f,b)*sg(c),np.full(n,z)-np.where(z<66,1.2,0)*np.abs(c)**8])
    for r in range(len(zz)-1):F+=[[rows[r][j],rows[r][(j+1)%n],rows[r+1][(j+1)%n],rows[r+1][j]] for j in range(n)]
    SHN['waist']=len(F);top=np.array(V[rows[-1][0]:rows[-1][0]+n]);f0,b0=top[0],top[HW];c=[]
    for k in range(1,CJ_+1):t=k/(CJ_+1);p=b0+(f0-b0)*t;p[2]=zc+(p[2]-zc)*abs(2*t-1)**2.4;c.append(len(V));V.append(p)
    m=HW+1+CJ_;al=np.r_[np.linspace(0,np.pi,HW+1),np.linspace(np.pi,2*np.pi,CJ_+2)[1:-1]]
    for _ in range(4):al=al+0      # columns of the leg, front, outside, back, inside
    # evenly round the leg from the first free row on
    ae=np.linspace(0,2*np.pi,m,False)-(2*np.pi*HW/m-np.pi)/2;cx,cy=11.4,.4;ZT=lambda x:54.6+(np.abs(x)-3.)/17*4.6;ZB=lambda x:51.9+(np.abs(x)-3.)/17*3.7
    vs=np.array([.15,.4,.65,.9]);RC=[]
    for v in vs:
        r_=[]
        for s in(1,-1):
            d=np.c_[np.sin(ae)*s,-np.cos(ae),0*ae];x=cx+8.3*np.sin(ae);z=ZT(x)*(1-v)+ZB(x)*v;h=ray(OV,SO[OV[SO].mean(1)[:,0]*s>0],np.c_[np.full(m,cx*s),np.full(m,cy),z]+d*30,-d,'near');r_.append(30-h)
        r_=np.nanmean(r_,0);k=np.isfinite(r_);r_=np.interp(ae,ae[k],r_[k],period=2*np.pi);RC.append(lowpass(r_,4))
    SHN['z']=(52.,59.)
    RC=np.array(RC);rc=lambda v:np.array([np.interp(v,vs,RC[:,j]) for j in range(m)]);SHN['cols']=m;SHN['first']=len(V);SHN['rings']=[]
    for s in(1,-1):
        half=[rows[-1][j%n] for j in range(0,HW+1)] if s==1 else [rows[-1][j%n] for j in range(n,HW-1,-1)];L=half+c;P0=np.array([V[i] for i in L]);pr=L;NL=4;SHN['NL']=NL;rr=[]
        def ring(P,link=True):
            nonlocal pr
            q=list(range(len(V),len(V)+m));V.extend(P)
            if link:F.extend([[pr[j],pr[(j+1)%m],q[(j+1)%m],q[j]] for j in range(m)]);pr=q;rr.append(q)
        at=lambda r_,v,dz=0.:(lambda x,y:np.c_[x*s,y,ZT(x)*(1-v)+ZB(x)*v+dz])(cx+r_*np.sin(ae),cy-r_*np.cos(ae))
        H1=at(rc(.3)-.75,.08)
        for r in range(1,NL+1):
            t=r/NL;e=t**.85;P=P0*(1-t)+H1*t;P[:,:2]=P0[:,:2]*(1-e)+H1[:,:2]*e;P[HW+1:,0]=P0[HW+1:,0]*(1-t**.55)+H1[HW+1:,0]*t**.55;ring(P)
        SHN['rings'].append(rr)
        for v in(.3,.55):ring(at(rc(v)-.85,v))
        # the rolled hem is its own ring of cloth round the leg: down the outside, round the bottom, up inside, closed at the top
        ring(at(rc(.15)-.80,.06),False);ring(at(rc(.15)-.30,-.02))
        for v,o_ in((.09,-.03),(.30,.03),(.55,.05),(.80,.03),(.96,-.06)):ring(at(rc(v)+o_+.05*np.sin(3*ae+s+v*2)*(.2<v<.9),v))
        ring(at(rc(.9)-.42,1.05));ring(at(rc(.9)-.85,.97));ring(at(rc(.6)-1.05,.6))
    V=np.array(V);F=np.array(F);G=nbr(F,len(V));fx=np.zeros(len(V),bool);fx[rows[0]]=True
    for rr in SHN['rings']:
        for q in rr[NL-1:]:fx[q]=True
    for _ in range(14):V=np.where(fx[:,None],V,V+.4*(G@V-V))
    F=orient2(V,F)
    from stick import stick
    free=~fx;k=sm((74.5-V[:,2])/2.5)*free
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
    fl=np.zeros(len(F),int);comp=np.full(len(F),-1);nc=0
    for s0 in range(len(F)):
        if fl[s0]:continue
        st=[s0];fl[s0]=1;comp[s0]=nc
        while st:
            i=st.pop();f=F[i][::fl[i]]
            for x,y in zip(f,np.roll(f,-1)):
                for k,u,v in E[tuple(sorted((x,y)))]:
                    if k!=i and fl[k]==0:fl[k]=-1 if (u,v)==(x,y) else 1;comp[k]=nc;st.append(k)
        nc+=1
    F=np.array([f[::s] for f,s in zip(F,fl)])
    for c in range(nc):      # the face that lies furthest out looks outward
        ff=F[comp==c];p=V[ff].mean(1);ctr=p.mean(0);d=(p-ctr)*[1,1,0];k=np.argmax(np.linalg.norm(d,axis=1));n=np.cross(V[ff[:,2]]-V[ff[:,0]],V[ff[:,3]]-V[ff[:,1]])
        if n[k]@d[k]<0:F[comp==c]=ff[:,::-1]
    return F
def tubeuv(n,m,rep,L0=0):return np.c_[np.tile(np.arange(n),m)*rep/n+L0,np.repeat(np.arange(m),n)/m]
def bands():
    """two thick rubber ballers on the right wrist: white above, red below it. Flat outside, round edges, a little loose and crooked"""
    E,Wr=H['lowerarm_r'],H['hand_r'];d=nz(Wr-E);L=np.linalg.norm(Wr-E);x=nz(np.cross(d,[0,1,0]));y=np.cross(d,x);A=B_ARM['r'];t=(A[0]-E)@d;n=24;a=np.arange(n)*2*np.pi/n;out={}
    for nm,t0,wd,th,tl in(('band_w',L-4.0,2.25,.66,(.10,-.05)),('band_r',L-1.45,2.25,.70,(-.09,.05))):
        V=[];prof=[(-.41,-.18),(-.5,.18),(-.5,.62),(-.40,.96),(0,1.02),(.40,.96),(.5,.62),(.5,.18),(.41,-.18)]
        for u,h in prof:
            for b in a:
                c=E+d*(t0+u*wd+3*(np.cos(b)*tl[0]+np.sin(b)*tl[1]));dr=x*np.cos(b)+y*np.sin(b);R=ray(A[0],tri(A[1]),c[None],dr[None],'far')[0];V.append(c+dr*(np.nan_to_num(R,nan=3.2)+.22+h*th))
        V=np.array(V);R_=np.linalg.norm(V-E-np.outer((V-E)@d,d),axis=1).reshape(len(prof),n);R_=np.array([lowpass(q,2) for q in R_]);t_=(V-E)@d;V=E+np.outer(t_,d)+(np.outer(np.tile(np.cos(a),len(prof)),x)+np.outer(np.tile(np.sin(a),len(prof)),y))*R_.reshape(-1,1)
        F=[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(len(prof)-1) for j in range(n)];F=np.array(F);p_=V[F];rd=p_.mean(1)-E;rd-=np.outer(rd@d,d);F=F if (np.cross(p_[:,2]-p_[:,0],p_[:,3]-p_[:,1])*rd).sum()>0 else F[:,::-1];UV=np.c_[np.tile(a/(2*np.pi),len(prof)),np.repeat([0,.12,.22,.34,.5,.66,.78,.88,1],n)]
        q=cKDTree(A[0]).query(V,k=6);g=1/(q[0]+.3)**2;D=dense(A[2],A[3]);M=(D[q[1]]*g[...,None]).sum(1);M=M.reshape(len(prof),n,-1);M=np.broadcast_to(M.mean((0,1),keepdims=True),M.shape).reshape(-1,D.shape[1]);out[nm]=(V,F,*top4(M));BUV[nm]=UV
    return out
BUV={};B_ARM={}
def strap_path(TV,TF_):
    """middle line of the bag strap: from the bag in front over the right shoulder to the bag behind, lying on the shirt"""
    P=np.array([(21.,-4.,80.),(18.6,-8.4,80.6),(14.6,-11.8,82.4),(9.4,-14.2,85.6),(4.,-15.,90.6),(-1.6,-13.8,97.),(-5.2,-11.6,105.),(-8.6,-8.0,113.),(-10.4,-3.2,119.5),(-11.2,1.5,122.6),(-10.8,6.,123.),(-8.6,11.,119.),(-4.4,13.4,111.5),(.6,14.,103.),(5.6,14.4,94.4),(10.4,13.9,87.),(15.2,12.,82.6),(18.8,9.6,80.8),(21.,7.,80.)])
    q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=61;s=np.linspace(0,q[-1],n);C=CubicSpline(q,P)(s);A=C.copy()
    # the way over the cloth is the shortest one: a pulled band
    for it in range(60):
        C[1:-1]+=.5*((C[2:]+C[:-2])/2-C[1:-1]);C+=.10*(A-C)*[1,.2,1];p,nn,ed=near(C,TV,TF_);h=((C-p)*nn).sum(1);m=(h<.42)&(np.linalg.norm(C-p,axis=1)<9);C[m]+=(nn*(.42-h)[:,None])[m]
    p,nn,ed=near(C,TV,TF_);return C,nn
def strap_bag(TV,TF_,TM):
    C,nn=strap_path(TV,TF_);n=len(C)
    for _ in range(4):nn[1:-1]=nz(nn[1:-1]*2+nn[2:]+nn[:-2])
    T=nz(np.gradient(C,axis=0));u=nz(nn-T*(nn*T).sum(1)[:,None]);w=np.cross(T,u);prof=[(-1.25,-.02),(-1.32,.12),(-1.2,.24),(-.4,.27),(.4,.27),(1.2,.24),(1.32,.12),(1.25,-.02),(.4,-.05),(-.4,-.05)];m=len(prof);V=(C[:,None]+w[:,None]*np.array([a for a,_ in prof])[None,:,None]+u[:,None]*np.array([b for _,b in prof])[None,:,None]).reshape(-1,3)
    F=np.array([[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(n-1) for j in range(m)]);F=orient(V,F,lambda c_:c_-C[cKDTree(C).query(c_)[1]])
    d,i=cKDTree(TV).query(C,k=6);g=1/(d+.3)**2;M=(TM[i]*(g/g.sum(1)[:,None])[...,None]).sum(1)
    for _ in range(6):M[1:-1]=.5*M[1:-1]+.25*(M[2:]+M[:-2])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];BUV['strap_b']=np.c_[np.tile(np.arange(m)/m,n),np.repeat(s,m)];global STRC;STRC=(C,u,w);return V,F,*top4(np.repeat(M,m,0))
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
    from teep import tee
    B_=body();S0=O['skin'];A=list(B_['leg']);z=A[0][:,2];A[0]=stick(A[0],A[1],OV_,S0,sm((z-6.5)/3)*sm((64-z)/3),rounds=6)
    kf_=(np.where(A[1]>=0,A[0][A[1]][...,2],0)<69).all(1);F=A[1][kf_];FI['leg']=FI['leg'][kf_];u_=np.unique(F[F>=0]);m_=np.full(len(A[0])+1,-1);m_[u_]=np.arange(len(u_));B_['leg']=(A[0][u_],np.where(F>=0,m_[F],-1),A[2][u_],A[3][u_]);LMAP['leg']=(LMAP['leg'][0],m_[LMAP['leg'][1]])
    for q in 'lr':
        A=list(B_['arm_'+q]);E_,W_=H['lowerarm_'+q],H['hand_'+q];d=nz(W_-E_);t=(A[0]-E_)@d;A[0]=stick(A[0],A[1],OV_,S0,sm((np.linalg.norm(W_-E_)*1.06-t)/9),rounds=6);B_['arm_'+q]=tuple(A)
    V,F,lab,ne,arm=upper(HD['V'],HD['F'],{q:B_['arm_'+q][:2] for q in 'lr'});wi,ww=bodyW(V,F,lab,ne,arm,B_,(HD['wi'],HD['ww']))
    # arms: names of the bones of the new list, the first rings share the change at the shoulder
    for q in 'lr':
        A=list(B_['arm_'+q]);w2=np.array([[IX.get(bn[i],0) for i in r] for r in A[2]]);D=dense(w2,A[3]);U,E_=H['upperarm_'+q],H['lowerarm_'+q];X=(A[0]-U)@nz(E_-U);s=1 if q=='l' else -1;a=sm((X+3.6)/9.5)*sm((A[0][:,0]*s-10.5)/4.);near_=(X<9);DU=np.zeros_like(D);DU[:,IX['clavicle_'+q]]=.66;DU[:,IX['spine_05']]=.34
        D=np.where(near_[:,None],D*a[:,None]+DU*(1-a)[:,None],D);A[2],A[3]=top4(D);B_['arm_'+q]=tuple(A);ib,ia=arm[q];wi[ib],ww[ib]=A[2][ia],A[3][ia]
    P={'upper':(V,F,wi,ww)};SD=dense(wi,ww);SV=np.r_[V,B_['arm_l'][0],B_['arm_r'][0]];SK=np.r_[SD,dense(*B_['arm_l'][2:4]),dense(*B_['arm_r'][2:4])]
    TV,F_,lb=tee(0);from lp import loops
    n=np.zeros_like(TV);k_=np.cross(TV[F_[:,2]]-TV[F_[:,0]],TV[F_[:,3]]-TV[F_[:,1]]);[np.add.at(n,F_[:,i],k_) for i in range(4)];n=nz(n);T0_=(TV,tri(F_));NT0=len(TV);free=~np.isin(lab,['neck','arml','armr'])
    TV=tuck(TV,F_,(P['upper'][0],tri(P['upper'][1])),.38,TV[:,2]>112.5,12,1,4.)
    for l in loops(F_):
        l=np.array(l)
        if TV[l][:,2].min()<112:continue
        for _ in range(4):q=TV[l];TV[l]=q+.4*((np.roll(q,1,0)+np.roll(q,-1,0))/2-q)
    T0_=(TV,tri(F_))
    # the body goes under the shirt, not the shirt over the body
    A=list(P['upper']);A[0]=tuck(A[0],A[1],T0_,.55,free&(A[0][:,2]<114.5),14,-1,7.);A[0]=tuck(A[0],A[1],T0_,.22,free,5,-1,2.5);G_=nbr(A[1],len(A[0]));P['upper']=tuple(A)
    for q in 'lr':
        B=list(B_['arm_'+q]);U,E_=H['upperarm_'+q],H['lowerarm_'+q];t=(B[0]-U)@nz(E_-U);B[0]=tuck(B[0],B[1],T0_,.45,t<9.6,8,-1,5.);B_['arm_'+q]=tuple(B)
    for q in 'lr':ib,ia=arm[q];A=list(P['upper']);A[0]=A[0].copy();A[0][ib]=B_['arm_'+q][0][ia];P['upper']=tuple(A)
    SV=np.r_[P['upper'][0],B_['arm_l'][0],B_['arm_r'][0]]
    FL=F_
    for l in loops(F_):
        l=np.array(l);pr=[]
        E=collections.defaultdict(list)
        for f in F_:
            for a,b in zip(f,np.roll(f,-1)):E[(a,b)]=1
        if (l[0],l[1]) not in E:l=l[::-1]
        TV,FL=lip(TV,FL,l,-n[l],.26,1.1)
    M=dense(*torsoW(TV,0.,1.));k=np.maximum(sm((TV[:,2]-93)/8),sm((np.abs(TV[:,0])-16.5)/2)*(TV[:,2]>90));M=M*(1-k)[:,None]+ride(TV,FL,SV,SK,k);G=nbr(FL,len(TV))
    for _ in range(4):M=.5*M+.5*(G@M)
    M=M/M.sum(1)[:,None];P['tee']=(TV,FL,*top4(M));global NT;NT=NT0;cl=T0_
    Y=list(shorts());Y[0]=tuck(Y[0],Y[1],cl,.6,Y[0][:,2]>69,14);P['shorts']=tuple(Y)
    B_ARM.update(l=B_['arm_l'],r=B_['arm_r']);w2=B_['arm_r'];P.update(bands());P['strap_b']=strap_bag(T0_[0],T0_[1],M[:NT0])
    # thighs stay under the shorts
    A=list(B_['leg']);A[0]=A[0].copy();w_=sm((5.5-np.abs(A[0][:,0]))/4)*sm((A[0][:,2]-47)/8);A[0][:,2]=np.maximum(A[0][:,2],A[0][:,2]*(1-w_)+np.maximum(A[0][:,2],64.2)*w_);ys=(P['shorts'][0],tri(np.concatenate([P['shorts'][1][:SHN['waist']]]+[P['shorts'][1][SHN['waist']+q_*((len(P['shorts'][1])-SHN['waist'])//2):][:SHN['cols']*(SHN['NL']+2)] for q_ in(0,1)])));A[0]=tuck(A[0],A[1],(ys[0],ys[1]),.8,A[0][:,2]>53,8,-1,5.);B_['leg']=tuple(A)
    P.update(B_);P['head']=(HD['V'],HD['F'],HD['wi'],HD['ww']);P['_seam']=dict(neck=ne,arm=arm);return P
if __name__=='__main__':
    from mj import out
    import pickle
    P=build();SEAMS=P.pop('_seam');pickle.dump(dict(P=P,FI=FI,LMAP=LMAP,BUV=BUV,STRC=STRC,H=H,RH=RH,KH=KH,names=names,MP=MP,SHN=SHN,NT=NT,SEAMS=SEAMS),open('parts.pkl','wb'));VV=[];FF=[];C=[];o=0;col=dict(tee=(.48,.24,.56),shorts=(.25,.37,.47),band_w=(.92,.92,.92),band_r=(.75,.1,.1),strap_b=(.9,.9,.92),strap=(.9,.87,.87),sole_l=(.85,.65,.2),sole_r=(.85,.65,.2))
    for p,q in P.items():VV.append(q[0]);FF.append(np.where(q[1]>=0,q[1]+o,-1));C.append(np.tile(col.get(p,(.85,.62,.47)),(len(q[0]),1)));o+=len(q[0])
    out('c1.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C));print({k:len(v[0]) for k,v in P.items()})
