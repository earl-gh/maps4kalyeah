"""wearkit: hair and cloth for a hero, on the same base as propkit (grids, paint, checks). Units cm, z up, front -y, left +x.
from wearkit import *
  s=Skull.of(points,center)  or  Skull.egg((0,0,146),(8.4,9.6,10.4))          the head the hair grows on
  p=Wear(seed=3); hair(p,s,style='crop')                                       streams from the whorl, the parting or the hairline
  G=drape(form,z0,z1,'jersey',ease=1.12); p.add('shirt',shell(G,'jersey'),'jersey',**stitch(G,'jersey'))
  p.save('out')                                                                paint, numbers, then look.js"""
from propkit import *
import propkit as _k
from scipy.interpolate import RBFInterpolator
# ================================================================ hair
class Skull:
    """a head as distance from its middle for every direction"""
    def __init__(s,c,f):s.c=np.array(c,float);s.f=f
    @classmethod
    def egg(k,c,r):r=np.array(r,float);return k(c,lambda d:1/np.linalg.norm(d/r,axis=-1))
    @classmethod
    def of(k,P,c,smooth=.4):
        """from the points of a real head: skin above the ears and the nape, or the scalp part"""
        d=np.asarray(P,float)-c;r=np.linalg.norm(d,axis=1);u=d/r[:,None];_,i=np.unique(u.round(2),axis=0,return_index=True);g=RBFInterpolator(u[i],r[i],neighbors=24,smoothing=smooth,kernel='linear');return k(c,lambda x:g(x.reshape(-1,3)).reshape(x.shape[:-1]))
    def height(s,p):d=p-s.c;r=np.linalg.norm(d,axis=-1);return r-s.f(d/np.maximum(r,1e-9)[...,None])
    def at(s,d,h=0.):d=nz(np.asarray(d,float));return s.c+d*(s.f(d)+h)[...,None]
    def out(s,p):
        """direction out of the skin"""
        d=nz(p-s.c);a=nz(np.cross(d,V(.31,.52,.79)));b=np.cross(d,a);e=.06;P=lambda q:s.at(q);return nz(np.cross(P(d+e*a)-P(d-e*a),P(d+e*b)-P(d-e*b)))*np.sign((np.cross(a,b)*d).sum(-1,keepdims=True))
def way(az,el):
    """az 0 is the front, 90 his left. el 90 is the top"""
    a,e=np.broadcast_arrays(np.radians(az),np.radians(el));return np.stack([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)],-1)
def hairline(az,front=34,temple=8,ear=-12,nape=-46):
    """lowest hair for a direction, in degrees above the middle of the head"""
    a=np.abs((np.asarray(az,float)+180)%360-180);return np.interp(a,[0,32,52,72,100,125,150,180],[front,front-3,temple+6,temple-6,ear,ear-10,nape+4,nape])
SX=np.array([-1,-.8,-.4,0,.4,.8,1,.55,-.55,-1]);LENS=np.array([-.10,.38,.80,1,.80,.38,-.10,-.5,-.5,-.10])
def strip(C,out,wl,wr,d,ridge=0.,free=None,gl=.15,gr=.15):
    """closed stream of hair round a middle line. wl, wr: half width left and right, d: thickness, one number per point. gl, gr: how deep the groove on the left and right side is, as part of the thickness. free 0: a plate, it lies flush with its neighbour and only a shallow groove is left. free 1: a point of its own, rounded with a ridge"""
    T,B,N=frames(C,out);f=(np.ones(len(C)) if free is None else np.asarray(free,float))[:,None];X=np.broadcast_to(SX,(len(C),len(SX))).copy();X[:,3]+=ridge*f[:,0];x=X*np.where(X<0,wl[:,None],wr[:,None]);g=np.where(SX<0,gl,gr)*np.abs(SX)**3;h=np.where(np.arange(10)%9<7,1-g,-.4)*(1-f)+LENS*f;G=C[:,None]+B[:,None]*x[...,None]+N[:,None]*(h*d[:,None])[...,None]
    e=np.repeat(C[:1,None],len(SX),1);z=np.repeat(C[-1:,None],len(SX),1);return np.concatenate([e,G,z])
def lock(P,w,d=None,s=None,out=None,n=12,ridge=.15):
    """one stream by hand: points from root to tip, half width w. It starts slim under the others and ends in a point"""
    C=line_(P,n);q=np.linspace(0,1,n);W=np.interp(q,[0,.25,.6,.85,1],[.45,.9,1,.6,.03])*w;O=s.out(C) if out is None else np.broadcast_to(np.asarray(out,float),C.shape);return strip(C,O,W,W,W*(d or .5),ridge)
