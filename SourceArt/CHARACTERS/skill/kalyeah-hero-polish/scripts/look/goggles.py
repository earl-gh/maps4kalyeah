"""goggles of the third hero as a prop of their own: two carved wood cups, clear glass, black rubber bands wound and tied by hand like on the slingshot.
python3 goggles.py IN.json OUT.json FOLDER : takes the old frame, rim, bridge and strap out of the mesh, writes the new ones as J['gog'] and paints gog_c, gog_n, gog_r"""
import sys,os,json,base64,numpy as np
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
W=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))+'/'
dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
rng=np.random.default_rng(11);N=48;PX=2048;SC=66.
def outlines():
    here=os.getcwd();os.chdir(W+'ing');sys.path.insert(0,W+'ing');s=open('gog.py').read().split('\ndef turnout')[0].replace('N=32','N=%d'%N).replace('return np.concatenate(V),np.array(F),np.array(P),YF','return O,B,nO,nB,YF');g={'__name__':'gog_'};exec(compile(s,'gog','exec'),g);r=g['eye']();os.chdir(here);return r
O,B,nO,nB,YF=outlines()
def corners(O):
    e=np.unwrap(np.arctan2(*(np.roll(O,-1,0)-O).T[::-1]));d=np.abs(np.angle(np.exp(1j*(e-np.roll(e,1)))));w=sum(np.roll(d,k) for k in(-2,-1,0,1,2));pk=[]
    for q in np.argsort(-w):
        if all(min((q-e)%N,(e-q)%N)>=6 for e in pk):pk.append(int(q))
        if len(pk)==4:break
    return sorted(pk)