def flow(s,d,head,L,near=1.,rise=.27,hang=.3,comb=None,line=hairline,extra=3.,lift=0.,free=0.,step=.35,most=60.):
    """the way of one stream: it leaves the skin at a low angle (rise .27 is 15 degrees), follows the head, goes on for extra cm behind the hairline, then hangs. L None: as long as the way to the hairline plus extra"""
    p=s.at(d,-.35);T=np.array(head,float);P=[p];x=0;past=None
    while x<(L if L else most):
        u=nz(p-s.c);N=s.out(p);az=np.degrees(np.arctan2(u[0],-u[1]));el=np.degrees(np.arcsin(np.clip(u[2],-1,1)));G=V(0,0,-1);fall=(el<4 and hang>.8) or (el<-8 and past is not None);t=T-N*((min(T@N,0) if fall else T@N)*(1-free));t=nz(t)      # below the widest place it falls free and does not wrap round the chin
        t=nz(t+(G-N*(G@N)*(1-free))*(hang if fall else min(hang,.12)*.35)*step+(0 if comb is None else np.array(comb(az,el),float)*step));T=nz(t*[.80,.80,1]) if fall and hang>.8 else t;p=p+T*step;x+=step
        if past is None and el<line(az):past=x
        want=min(-.35+rise*x,near)+(lift*(x/L)**2.2 if L else lift*min(max(x-1.,0),7.)**1.35/6);h=s.height(p)
        if past is None or h<want:p=p+s.out(p)*(want-h)*(1 if h<want else 0 if fall else .6)
        P.append(p)
        if not L and past is not None and x>past+extra:break
    P=np.array(P);k=np.exp(-((np.arange(len(P))[:,None]-np.arange(len(P))[None])*step/.9)**2/2);k/=k.sum(1,keepdims=True);S=k@P;S[0]=P[0];S[-1]=P[-1];return S
def even(P,n):x=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];q=np.linspace(0,x[-1],n);return np.stack([np.interp(q,x,P[:,k]) for k in range(3)],1),x[-1]
def around(a,b,n,r,wide=2.5,jit=.8):
    """starts in one closed line round a parting from a (front end) to b (the whorl). a equal to b is a whorl. The whole back of the head hangs on the whorl end, so that end gets almost half of the streams. Uneven gaps, because real streams are not equal"""
    a,b=nz(a),nz(b);L=np.linalg.norm(b-a);R=np.radians(wide);g=r.uniform(1-jit,1+jit,n);t=np.cumsum(g)/g.sum();o=[]
    if L<1e-3:
        e=nz(np.cross(b,V(1,0,0)));f=np.cross(b,e)
        for q in t*2*np.pi:h=f*np.cos(q)+e*np.sin(q);o.append((nz(b+h*R),h))
        return o
    m=nz(a+b);e=nz(b-a);f=np.cross(m,e);back=.45;front=.10;side=(1-back-front)/2
    for q in t:
        if q<side:o.append((nz(a+(b-a)*q/side+f*R),nz(f+e*.35*(2*q/side-1))))
        elif q<side+back:w=(q-side)/back*np.pi;h=f*np.cos(w)+e*np.sin(w);o.append((nz(b+h*R),h))
        elif q<2*side+back:x=1-(q-side-back)/side;o.append((nz(a+(b-a)*x-f*R),nz(-f+e*.35*(2*x-1))))
        else:w=(q-2*side-back)/front*np.pi;h=-f*np.cos(w)-e*np.sin(w);o.append((nz(a+h*R),h))
    return o
def cap(s,line=hairline,h=.35,cols=36,rows=12):
    """closed dark layer under the locks. No scalp shows between them. The edge turns into the skin"""
    az=np.linspace(0,360,cols+1);lo=line(az);R=[np.repeat(s.at(way(0,90),h)[None],cols+1,0)]
    for q in np.linspace(0,1,rows+1)[1:]:R.append(s.at(way(az,90+(lo-90)*q),h*(1 if q<1 else .7)))
    R+=[s.at(way(az,lo-1.5),-.25),s.at(way(az,lo+4),-1.1),np.repeat(s.at(way(0,30),-4)[None],cols+1,0)];return np.array(R)
# near: thickness of the hair mass. extra: cm behind the hairline, front, side, back. n: streams of the base layer and of the upper layer. split: length of the free points
STYLE=dict(
 crop =dict(n=(20,5),mass=(3,5),near=1.4,extra=(2.8,2.2,2.6),hang=.10,split=(3.,5.5),lift=.0,swirl=.8,stray=5),
 swept=dict(n=(20,6),mass=(3,6),near=1.6,extra=(2.8,2.6,2.8),hang=.12,split=(3.5,6.),lift=.0,swirl=.4,stray=5),
 bob  =dict(n=(20,5),mass=(3,6),near=1.7,extra=(3.0,8.,8.),hang=.9,split=(3.5,6.),lift=.0,swirl=.2,stray=5),
 long =dict(n=(20,5),mass=(3,6),near=1.7,extra=(3.0,20.,22.),hang=.95,split=(6.,11.),lift=.0,swirl=.2,stray=5),
 spiky=dict(n=(18,0),mass=(2,4),near=1.3,extra=(2.,2.4,2.8),hang=.05,split=(4.,7.),lift=.35,swirl=.8,stray=4))
def hair(p,s,style='crop',whorl=(20,62),part=None,turn=1.,line=hairline,color=(61,37,26),comb=None,parts=None,seed=None,**over):
    """hair as streams. Every stream starts at the whorl, at the parting or at the hairline and runs without a break to its point. Nothing starts in the middle of the head.
    whorl: (az, el) of the crown. part: (az, el) of the front end of a parting, None is no parting. comb(az,el): a wished pull as a vector. parts: streams by hand, (points, half width)"""
    o=dict(STYLE[style]);o.update(over);r=np.random.default_rng(p.seed if seed is None else seed);W=way(180-abs(whorl[0]) if whorl[0]>=0 else -(180-abs(whorl[0])),whorl[1]);A=W if part is None else way(*part);kw=dict(center=s.c,base=color);p.add('cap',cap(s,line,h=.12),'hair',root=1.,**kw);p.locks=[];p.skull=s;num=[0]
    def put(P,wl,wr,d,ridge,kind,free=None,g=(.15,.15)):
        P=np.array(P);p.add(f'lock{num[0]}',strip(P,s.out(P),wl,wr,d,ridge,free,*g),'hair',**kw);p.G[-1]['ao']=.45;x=np.linalg.norm(np.diff(P,axis=0),axis=1).sum();p.locks.append(dict(C=P,w=float(max((wl+wr)/2)),L=x,size=kind,name=f'lock{num[0]}'));num[0]+=1
    def ex(az):a=abs((az+180)%360-180);return float(np.interp(a,[0,45,80,120,180],[o['extra'][0],o['extra'][0]*.9,o['extra'][1],o['extra'][1],o['extra'][2]]))
    def masses(n,lo,hi):
        g=[]
        while len(g)<n:g+=[len(set(g))]*int(r.integers(lo,hi+1))
        return np.array(g[:n])
    def bundle(St,near,kind,cut=None,closed=True,lift=0.,free=0.,L=None,slim=1.16):
        """a row of streams side by side. The width comes from the neighbours, so they touch until the points begin"""
        F=[];n=len(St);big=masses(n,*o['mass']);high=np.array([(k%2)*.38+r.uniform(0,.12) for k in range(big.max()+1)])      # a mass is three to seven streams at one height; the next mass lies over or under it
        for d,h in St:
            sw=np.cross(W,d)*-turn*o['swirl'];q=nz(d*1.);az=np.degrees(np.arctan2(*(nz(h+q)*[1,-1,1])[:2]));e=ex(az)*r.uniform(.74,1.3)
            f=flow(s,d,nz(np.array(h)+sw),None if L is None else L*r.uniform(.62,1.2),near+high[big[len(F)]],hang=o['hang'],comb=comb,line=line,extra=e,lift=lift*r.uniform(.6,1.4),free=free,rise=.27 if not lift else .5)
            if cut:f=f[:max(int(len(f)*r.uniform(*cut)),12)]
            F.append(f)
        n=len(F);gr=masses(n,1,3)                                                       # at the ends one to three neighbours lean together and leave a gap to the next ones
        E=[even(f,max(9,min(18,int(len(f)*.35/1.5)))) for f in F]
        gd=np.array([.42 if big[k]!=big[(k+1)%n] else r.choice([.02,.03,.12,.26],p=[.35,.25,.25,.15]) for k in range(n)])      # most borders inside a mass cannot be seen, a few are a soft groove, between two masses it is deep
        for i,(C,Lc) in enumerate(E):
            T,B,N=frames(C,s.out(C));x=np.linspace(0,Lc,len(C));wd=[]
            for k,sg in((i-1,-1),(i+1,1)):
                if not closed and not 0<=k<n:wd.append(np.full(len(C),1.));continue
                Q=F[k%n];dv=Q[None]-C[:,None];dist=np.linalg.norm(dv-T[:,None]*(dv*T[:,None]).sum(-1,keepdims=True)*0,axis=2).min(1);wd.append(np.clip(dist/2,.10,4.6))
            sd=np.sign(((F[(i+1)%n][len(F[(i+1)%n])//2]-C[len(C)//2])@B[len(C)//2]));L_,R_=(wd if sd>0 else wd[::-1]);sp=min(r.uniform(*o['split']),Lc*.36);q=np.clip((Lc-x)/sp,0,1);tp=np.where(q<1,q**.8*(1.12-.12*q),1.);tp[-1]=.015;mid=np.where(gr==gr[i])[0].mean()-i;hook=(mid*sd*.95+r.normal(0,.3))*(1-q)**1.4;bend=r.normal(0,.28)*np.sin(np.pi*x/Lc*r.uniform(1,1.8));C=C+B*(hook*np.minimum((L_+R_)/2,1.5)+bend*(1-q)**.5)[:,None]
            L_,R_=(np.minimum(nd.gaussian_filter1d(a,1.),4.4)*slim*tp for a in(L_,R_));w=(L_+R_)/2;fr=np.clip(1-q,0,1)**.7;put(C,L_,R_,np.clip(np.where(fr>0,np.minimum(w*.6,.75),.75)*(.35+.65*sm(x/5)),.02,.9),r.uniform(-.3,.3),kind,free=fr,g=(gd[i-1],gd[i]) if sd>0 else (gd[i],gd[i-1]))
            if Lc>7 and w.max()>.95 and r.random()<.4:                                    # the end splits: a slimmer point leaves the stream and goes its own way
                a=min(int(len(C)*.74),len(C)-4);D=C[a:]+B[a:]*(np.linspace(0,1,len(C)-a)**1.3*r.choice([-1,1])*w.max()*1.0)[:,None]-N[a:]*.12;D=even(D,8)[0];u=np.linspace(0,1,8);k_=np.interp(u,[0,.3,.6,1],[.5,.62,.45,.015])*w.max();put(D,k_,k_,k_*.6,r.uniform(-.3,.3),'point')
    if style!='spiky':
        bundle(around(A,W,o['n'][0],r,wide=1.2),o['near'],'stream')
        if o['n'][1]:St=around(A,W,20,r,wide=.7);k=int(r.integers(0,20));bundle([St[(k+i)%20] for i in range(o['n'][1])],o['near']+.55,'upper',closed=False)
    else:
        for k,(up_,m,L) in enumerate(((0,12,s.at(V(0,0,1),0)[2]*0+1.9*np.linalg.norm(s.at(V(0,0,1),0)-s.c)),)):                 # one row of long streams from the hairline up and back over the top; the ends are not equal and rise
            wd_=80-22*k;az=np.linspace(-wd_,wd_,m)+r.normal(0,wd_/m*.35,m);St=[]
            for a in az:
                d=way(a,float(line(a))+up_+r.uniform(-.5,3.5));N=s.out(s.at(d));h=V(np.sin(np.radians(a))*.35+r.normal(0,.16),.7,1.);St.append((d,nz(h-N*(h@N)*.75)))
            bundle(St,1.2,'stream',closed=False,lift=o['lift']*(15-5*k),free=0.,L=L,slim=1.3)
        St=[q for q in around(W,W,o['n'][0],r) if nz(q[1])@V(0,-1,0)<.35];bundle(St,o['near'],'stream',lift=o['lift']*.5,closed=False)
        St=[q for q in around(W,W,14,r) if nz(q[1])@V(0,-1,0)>.1];bundle(St,o['near'],'stream',lift=o['lift']*.5,cut=(.42,.6),closed=False)      # in front of the crown they are short and go under the tips of the front rows
        St=[q for q in around(W,W,10,r,wide=.8) if nz(q[1])@V(0,-1,0)<.6];bundle(St,o['near']+.3,'upper',lift=o['lift']*3.2,cut=(.42,.62),slim=.8)
    long_=[l for l in p.locks if l['size']=='stream'];                                  # a few thin strays break the outline
    for k in r.choice(len(long_),min(o['stray'],len(long_)),replace=False):
        P=long_[k]['C'];a=int(len(P)*r.uniform(.3,.6));N=s.out(P[a:]);T,B,_=frames(P[a:],N);u=np.linspace(0,1,len(P)-a);D=even(P[a:]+N*(.5+1.7*u**1.6)[:,None]+B*(r.choice([-1,1])*1.9*u**2)[:,None],9)[0];D[0]-=s.out(D[0])*1.1;k_=np.interp(np.linspace(0,1,9),[0,.3,.7,1],[.22,.3,.2,.015]);put(D,k_,k_,k_*.8,0.,'point')
    for q in parts or []:G=line_(np.array(q[0],float),12);u=np.linspace(0,1,12);k_=np.interp(u,[0,.25,.6,.85,1],[.45,.9,1,.6,.03])*q[1];put(G,k_,k_,k_*.5,.15,'hand')
    return p
def line_(P,n):C=line(P,.2);i=np.linspace(0,len(C)-1,n);return np.stack([np.interp(i,np.arange(len(C)),C[:,k]) for k in range(3)],1)
def hair_paint(t,base=(61,37,26),center=(0,0,146),root=0.,shine=.5,ring_=50.,cool=(1.08,1.13,1.20),tips=None):
    """painted as on the VALORANT models: one calm color over the whole mass, slowly darker to the root and a little lighter to the ends (or into a second color, tips), one wide soft shine round the head with a ragged edge, only a few long soft strokes. No stripe for every piece, no fine strands"""
    b=np.array(base,float);X=t.X;d=nz(X-np.array(center));az=np.arctan2(d[...,0],-d[...,1]);el=np.degrees(np.arcsin(np.clip(d[...,2],-1,1)));st=streak(t.shape,t.sc,.55,7.,t.seed);s2=streak(t.shape,t.sc,.22,5.,t.seed+1)
    tone=1-.16*(1-sm(t.al/6))+.10*sm((t.rr-.55)/.45);tone=tone*(1+.045*np.clip(st,-1.5,1.5));tone=tone*(1-.07*sm((s2-1.05)/.25));c=b*np.clip(tone,.74,1.2)[...,None]
    if tips is not None:c=lay(c,np.array(tips,float)*np.clip(tone,.85,1.15)[...,None],sm((t.rr-.45+.05*st)/.4))
    if root:return c*.86,0*st,158+0*st
    e_=el+4.*np.sin(az*3+.6)+6*np.clip(s2,-1.3,1.3);band=sm((e_-ring_+13)/9)*(1-sm((e_-ring_-6)/7));c=lay(c,b*np.array(cool)*1.42+[6,7,9],shine*band*(.75+.25*np.clip(st,-1,1)))
    return c,.008*np.clip(st,-1,1),150-34*band
# ================================================================ cloth
# fold: usual width of one fold in cm. hem: depth. t: thickness of the drawn edge (a real one is 0.05 to 0.1, too thin to read). rows: rows of thread. Sources and how sure each number is: references/hair-cloth-library.md
FABRIC=dict(
 jersey=dict(fold=(4,7),hem=2.0,t=.16,rows=(.35,.95),dash=.32,base=(223,220,212),thread=.90,weave=0,rough=236),
 ribbed=dict(fold=(4,7),hem=1.6,t=.18,rows=(.35,),dash=.30,base=(114,24,26),thread=.86,weave=1,rough=232),
 plain =dict(fold=(5,8),hem=2.5,t=.16,rows=(.25,),dash=.28,base=(77,94,61),thread=.88,weave=0,rough=228),
 denim =dict(fold=(7,11),hem=1.4,t=.24,rows=(.25,),dash=.38,base=(50,67,91),thread=1.9,weave=2,rough=222))
def form(rows):
    """what lies under the cloth: a list of (z, half width, half depth, middle y). Returns a function of z"""
    a=np.array(rows,float);a=a[np.argsort(a[:,0])];return lambda z:[np.interp(z,a[:,0],a[:,k]) for k in(1,2,3)]
def drape(body,z0,z1,fabric='jersey',ease=1.10,cols=72,step=.9,gap=.35,rounds=420,seed=1,flare=0.,open_=0.,legs=None):
    """a tube of cloth from z0 (held) to z1 (free) that hangs once under its weight. ease: length of the cloth round the body against the body itself. flare: extra at the hem. The spare length turns into folds as wide as the fabric wants, nothing is drawn by hand"""
    F=FABRIC[fabric];n=max(int(round(abs(z1-z0)/step)),6)+1;z=np.linspace(z0,z1,n);t=np.linspace(0,2*np.pi,cols+1)[:-1]-np.pi/2;a,b,y=body(z);a,b=a+gap,b+gap;cir=np.array([np.linalg.norm(np.diff(np.stack([A*np.cos(np.r_[t,t[0]]),B*np.sin(np.r_[t,t[0]])],1),axis=0),axis=1).sum() for A,B in zip(a,b)]);q=np.linspace(0,1,n)
    widest=np.maximum.accumulate(cir);want=widest*(1+(ease-1)*sm(q/.18)+flare*q);seg=want/cols;row=abs(z1-z0)/(n-1);r=np.random.default_rng(seed);P=np.stack([a[:,None]*np.cos(t),b[:,None]*np.sin(t)+y[:,None],np.repeat(z[:,None],cols,1)],-1);fw=np.mean(F['fold']);k=max(3,int(round(want.max()/fw/2)))   # a fold is a ridge and the valley beside it
    ph=np.cumsum(r.uniform(.72,1.28,k));ph=ph/ph[-1];u=np.arange(cols)/cols
    warp=np.interp(u,np.r_[0,ph],np.linspace(0,1,k+1));amp=np.interp(u,np.arange(k+1)/k,np.r_[(z_:=r.uniform(.55,1.25,k)),z_[0]]);wave=np.cos(2*np.pi*k*warp)*amp;R=np.stack([np.cos(t),np.sin(t)],-1);P[...,:2]+=R[None]*(wave*(.25+.9*q[:,None])*.55*fw/5)[...,None];
    f_=np.arange(cols//2+1);keep=1-sm((f_-1.25*k)/(1.5*k));keep=keep[None,:,None];top=P[0].copy()
    for it in range(rounds):
        P[1:,:,2]-=.008*np.sign(z0-z1);l=1-it/rounds
        for _ in range(2):
            for o in(0,1):                                                    # round the body: length of the cloth, long and short are both put right
                i=np.arange(o,cols,2);j=(i+1)%cols;d=P[:,j]-P[:,i];L=np.linalg.norm(d,axis=-1,keepdims=True);c=d*(1-seg[:,None,None]/np.maximum(L,1e-6))*.5*.85;P[:,i]+=c;P[:,j]-=c
            for o in(0,1):                                                    # down the thread: never longer
                i=np.arange(o,n-1,2);j=i+1;d=P[j]-P[i];L=np.linalg.norm(d,axis=-1,keepdims=True);c=d*np.maximum(1-row/np.maximum(L,1e-6),(1-row/np.maximum(L,1e-6))*.35);m=(i==0)[:,None,None];P[i]+=np.where(m,0,c*.5);P[j]-=np.where(m,c,c*.5)
        P+=(np.fft.irfft(np.fft.rfft(P,axis=1)*keep,cols,axis=1)-P)*.6                               # bending: the fabric takes no fold narrower than it can
        P[1:-1]+=(.5*(P[2:]+P[:-2])-P[1:-1])*.10
        A,B,Y=body(P[...,2]);A,B=A+gap,B+gap;x=P[...,0]/A;w=(P[...,1]-Y)/B;h=np.sqrt(x*x+w*w);k_=np.maximum(1,1/np.maximum(h,1e-6));P[...,0]*=k_;P[...,1]=Y+(P[...,1]-Y)*k_;P[0]=top
    return np.concatenate([P,P[:,:1]],1)
def lie(G):
    """outside direction of a cloth grid"""
    N=np.cross(np.gradient(G,axis=0),np.gradient(G,axis=1));N[:,0]=N[:,-1]=np.cross(np.gradient(G,axis=0),np.gradient(np.concatenate([G[:,-3:-1],G,G[:,1:3]],1),axis=1)[:,2:-2])[:,0];N=nz(N);m=G.mean(1,keepdims=True);return N*np.sign(((G-m)*N).sum())
def pull(G,at,to,depth=.35,n=5,spread=70,reach=9.):
    """folds of a pull: they start at one point and run out like a fan, strong at the point, gone at reach. at, to: points in space"""
    N=lie(G);n_=G.shape[1]-1;au=np.linalg.norm(np.diff(G,axis=1),axis=2).mean(0);U=np.r_[0,np.cumsum(au)];tot=U[-1];W=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2).mean(1))]      # way along the cloth, never through the body
    f=lambda p:np.unravel_index(np.linalg.norm(G-V(*p),axis=-1).argmin(),G.shape[:2]);(ra,ca),(rt,ct)=f(at),f(to);w=lambda x:(x+tot/2)%tot-tot/2;x=np.broadcast_to(w(U-U[ca]),G.shape[:2]);y=np.broadcast_to((W-W[ra])[:,None],G.shape[:2]);a0=np.arctan2(W[rt]-W[ra],w(U[ct]-U[ca]));a=np.degrees((np.arctan2(y,x)-a0+np.pi)%(2*np.pi)-np.pi);r=np.hypot(x,y)
    wide=r*np.radians(spread)*2/n;k=np.exp(-(a/spread*1.6)**2)*sm((wide-1.4)/2.4)*(1-sm((r-.4*reach)/(.6*reach)))      # a ridge under 1 cm is no fold: it only looks dirty
    R=G+N*(depth*k*np.cos(np.radians(a)*180/spread*n/2))[...,None];R[:,-1]=R[:,0];return R
def squash(G,at,axis=(0,0,1),depth=.45,n=3,tall=5.,wide=60.,seed=1):
    """folds of a bend or of cloth that sits on something: a few that lock into each other, half turns that do not run all round"""
    N=lie(G);at=V(*at);ax=nz(V(*axis));d=G-at;h=d@ax;m=G.mean((0,1));u=nz((G-m)-((G-m)@ax)[...,None]*ax);u0=nz((at-m)-((at-m)@ax)*ax);ang=np.degrees(np.arccos(np.clip(u@u0,-1,1)))*np.sign((np.cross(u,u0)@ax));o=np.zeros(h.shape);r=np.random.default_rng(seed)
    for i in range(n):c=(i-(n-1)/2)*tall/n;s=(-1)**i*wide*.35;t=(-1)**i*.022*tall;o+=np.exp(-((h-c-t*(ang-s)*.35)/(tall/n*.36))**2)*np.exp(-((ang-s)/wide)**2)*r.uniform(.7,1.1)
    R=G+N*(depth*o)[...,None];R[:,-1]=R[:,0];return R
def clear(G,body,gap=.25):
    """after pull and squash: nothing goes into the body"""
    G=G.copy();A,B,Y=body(G[...,2]);h=np.sqrt((G[...,0]/(A+gap))**2+((G[...,1]-Y)/(B+gap))**2);k=np.maximum(1,1/np.maximum(h,1e-6));G[...,0]*=k;G[...,1]=Y+(G[...,1]-Y)*k;return G
def shell(G,fabric='jersey',back=None,top=True):
    """real cloth: outside, a round turned edge at the hem, thicker where the hem is folded, inside. back: rows of the inside that a player can see, None is all"""
    F=FABRIC[fabric];N=lie(G);x=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2).mean(1))];d=x[-1]-x;t=F['t']*(1+1.3*(1-sm((d-F['hem'])/.35)));t=t[:,None,None];out=G+N*t*.5;ins=G-N*t*.5;T=nz(np.gradient(G,axis=0));e=T[-1]*t[-1]*.5;edge=[G[-1]+N[-1]*t[-1]*.35+e*.7,G[-1]+e,G[-1]-N[-1]*t[-1]*.35+e*.7];k=len(G) if back is None else min(back,len(G));inner=[ins[len(G)-1-i] for i in range(k)]
    R=list(out)+edge+inner
    if k<len(G):R.append(out[len(G)-1-k])
    else:R.append(out[0])
    return np.array(R)