PK=corners(O);MK=sorted({(e+a)%N for e in PK for a in(-2,2)})
# one more knife mark on each long side
for a,b in list(zip(MK,MK[1:]+[MK[0]+N])):
    if b-a>=7:MK.append(((a+b)//2+int(rng.integers(-1,2)))%N)
MK=sorted(set(MK));JO=rng.normal(0,.055,N);JD=rng.uniform(-.09,.12,N)
def cut(P,j=0):
    Q=P.copy()
    for a,b in zip(MK,MK[1:]+[MK[0]+N]):
        A=P[a%N]+nO[a%N]*j*JO[a%N];C=P[b%N]+nO[b%N]*j*JO[b%N]
        for c in range(a,b+1):t=(c-a)/(b-a);Q[c%N]=A*(1-t)+C*t
    return Q
def lin(x):
    y=x.copy()
    for a,b in zip(MK,MK[1:]+[MK[0]+N]):
        for c in range(a,b+1):t=(c-a)/(b-a);y[c%N]=x[a%N]*(1-t)+x[b%N]*t
    return y
on=lambda t:O+(B-O)*t
back=lambda P,d:np.c_[P[:,0],YF(P)+d,P[:,1]]
jd=lin(JD)
def cup():
    e=.26;Fr=cut(on(e),1)
    in_=lambda P,k:P+(B-P)*k
    return np.array([back(B+nB*.03,4.1),back(B,1.0),back(B+nB*.03,.52),back(B+nB*.26,.12),back(in_(Fr,.24+.05*jd[:,None]/.1),.08),back(Fr,.40+jd),back(Fr,1.50+.6*jd),back(in_(Fr,.17),1.68+.6*jd),back(in_(Fr,.22),4.3),back(in_(Fr,.70),4.3)])
def frames(C,out):
    T=nz(np.gradient(C,axis=0));Nn=nz(out-T*(T*out).sum(1)[:,None]);return T,np.cross(Nn,T),Nn
def flat(C,Bw,Nn,w,t):
    """flat rubber band: rows along, a rounded box across"""
    pr=np.array([(-.90,1),(-.3,1.06),(.3,1.06),(.90,1),(1,.0),(.90,-1),(0,-1),(-.90,-1),(-1,0)]);pr=np.r_[pr,pr[:1]]
    return np.array([C[i]+np.outer(pr[:,0]*w[i],Bw[i])+np.outer(pr[:,1]*t[i],Nn[i]) for i in range(len(C))])
def coil(at,turns,s0,pitch,a,b,ra=.23,rb=.13,seg=12,sides=6):
    """a flat strip wound around a band; at(s) gives middle, width way, outside way, along"""
    n=int(turns*seg)+1;th=np.linspace(0,turns*2*np.pi,n)+.9;P=[];A=[]
    for h in th:
        c,bw,nn,t=at(s0+pitch*(h-.9)/2/np.pi+.05*np.sin(h*1.7));ca,sa=np.cos(h),np.sin(h);q=2/3.2;x=np.sign(ca)*abs(ca)**q*a;y=np.sign(sa)*abs(sa)**q*b;P.append(c+bw*x+nn*y);A.append(t)
    P=np.array(P);A=np.array(A);d=nz(np.gradient(P,axis=0));A=nz(A-d*(A*d).sum(1)[:,None]);U=np.cross(d,A);k=np.linspace(0,2*np.pi,sides+1);return np.array([P[i]+np.outer(np.cos(k)*ra,A[i])+np.outer(np.sin(k)*rb,U[i]) for i in range(n)])
def tail(p,way,out,L,w=.24,t=.10):
    C=np.array([p+way*L*q+out*(.12+.06*np.sin(q*2.4)) for q in np.linspace(-.25,1,5)]);T,Bw,Nn=frames(C,np.tile(out,(5,1)));g=flat(C,Bw,Nn,np.array([w*.8,w,w,w*1.1,w*1.15]),np.full(5,t));return np.concatenate([g,g[-1:]*0+g[-1].mean(0)])
def knot(p,ax,u,o,r=(.36,.27,.24)):
    k=np.linspace(0,2*np.pi,9);v=np.linspace(.12,np.pi-.12,6);return np.array([p+ax*r[0]*np.cos(a)+np.outer(np.cos(k)*np.sin(a)*r[1],u)+np.outer(np.sin(k)*np.sin(a)*r[2],o) for a in v])
G=[]                                    # name, grid (rows, columns, 3), kind
c=cup();c=np.concatenate([c,c[:,:1]],1);G.append(('cup_l',c,'wood'));c2=c.copy()
c2=c*[-1,1,1];G.append(('cup_r',c2,'wood'))
# side band: out of the slot in the cup, along the temple, under the hair
a=np.array([[10.5,YF(np.array([[10.5,147.9]]))[0]+1.05,147.9],[11.7,-12.3,147.7],[12.05,-10.0,147.0],[11.9,-7.5,146.05],[11.7,-4.8,145.0],[11.3,-2,143.9],[10.4,.8,142.9]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];CS=CubicSpline(s,a)
def at(x,o=0):
    x=np.clip(x,0,s[-1]);p=CS(x);t=nz(CS(x,1));n=nz(np.array([p[0],min(p[1]*.30,0),0]));n=nz(n-t*(t@n));return p+n*o,np.cross(n,t),n,t
def band(x0,x1,n,w,t,o=0):q=[at(x,o) for x in np.linspace(x0,x1,n)];return flat(np.array([k[0] for k in q]),np.array([k[1] for k in q]),np.array([k[2] for k in q]),w,t)
side=[('band',band(0,s[-1],13,np.interp(np.linspace(0,1,13),[0,.16,.24,.4,1],[.98,.86,.86,1.12,1.12]),np.full(13,.13)),'rub'),
 ('fold',band(.2,4.15,7,np.array([.95,.90,.80,.80,.92,.98,1.0]),np.array([.12,.12,.12,.12,.12,.12,.10]),.25),'rub'),
 ('wind',coil(lambda x:at(x,.12),3.15,2.05,.44,.98,.40),'rub')]
q=at(2.55,.62);side+=[('knot',knot(q[0]+q[1]*.10,q[1],q[3],q[2]),'rub'),('tail1',tail(q[0]+q[1]*.25,nz(q[1]*.42+q[3]*.9),q[2],.95),'rub'),('tail2',tail(q[0]-q[1]*.05,nz(-q[1]*.30+q[3]*.95),q[2],.72),'rub')]
# nose bridge: two layers of band, pinched and wound in the middle
x=np.linspace(-2.9,2.9,11);zb=149.75;yb=YF(np.array([[2.4,zb]]))[0]+.95;Cb=np.c_[x,yb-.28*(1-(x/2.9)**2),zb-.02*x*x];w=.56+.42*np.clip(np.abs(x)/2.2,0,1)**1.4;up=np.tile([0,-1.,0],(11,1));T,Bw,Nn=frames(Cb,up)
mid=[('bridge',flat(Cb+Nn*.13,Bw,Nn,w,np.full(11,.12)),'rub'),('bridge2',flat(Cb-Nn*.13,Bw,Nn,w*1.04,np.full(11,.12)),'rub'),('wind2',coil(lambda x:(np.array([x,yb-.28,zb]),np.array([0,0,1.]),np.array([0,-1.,0]),np.array([1.,0,0])),4.15,-.86,.42,.68,.40),'rub')]
p=np.array([.12,yb-.28-.56,zb+.05]);mid+=[('knot2',knot(p,np.array([.35,0,.94]),np.array([.94,0,-.35]),np.array([0,-1.,0])),'rub'),('tail3',tail(p,nz(np.array([.62,0,.78])),np.array([0,-1.,0]),1.0),'rub'),('tail4',tail(p,nz(np.array([-.45,0,-.9])),np.array([0,-1.,0]),.85),'rub')]
G+=side+mid
# ---- places in the picture: every grid is one strip
def size(g):u=np.linalg.norm(np.diff(g,axis=1),axis=2).sum(1).mean();v=np.linalg.norm(np.diff(g,axis=0),axis=2).mean(1);return u,np.r_[0,np.cumsum(v)]
CH={};y=x0=h=0;PAD=8
for nm,g,k in sorted(G,key=lambda q:-min(size(q[1])[0] if q[2]=='wood' else 99,size(q[1])[1][-1] if q[2]=='wood' else size(q[1])[0])):
    if k!='wood':g=g.transpose(1,0,2)
    u,v=size(g);sc=min(SC,(PX-2*PAD)/u);w_,h_=int(u*sc),int(v[-1]*sc)
    if x0+w_+2*PAD>PX:y+=h+2*PAD;x0=h=0
    CH[nm]=(x0+PAD,y+PAD,w_,h_,g,v/v[-1],sc,k);x0+=w_+2*PAD;h=max(h,h_)
print('picture used',(y+h+PAD)/PX);assert y+h+PAD<=PX
# ---- mesh with hard and soft edges
ALL=dict(p=[],n=[],u=[],i=[]);cnt=0
def add(nm,g,uv,flip):
    """g rows x columns; normals are shared only where faces meet at less than 34 degrees"""
    global cnt;R,Cc=g.shape[:2];key=lambda q:tuple(np.round(q,4));fs=[];at_={}
    for r in range(R-1):
        for q in range(Cc-1):
            v=[(r,q),(r,q+1),(r+1,q+1),(r+1,q)];P=[g[a] for a in v];n=np.cross(P[2]-P[0],P[3]-P[1]);l=np.linalg.norm(n)
            if l<1e-6:continue
            f=(v,n/l,l);fs.append(f)
            for a in v:at_.setdefault(key(g[a]),[]).append(f)
    mid=g.reshape(-1,3).mean(0);sg=-1 if flip else 1;seen={}
    for v,n,l in fs:
        ids=[]
        for a in v:
            m=nz(sum(f[1]*f[2] for f in at_[key(g[a])] if f[1]@n>.83))*sg;k=(a,tuple(np.round(m,2)))
            if k not in seen:seen[k]=cnt;cnt+=1;ALL['p'].append(g[a]);ALL['n'].append(m);ALL['u'].append(uv[a])
            ids.append(seen[k])
        for t in((0,1,2),(0,2,3)):
            t=[ids[z] for z in t];P=[ALL['p'][z] for z in t]
            if np.linalg.norm(np.cross(P[1]-P[0],P[2]-P[0]))>1e-7:ALL['i']+=t[::-1] if flip else t
for nm,(X0,Y0,w_,h_,g,v,sc,k) in CH.items():
    uv=np.stack(np.meshgrid(np.linspace(0,1,g.shape[1])*w_+X0,v*h_+Y0),-1)/PX
    def vol(g):
        a,b,c_,d=g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1];m=g.reshape(-1,3).mean(0);return (np.cross(c_-a,d-b)*((a+c_)/2-m)).sum()
    # outside of a cup: judge by the wall, of a band by its own middle line
    if k=='wood':q=g[5:7];n=np.cross(q[1,1:]-q[0,:-1],q[1,:-1]-q[0,1:]);f=(n*((q[0,1:]+q[0,:-1])/2-q.reshape(-1,3).mean(0))).sum()<0
    else:
        ax=g[:-1].mean(0);n=np.cross(g[1:,1:]-g[:-1,:-1],g[1:,:-1]-g[:-1,1:]);f=(n*((g[1:,1:]+g[:-1,:-1])/2-((ax[1:]+ax[:-1])/2)[None])).sum()<0
    add(nm,g,uv,f)
    if nm in[q[0] for q in side]:add(nm,g*[-1,1,1],uv,not f)
print('triangles',len(ALL['i'])//3,'points',cnt)
# ---- paint
def field(X,s,seed,G_=(.10,.10,.10)):
    lo=X.reshape(-1,3).min(0)-.6;G_=np.array(G_);sh=np.ceil((X.reshape(-1,3).max(0)-lo)/G_).astype(int)+3;z=nd.gaussian_filter(np.random.default_rng(seed).standard_normal(sh),np.array(s)/G_);return nd.map_coordinates(z/z.std(),((X-lo)/G_).reshape(-1,3).T,order=1).reshape(X.shape[:-1])
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
pic=np.zeros((PX,PX,3));pic[:]=(60,48,36);hei=np.zeros((PX,PX));rou=np.full((PX,PX),180.)
for ci,(nm,(X0,Y0,w_,h_,g,v,sc,k)) in enumerate(CH.items()):
    E=PAD-1;cc,rr=np.meshgrid((np.arange(-E,w_+E)+.5)/w_,(np.arange(-E,h_+E)+.5)/h_)
    if k=='wood':cc=cc%1
    cc=cc.clip(0,1);rr=rr.clip(0,1);ri=np.interp(rr,v,np.arange(len(v)));co=cc*(g.shape[1]-1)
    X=np.stack([nd.map_coordinates(g[...,q],[ri,co],order=1) for q in range(3)],-1);cm=lambda b:(rr-v[b])*h_/sc          # distance from an edge of the strip in cm
    if k=='wood':
        sd=40+ci;Z=X*[np.sign(X[...,0].mean()),1,1]+[0 if ci==0 else 7.3,0,0 if ci==0 else 2.1]
        w1=field(X,(2.6,1.0,.8),sd);w2=field(X,(1.1,.35,.22),sd+1);kn=np.array([8.7,0,151.0]) if ci==0 else np.array([4.6,0,145.7]);dk=np.sqrt(((np.abs(X[...,0])-kn[0])/1.35)**2+(X[...,2]-kn[2])**2);bump=.85*np.exp(-(dk/.75)**2)
        d=np.hypot(Z[...,1]+7,Z[...,2]-139.5)+.22*w1+.05*w2+bump*np.sign(Z[...,2]-kn[2]+.01);f=d/.62;q=f%1;ringid=np.floor(f).astype(int);amp=np.random.default_rng(5).uniform(.45,1,400)[ringid%400]
        tone=1-.13*amp*sm((q-.45)/.30)-.12*amp*sm((q-.80)/.05)*(1-sm((q-.95)/.05))
        fib=field(X,(1.5,.05,.035),sd+2,(.25,.04,.03));tone*=1+.022*np.clip(np.round(fib*1.3)/1.3,-2,2)
        # flats of the knife: each cut has its own even tone
        seg=np.searchsorted(MK,np.floor(co+1e-6).astype(int)%N,side='right');rw=np.floor(ri).astype(int).clip(0,len(v)-2);r_=np.random.default_rng(sd+3).normal(0,.055,(len(MK)+2,12));tone*=1+r_[seg%len(MK),rw]*np.isin(rw,(4,5,6,7))
        pat=field(X,(.9,.5,.45),sd+4);tone*=1+.05*(sm((pat-.35)/.10)-sm((-pat-.55)/.10))
        c=np.array([146,97,55.])*tone[...,None]**np.array([.92,1.06,1.25]);c+=(np.array([158,90,45.])-c)*(.35*sm((field(X,(1.6,1,1),sd+5)-.7)/.8))[...,None]
        kk=sm((.42-dk)/.10)*(rw>=3)*(rw<=5);c=c*(1-.42*kk[...,None])+np.array([112,64,36.])*.42*kk[...,None];c*=(1-.25*np.exp(-((dk-.44)/.05)**2)*(rw>=3)*(rw<=5))[...,None]
        # pale fresh wood on every sharp edge, worn unevenly
        wob=.6+.55*sm((field(X,(.5,.5,.5),sd+6)+.6)/1.4);ed=np.zeros_like(rr)
        for b,wd in((3,.045),(4,.075),(5,.085),(6,.06)):ed=np.maximum(ed,np.exp(-(cm(b)/(wd*wob))**2)*np.clip(wob,0,1))
        for m_ in MK:dx=np.abs((co-m_+N/2)%N-N/2)*w_/sc/N;ed=np.maximum(ed,.75*np.exp(-(dx/(.05*wob))**2)*np.isin(rw,(4,5)))
        c+=(np.array([205,156,101.])-c)*(.72*ed)[...,None]
        # soft dark where parts meet: inside wall, under the ledge, at the glass, at the rubber
        ao=1-.62*(ri<1)*sm((1-ri)*1.6)-.45*np.exp(-(cm(1)/.16)**2)-.40*np.exp(-(cm(7)/.13)**2)*(ri>6.5)-.30*sm((ri-7.2)/1.0)
        for ctr,ax_ in((at(.62)[0],(1.4,.42,1.15)),(np.array([2.55,yb,zb]),(.9,.50,1.15))):
            e=np.sqrt((((np.abs(X[...,0])-ctr[0])/ax_[0])**2+((X[...,1]-ctr[1])/ax_[1])**2+((X[...,2]-ctr[2])/ax_[2])**2));ao-=.60*sm((1.35-e)/.55)*(ri>4.6)
        ao=ao.clip(.16,1)
        # a few cuts of the knife that went too far
        nick=np.zeros_like(rr)
        for _ in range(15):
            a0=r2=np.random.default_rng(sd*50+_);u0=a0.uniform();r0=a0.choice([3.4,3.7,4.5,5.4,5.7]);an=a0.uniform(-.9,.9);L=a0.uniform(.18,.42);px=((cc-u0+.5)%1-.5)*w_/sc;py=(rr-np.interp(r0,np.arange(len(v)),v))*h_/sc;al=px*np.cos(an)+py*np.sin(an);ac=-px*np.sin(an)+py*np.cos(an);nick=np.maximum(nick,np.exp(-(ac/(.022+.02*(1-(al/L)**2).clip(0)))**2)*sm((1-np.abs(al)/L)*2.5))
        c=c*(1-.42*nick)[...,None];c=c*ao[...,None]**np.array([.88,1.,1.1])
        H=-.016*amp*sm((q-.80)/.05)*(1-sm((q-.95)/.05))-.05*nick+.004*fib+.012*w2*0;ro=172-22*ed+14*(tone<.86)
    else:
        al=cc*w_/sc;ac=rr*h_/sc;sd=80+ci;r2=np.random.default_rng(sd);st=nd.gaussian_filter(r2.standard_normal((h_+2*E,w_+2*E)),(sc*.055,sc*1.3),mode='wrap');st/=st.std();s2=nd.gaussian_filter(r2.standard_normal((h_+2*E,w_+2*E)),(sc*.02,sc*.8),mode='wrap');s2/=s2.std()
        # painted like the bands of the slingshot: even charcoal with long, clear darker and lighter streaks
        c=np.zeros(rr.shape+(3,))+np.array([42,42,44.]);c+=(np.array([26,26,28.])-c)*(.80*sm((st-.55)/.16))[...,None];c+=(np.array([68,69,71.])-c)*(.70*sm((-st-.85)/.16))[...,None];c*=(1+.045*s2)[...,None]
        e=np.zeros_like(rr);flatb=nm[:4] in('band','fold','brid','tail')
        if flatb:
            for b in(0,3,5,7):e=np.maximum(e,np.exp(-(cm(b)/.055)**2))
        else:
            ph=rr*2*np.pi;e=.75*np.exp(-((np.sin(ph)-1)/.16)**2)
        c+=(np.array([94,95,98.])-c)*(.55*e*(.6+.4*sm((s2+1)/2)))[...,None];ao=np.ones_like(rr)
        if not flatb:ao-=.45*sm((.15-np.sin(ph))/.9)
        if nm in('band','fold'):
            sx=al if nm=='band' else al+.2;ao-=.62*np.exp(-((sx-2.6)/.95)**4)+.40*sm((1.0-sx)/.6)
            if nm=='band':ao-=.35*np.exp(-((sx-4.25)/.16)**2)
        if nm[:4]=='brid':ao-=.60*np.exp(-((al-w_/sc/2)/1.05)**4)+.35*sm((.75-np.minimum(al,w_/sc-al))/.4)
        c*=ao.clip(.25,1)[...,None];H=.010*st+.004*s2;ro=128+16*sm((st-.4)/.3)-18*e
    ys=slice(Y0-E,Y0+h_+E);xs=slice(X0-E,X0+w_+E);pic[ys,xs]=c;hei[ys,xs]=H;rou[ys,xs]=ro
from PIL import Image
out=sys.argv[3]+'/';hh=nd.gaussian_filter(hei,1.0);gy,gx=np.gradient(hh*SC*1.0);n=nz(np.stack([-gx,-gy,np.ones_like(gx)],-1))
sv=lambda a,f:Image.fromarray(a.clip(0,255).round().astype(np.uint8)).resize((1024,1024),Image.LANCZOS).save(out+f,optimize=True)
sv(pic,'gog_c.png');sv(n*127.5+127.5,'gog_n.png');sv(np.repeat(rou[...,None],3,2),'gog_r.png')
# ---- the old pieces leave the hero, the glass outline stays. The ribbon now starts under the thinner band, and the scalp at the temple takes the tone of the skin beside it
J=json.load(open(sys.argv[1]));part=np.array(J['part']);v=dec(J['v'],np.float32).reshape(-1,3)
for z0,mv in((144.6,(.55,-.15,1.9)),(143.16,(.18,0,.45))):
    m=(part=='ribbon')&(np.abs(v[:,2]-z0)<.02);assert m.sum()>10;v[m]+=np.array(mv)*np.c_[np.sign(v[m,0]),np.ones((m.sum(),2))]
J['v']=enc(v);f=out+'a.png';A=np.asarray(Image.open(f).convert('RGB')).astype(int).copy();m=np.abs(A-[149,101,64]).max(2)<5;A[m]=[173,118,73];print('scalp dots',m.sum());Image.fromarray(A.astype(np.uint8)).save(f,optimize=True)
T=dec(J['T'],np.uint16);old=np.isin(part[T.reshape(-1,3)],('gasket','frame','bridge','strap_g')).all(1);keep=np.repeat(~old,3);g2=[];o=0
for a,b,nm in J['grp']:k=int(keep[a:a+b].sum());g2.append([o,k,nm]);o+=k
J['T']=enc(T[keep]);J['grp']=g2;J['gog']=dict(p=enc(np.array(ALL['p'],np.float32)),n=enc(np.array(ALL['n'],np.float32)),u=enc(np.array(ALL['u'],np.float32)),i=enc(np.array(ALL['i'],np.uint16)))
json.dump(J,open(sys.argv[2],'w'));print('old triangles out',old.sum(),'groups',g2)