def stitch(G,fabric):
    """where the thread runs, for the paint of that grid"""
    F=FABRIC[fabric];S=shell(G,fabric);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=2).mean(1))];h=L[len(G)-1];return dict(hem=h,back=h+.2)
def cloth_paint(fabric):
    F=FABRIC[fabric]
    def f(t,base=None,hem=None,back=None,rows=None,worn=1.,deep=None):
        b=np.array(base or F['base'],float);a=field(t.X,2.6,t.seed);b2=field(t.X,.9,t.seed+1);c=np.zeros(t.shape+(3,))+b;c=lay(c,b*.965,.8*sm((a-.1)/1.3));c=lay(c,np.minimum(b*1.025,238),.8*sm((-a-.1)/1.3));H=.004*b2;v=np.zeros(t.shape)
        if F['weave']==1:w=np.sin(2*np.pi*t.ac/.34);v=.5+.5*w;c*=(.95+.06*v)[...,None];H=H+.020*w
        if F['weave']==2:w=np.sin(2*np.pi*(t.ac+t.al)/.16);n=streak(t.shape,t.sc,.03,.7,t.seed+3);c*=(1+.035*w+.045*n)[...,None];H=H+.006*w
        if deep is not None:                                                                     # valleys cooler and darker, ridges warmer and lighter, measured on the shape
            K,val=deep;x=t.X[::6,::6];d_,i_=K.query(x.reshape(-1,3),3);z=val[i_].mean(1).reshape(x.shape[:2]);z=nd.zoom(z,(t.shape[0]/z.shape[0],t.shape[1]/z.shape[1]),order=1);z=np.pad(z,((0,max(t.shape[0]-z.shape[0],0)),(0,max(t.shape[1]-z.shape[1],0))),mode='edge')[:t.shape[0],:t.shape[1]];c=c*(1-.17*sm(-z)[...,None]*np.array([1.1,1.,.86]));c=np.minimum(c*(1+.05*sm(z)[...,None]*np.array([1.,.96,.88])),242)
        if hem:
            d=hem-t.al;inh=sm(d/.05)*(1-sm((d-F['hem'])/.08));wave=np.sin(2*np.pi*t.ac/1.15+1.7*field(t.X,2.,t.seed+4)+(d*3.2 if fabric=='denim' else 0));puck=inh*np.exp(-((d-F['hem']*.55)/(F['hem']*.45))**2)
            H=H+.020*wave*puck*worn+.035*inh;c*=(1-.05*np.exp(-((d-F['hem']-.05)/.10)**2))[...,None]                       # small waves of the seam, soft dark under the fold
            if fabric=='denim':c=lay(c,b*1.75+[10,12,10],.42*worn*puck*sm(wave));c=lay(c,b*1.9+[12,14,12],.5*worn*np.exp(-(d/.16)**2)*(d>-.3))      # pale ropes and a worn edge
            for r in(rows or F['rows']):
                y=F['hem']-r if len(F['rows'])==1 or fabric!='jersey' else F['hem']-r+.15;run=np.exp(-((d-y)/.045)**2);on=sm((np.abs(((t.ac/F['dash'])%1)-.5)-.10)/.08);col=np.array((190,130,62) if fabric=='denim' else b*F['thread'],float);c=lay(c,col,.85*run*on);H=H+.018*run*on-.030*np.exp(-((d-y)/.09)**2)*(1-on)
            ins=sm((t.al-(back or hem))/.15);c=lay(c,(b*.80+[34,36,36]) if fabric=='denim' else b*.80,.85*ins)                                        # the inside is another tone: pale on denim, shaded on the rest
        return c,H,np.full(t.shape,float(F['rough']))
    return f
_k.MAT.update(hair=hair_paint,skin=lambda t,base=(171,116,72):(np.zeros(t.shape+(3,))+np.array(base,float),0*t.al,150+0*t.al),**{k:cloth_paint(k) for k in FABRIC})
# ================================================================ checks
class Wear(Prop):
    """a Prop with 2048 dots, and with numbers for hair and cloth"""
    def __init__(s,seed=1,size=2048,over=1,angle=40):super().__init__(seed,size,over,angle);s.locks=[];s.cloths=[];s.dry=False
    least=14
    def paint(s,ao=.9,reach=2.2,soft=2.6):return super().paint(ao,reach,soft)      # wide soft shade: small parts have a hard one, a head or a shirt has not
    def check(s):
        super().check();f=[]
        if s.locks:f+=s.hair_check()
        for n,G,b,F in s.cloths:f+=s.cloth_check(n,G,b,F)
        print('hair and cloth:','OK' if not f else 'LOOK AT: '+', '.join(f));return s
    def hair_check(s):
        L=s.locks;f=[];ls=np.array([l['L'] for l in L]);w=np.array([2*l['w'] for l in L]);sz=[l['size'] for l in L];r=np.array([s.skull.height(l['C'][:1])[0] for l in L]);T=np.array([l['C'][-1] for l in L]);D=np.linalg.norm(T[:,None]-T[None],axis=2)+99*np.eye(len(L));lo=min(s.skull.height(l['C'][3:]).min() for l in L)
        # does the face stay free: tips in front, below the brows (about 4 degrees above the middle of the head)
        d=nz(T-s.skull.c);az=np.degrees(np.arctan2(d[:,0],-d[:,1]));el=np.degrees(np.arcsin(d[:,2]));eyes=int(((np.abs(az)<38)&(el<2)&(el>-60)).sum())
        # cover: directions above the hairline that look onto a lock and not onto the bare cap
        g=np.random.default_rng(0).normal(size=(4000,3));g=nz(g);e=np.degrees(np.arcsin(g[:,2]));A=np.degrees(np.arctan2(g[:,0],-g[:,1]));g=g[e>hairline(A)+6];own=[i for i,q in enumerate(s.G) if q['name'].startswith('lock')];m=np.isin(s.own,own);tr=s.p[s.i][m[s.i].all(1)];b=np.array([(i/7,j/7) for i in range(8) for j in range(8-i)]);q=(tr[:,None,0]*(1-b.sum(1))[:,None]+tr[:,None,1]*b[:,:1]+tr[:,None,2]*b[:,1:]).reshape(-1,3);q=q[s.skull.height(q)>.1];q=nz(q-s.skull.c);c=(cKDTree(q).query(g)[0]<.045).mean()      # points close together on every face, half a cm wide
        m_=[k for k,z in enumerate(sz) if z!='point'];slim=np.median(ls[m_]/w[m_]);e0=np.array([L[k]['C'][0] for k in m_]);
        print(f"hair: {len(L)} locks ({sz.count('stream')} streams, {sz.count('upper')} upper, {sz.count('point')} split points, {sz.count('hand')} by hand) | length {ls.min():.0f} to {ls.max():.0f}, width {w.min():.1f} to {w.max():.1f} cm | roots {-r[m_].max():.1f} cm or more inside | cover {c*100:.0f}% | closest tips {D.min():.1f} cm | {slim:.1f} times as long as wide | tips over the eyes {eyes}")
        if not 18<=len(L)<=75:f.append(f'{len(L)} pieces: under 18 looks like clay, over 75 like scales or noise')
        if slim<3.5:f.append('short wide pieces: this reads as scales')
        if r[m_].max()>-.1:f.append('a root floats')
        if c<.97:f.append('bare places on the head')
        if ls.std()/ls.mean()<.12:f.append('locks all of one length')
        if (D<.35).sum()/2>3:f.append('tips in one place')
        if eyes>1:f.append('hair over the eyes')
        if lo<-.6:f.append('a lock runs into the head')
        return f
    def cloth(s,name,G,fabric,body=None,back=None,**kw):
        """adds a draped grid as real cloth with hem, thread and check"""
        s.cloths.append((name,G,body,fabric));n_=G.shape[1]-1;far=nd.gaussian_filter1d(np.concatenate([G[:,:-1]]*3,1),n_*.10,axis=1)[:,n_:2*n_+1];z=((G-far)*lie(G)).sum(-1);z=z/max(np.percentile(np.abs(z),92),.12);kw.setdefault('deep',(cKDTree(G.reshape(-1,3)),z.ravel()))
        return s.add(name,shell(G,fabric,back),fabric,**{**stitch(G,fabric),**kw})
    def cloth_check(s,n,G,body,F):
        f=[];lo,hi=FABRIC[F]['fold'];row=np.linalg.norm(np.diff(G,axis=0),axis=2);st=row.max()/np.median(row);inn=0;W=[]
        for P in(G[-1,:-1],G[-len(G)//3,:-1]):                                    # two rows: a ridge is where the cloth stands out of its own middle line
            d=P-P.mean(0);r=np.linalg.norm(d[:,:2],axis=1);c=len(r);R=np.fft.rfft(r);R[:3]=0;w=np.fft.irfft(R,c);e=np.linalg.norm(np.diff(np.r_[P,P[:1]],axis=0),axis=1);x=np.where((w>0)&(np.roll(w,1)<=0))[0]
            if len(x)<2 or np.ptp(w)<.15:continue
            for a in x:
                n_=0;q=a
                while w[q%c]>0:n_+=e[q%c];q+=1
                W.append(n_)
        W=np.array(W) if W else np.array([99.]);wide=np.median(W);pk=W[W<90]
        if body:A,B,Y=body(G[...,2]);h=np.sqrt((G[...,0]/A)**2+((G[...,1]-Y)/B)**2);inn=int((h<1).sum())
        print(f'{n}: {F} | {len(pk)/2:.0f} folds, a ridge is {np.percentile(W,20):.1f} to {np.percentile(W,80):.1f} cm wide (fabric {lo} to {hi}) | longest thread {st:.2f} of the usual | {inn} points in the body')
        if len(pk) and wide<lo*.8:f.append(n+': folds too narrow, reads as silk')
        if st>1.5:f.append(n+': thread stretched')
        if inn:f.append(n+' goes into the body')
        return f
