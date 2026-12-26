"""propkit: parts, paint and checks for small props (wood, rubber, leather, cloth, cord). Units cm, z up, front -y.
A prop is a list of grids (rows, columns, 3). Every grid is one strip on the sheet. Build with the shapes below, then Prop.save(folder).
from propkit import *;  p=Prop(seed=3);  p.add('stick',sweep(path,profile),'wood');  p.save('out')"""
import json,base64,sys,time,numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from PIL import Image
V=lambda *a:np.array(a,float)
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
# ---------------------------------------------------------------- shapes
def line(P,step):
    """soft line through the points, evenly spaced"""
    P=np.asarray(P,float);Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[];t=np.linspace(0,1,24,endpoint=False)[:,None]
    for i in range(1,len(Q)-2):a,b,c,d=Q[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    o=np.vstack(o+[P[-1:]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))];n=max(int(round(s[-1]/step)),3)+1;u=np.linspace(0,s[-1],n);return np.stack([np.interp(u,s,o[:,k]) for k in range(3)],1)
def frames(C,out):
    """along, across, outside for every point of a line"""
    T=nz(np.gradient(C,axis=0));out=np.broadcast_to(out,C.shape);N=nz(out-T*(T*out).sum(1)[:,None]);return T,np.cross(N,T),N
def ring(sides,r=1.,ry=None,power=2.,start=0.):
    """closed outline: power 2 is round, 4 is a soft box"""
    a=np.linspace(0,2*np.pi,sides+1)+start;c,s=np.cos(a),np.sin(a);e=2/power;return np.stack([np.sign(c)*np.abs(c)**e*r,np.sign(s)*np.abs(s)**e*(ry or r)],1)
def carved(sides,cuts,r,ry=None,rng=None,rough=.05):
    """outline with straight knife cuts between uneven marks. cuts: how many flat sides"""
    rng=rng or np.random.default_rng(1);R=ring(sides,r,ry)[:-1];m=np.unique((np.arange(cuts)*sides/cuts+rng.uniform(-.25,.25,cuts)*sides/cuts).round().astype(int)%sides);Q=R.copy();j=1+rng.normal(0,rough,sides)
    for a,b in zip(m,np.r_[m[1:],m[0]+sides]):
        for c in range(a,b+1):t=(c-a)/(b-a);Q[c%sides]=R[a%sides]*j[a%sides]*(1-t)+R[b%sides]*j[b%sides]*t
    return np.vstack([Q,Q[:1]])
def sweep(C,prof,out=(0,-1,0),scale=1.,cap=True):
    """a profile pulled along a line. scale: one number or one per point. cap closes both ends"""
    T,B,N=frames(C,np.array(out,float));s=np.broadcast_to(scale,len(C));G=np.array([C[i]+(np.outer(prof[:,0],B[i])+np.outer(prof[:,1],N[i]))*s[i] for i in range(len(C))])
    if cap:G=np.concatenate([np.repeat(C[:1,None],G.shape[1],1),G,np.repeat(C[-1:,None],G.shape[1],1)])
    return G
def band(C,w,t,out=(0,-1,0),cap=True):
    """flat strip of rubber or leather: half width w, half thickness t. out: the outside. when the strip turns over something, give one direction per point (C minus the middle)"""
    return sweep(C,np.array([(-.9*w,t),(0,1.06*t),(.9*w,t),(w,0),(.9*w,-t),(0,-t),(-.9*w,-t),(-w,0),(-.9*w,t)]),out,cap=cap)
def coil(C,a,b,turns,pitch,ra=.23,rb=.13,out=(0,-1,0),at=.5,seg=14,wob=.05,seed=2):
    """flat strip wound round a line C: a, b half size of what it goes round, pitch the way of one turn"""
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];T,B,N=frames(C,np.array(out,float));I=lambda X,x:np.stack([np.interp(x,s,X[:,k]) for k in range(3)],-1);n=int(turns*seg)+1;h=np.linspace(0,turns*2*np.pi,n);r=np.random.default_rng(seed);x=s[-1]*at+pitch*(h/2/np.pi-turns/2)+wob*np.sin(h*1.7+r.uniform(0,6));c,u,v,t=I(C,x),nz(I(B,x)),nz(I(N,x)),nz(I(T,x));f=lambda z:np.sign(z)*np.abs(z)**(2/2.6)
    P=c+u*(f(np.cos(h))*a)[:,None]+v*(f(np.sin(h))*b)[:,None];d=nz(np.gradient(P,axis=0));A=nz(t-d*(t*d).sum(1)[:,None]);U=np.cross(d,A);k=np.linspace(0,2*np.pi,7);G=np.array([P[i]+np.outer(np.cos(k)*ra,A[i])+np.outer(np.sin(k)*rb,U[i]) for i in range(n)]);return np.concatenate([np.repeat(P[:1,None],7,1),G,np.repeat(P[-1:,None],7,1)])
def knot(p,ax,u,o,r=(.36,.27,.24)):
    k=np.linspace(0,2*np.pi,9);v=np.linspace(0,np.pi,8);return np.array([p+ax*r[0]*np.cos(a)+np.outer(np.cos(k)*np.sin(a)*r[1],u)+np.outer(np.sin(k)*np.sin(a)*r[2],o) for a in v])
def tail(p,way,out,L,w=.24,t=.10,curl=.12):
    """short loose end of a tie. it starts inside the knot"""
    way,out=nz(V(*way)),nz(V(*out));return band(np.array([p+way*L*q+out*(curl+.06*np.sin(q*2.4))*(q+.3) for q in np.linspace(-.25,1,6)]),w,t,out)
# ---------------------------------------------------------------- paint. every value was judged by the user on slingshot, pouch or goggles
def field(X,s,seed,g=.10):
    s=np.broadcast_to(s,3).astype(float);G=np.maximum(s/3.2,.03);G=np.minimum(G,g*2);lo=X.reshape(-1,3).min(0)-.6;sh=np.ceil((X.reshape(-1,3).max(0)-lo)/G).astype(int)+3
    while sh.prod()>6e6:G=G*1.25;sh=np.ceil((X.reshape(-1,3).max(0)-lo)/G).astype(int)+3
    z=nd.gaussian_filter(np.random.default_rng(seed).standard_normal(sh).astype(np.float32),s/G);return nd.map_coordinates(z/z.std(),((X-lo)/G).reshape(-1,3).T,order=1).reshape(X.shape[:-1])
def streak(shape,sc,across,along,seed):z=nd.gaussian_filter(np.random.default_rng(seed).standard_normal(shape),(sc*along,sc*across),mode='wrap');return z/z.std()
def lay(c,col,k):return c+(np.array(col,float)-c)*k[...,None]
def wood(t,base=(146,97,55),light=(205,156,101),ring_=.62):
    """light brown carved wood: rings of the tree cut by the shape, fibres along x, each knife flat with its own tone"""
    X,e,rg=t.X,t.edge,np.random.default_rng(t.seed);ax=t.long;q=X@np.stack([ax,t.side,np.cross(ax,t.side)],1);w1=field(q,(2.6,1,.8),t.seed);w2=field(q,(1.1,.35,.22),t.seed+1);f=(np.hypot(q[...,1]+5.2,q[...,2]-1.7)+.22*w1+.05*w2)/ring_;z=f%1;amp=rg.uniform(.45,1,400)[np.floor(f).astype(int)%400]
    tone=1-.13*amp*sm((z-.45)/.30)-.12*amp*sm((z-.80)/.05)*(1-sm((z-.95)/.05));fib=field(q,(1.5,.05,.035),t.seed+2);tone*=1+.022*np.clip(np.round(fib*1.3)/1.3,-2,2);tone*=1+rg.normal(0,.055,4096)[t.face%4096]
    c=np.array(base,float)*tone[...,None]**np.array([.92,1.06,1.25]);c=lay(c,np.array(base)*[1.08,.93,.82],.35*sm((field(X,1.2,t.seed+5)-.7)/.8));wob=.6+.55*sm((field(X,.5,t.seed+6)+.6)/1.4);c=lay(c,light,.72*np.exp(-(e/(.06*wob))**2)*np.clip(wob,0,1))
    return c,-.016*amp*sm((z-.80)/.05)*(1-sm((z-.95)/.05))+.004*fib,172-22*np.exp(-(e/.06)**2)
def rubber(t):
    """black inner tube: even charcoal, long clear streaks, thin grey edge, never pure black"""
    st=streak(t.shape,t.sc,.055,1.3,t.seed);s2=streak(t.shape,t.sc,.02,.8,t.seed+1);c=np.zeros(t.shape+(3,))+[42,42,44.];c=lay(c,(26,26,28),.80*sm((st-.55)/.16));c=lay(c,(68,69,71),.70*sm((-st-.85)/.16));c*=(1+.045*s2)[...,None];e=np.exp(-(t.edge/.055)**2);return lay(c,(94,95,98),.55*e*(.6+.4*sm((s2+1)/2))),.010*st+.004*s2,128+16*sm((st-.4)/.3)-18*e
def leather(t,base=(165,42,44),light=(213,104,86)):
    """old shoe leather: two or three close tones in flat patches, pale worn edge, a few creases"""
    a=field(t.X,.9,t.seed);b=field(t.X,(.35,.35,.35),t.seed+1);cr=np.exp(-(field(t.X,(.5,.5,.5),t.seed+3)/.07)**2);c=np.zeros(t.shape+(3,))+np.array(base,float);c=lay(c,np.array(base)*.78,.8*sm((a-.35)/.12));c=lay(c,np.array(base)*1.14,.7*sm((-a-.55)/.12));c*=(1+.03*b-.10*cr)[...,None];e=np.exp(-(t.edge/.07)**2);return lay(c,light,.6*e*(.6+.4*sm(b+.5))),.006*b-.014*cr,150-20*e
def cloth(t,base=(146,112,74),light=(190,158,116),weave=9.):
    """sack cotton: the weave shows only from near, large soft stains, light on worn edges"""
    u,v=t.al*weave*2*np.pi,t.ac*weave*2*np.pi;w=.5*np.sin(u)*np.sign(np.sin(v/2))+.5*np.sin(v)*np.sign(np.sin(u/2));a=field(t.X,1.6,t.seed);b=field(t.X,.6,t.seed+1);c=np.array(base,float)*(1+.022*w+.03*b)[...,None];c=lay(c,np.array(base)*.82,.7*sm((a-.4)/.25));c=lay(c,np.array(base)*1.10,.6*sm((-a-.5)/.25));e=np.exp(-(t.edge/.09)**2);return lay(c,light,.5*e*sm(b+.7)),.010*w,215+0*a
def cord(t,base=(128,88,50),lay_=.55):
    """twisted cord: the strands run askew round it"""
    p=(t.al/lay_+t.cc*2)%1;s=np.abs(np.sin(np.pi*p));f=streak(t.shape,t.sc,.02,.25,t.seed);return np.array(base,float)*((.60+.52*s**.6)*(1+.05*f))[...,None],.03*s,205+0*s
def cotton(t,base=(203,203,210),shade=(138,136,158),light=(226,226,227)):
    """washed white cotton: warm white on top of a fold, lavender gray in the fold, never pure white. t.fold (-1 valley, 1 ridge) comes from the shape"""
    f=getattr(t,'fold',None);f=np.zeros(t.shape) if f is None else f;a=field(t.X,1.5,t.seed);s=streak(t.shape,t.sc,.05,1.1,t.seed+1);c=np.zeros(t.shape+(3,))+np.array(base,float);c=lay(c,shade,.75*sm((-f-.05)/.8));c=lay(c,light,.8*sm((f-.1)/.7));c=lay(c,np.array(base)*.93,.35*sm((a-.3)/.4));c*=(1+.010*s)[...,None];u,v=t.al*13*2*np.pi,t.ac*13*2*np.pi;w=np.sin(u)*np.sin(v);return c,.0025*w+.004*s,226+0*a
def silver(t,base=(188,192,198)):
    """thin polished wire. Put it on a metal material: the light room does the work, the paint only breaks the shine a little"""
    s=streak(t.shape,t.sc,.03,.6,t.seed);c=np.zeros(t.shape+(3,))+np.array(base,float);return c*(1+.03*s)[...,None],.0006*s,62+10*np.clip(s,-1,1)
def pearl(t,base=(226,220,208),dark=(122,104,86)):
    """white stone in strips of bleached cloth: every strip has a lit upper side and a brown line where it goes under the next. t.step: 0 to 1 across a strip, 0 is where it comes out from under the last one"""
    k=getattr(t,'step',None);k=np.zeros(t.shape)+.5 if k is None else k;a=field(t.X,.5,t.seed);s=streak(t.shape,t.sc,.02,.5,t.seed+1);c=np.zeros(t.shape+(3,))+np.array(base,float);c=lay(c,(244,240,232),.75*np.exp(-((k-.45)/.22)**2));c=lay(c,(186,172,156),.7*sm((.30-k)/.25));c=lay(c,dark,.9*sm((.09-k)/.07));c=lay(c,(196,184,168),.4*sm((k-.75)/.2));c*=(1+.02*a)[...,None];return c,.003*a,165+0*a
def river(t,base=(126,134,146),light=(176,184,194),dark=(84,91,103)):
    """gray river stone: big soft patches of two close grays, fine grain, a few pale veins that run through it, worn light on the high places"""
    a=field(t.X,.95,t.seed);b=field(t.X,.30,t.seed+1);g=field(t.X,.10,t.seed+2);w=field(t.X,.8,t.seed+5);c=np.zeros(t.shape+(3,))+np.array(base,float);c=lay(c,dark,.6*sm((a-.15)/.9));c=lay(c,light,.45*sm((-a-.2)/.9));c=lay(c,light,.28*sm((b-.6)/.7));c=lay(c,dark,.25*sm((-b-.7)/.7));c*=(1+.035*np.clip(g,-2,2))[...,None]
    q=t.X@V(.62,.25,.74)+.16*w;vein=np.zeros(t.shape)
    for z,k in((.35,1.),(1.55,.6)):d=np.abs((q-q.mean())-z+.45);vein=np.maximum(vein,k*np.exp(-(d/(.035+.02*sm(b)))**2))
    c=lay(c,(206,210,212),.75*vein);return c,.006*b+.003*g-.004*vein,168-22*sm((-a)/1.)+8*np.clip(g,-1,1)
def terry(t,base=(33,34,36),light=(56,58,62),loop=.16,spots=1.):
    """terry toweling: rows of small soft loops, a paler bloom where the cloth bulges, a flat dark line where it is sewn. t.fold: -1 stitched in, 1 puffed. t.flat: 1 where the weave has no loops"""
    f=getattr(t,'fold',None);f=np.zeros(t.shape) if f is None else f;k=getattr(t,'flat',None);k=np.zeros(t.shape) if k is None else k;r=t.al/loop;w=np.abs(np.sin(np.pi*(t.ac/loop+.5*(np.floor(r)%2))))*np.abs(np.sin(np.pi*r));a=field(t.X,.9,t.seed);b=field(t.X,.28,t.seed+1);c=np.zeros(t.shape+(3,))+np.array(base,float)
    c=lay(c,light,.42*sm((f+.1)/1.1)+.16*spots*sm((a-.2)/.7));c=lay(c,np.array(base)*.72,.75*sm((-f-.1)/.7));c*=(1+(1-k)*(.10*(w-.4)+(.018*spots)*b))[...,None];return c,(1-k)*.012*w+.004*b,232+0*a
def silicone(t,base=(66,122,190)):
    """soft rubber ring: one even color, a paler top, a hair thin line where the two halves of the mould met"""
    a=field(t.X,1.4,t.seed);c=np.zeros(t.shape+(3,))+np.array(base,float);c*=(1+.035*np.clip(a,-1.5,1.5))[...,None];m=np.minimum(np.abs(t.cc-.25),np.abs(t.cc-.75))*t.ac.max();c=lay(c,np.minimum(np.array(base)*1.18+14,255),.22*np.exp(-(m/.03)**2));return c,.002*np.exp(-(m/.03)**2),118+0*a
def drop(x,y,s):
    """our own printed motif: a fat drop with a bent tip. gives the distance to its outline, below zero inside"""
    y=y/s;x=x/s+.42*np.clip(y,0,2)**2;r=np.where(y<0,.62,.62*np.clip(1-y/1.45,0,1)**.8);q=np.where(y<0,np.hypot(x,y),np.abs(x));return (q-r)*s
def bandana(t,base=(37,39,44),deep=(20,21,24),light=(58,61,68),ink=(172,175,181)):
    """printed cotton, folded on the slant: large drops far apart, small dots, one border with a double line (t.edge_: cm to the rim of the cloth; t.bord_: cm to the middle of a border that crosses the strip). every layer (t.lay, 0 1 2 ..) shows another place of the cloth at another slant. t.fold: -1 under the next layer, 1 on the lip"""
    L=np.round(getattr(t,'lay',np.zeros(t.shape))).astype(int);f=getattr(t,'fold',np.zeros(t.shape));u,v=t.al,t.ac;c=np.zeros(t.shape+(3,))+np.array(base,float);p=np.zeros(t.shape);an=np.array([.72,.98,.60,.86,.75,1.05])[L%6];ox=np.array([.4,1.7,2.9,.9,2.2,3.3])[L%6];x=u*np.cos(an)-v*np.sin(an)+ox;y=u*np.sin(an)+v*np.cos(an)+ox*1.7;P=2.35;i,j=np.floor(x/P),np.floor(y/P);qx,qy=(x/P-i-.5)*P,(y/P-j-.5)*P;e=((i+j)%2)
    fl=np.where(i%2>0,-1,1);d=drop(qx*fl,(qy+.12)*np.where(j%2>0,-1,1),.62);on=(e<1)&(np.abs(qx)<P/2);ln=lambda d,w:sm((w-np.abs(d))/.028+.5);A=np.maximum(ln(d,.045),sm((-(d+.20))/.03+.5)*.0+ln(d+.17,.024));A=np.maximum(A,sm((.075-np.hypot(qx*fl,(qy+.12)*np.where(j%2>0,-1,1)))/.02+.5));p=np.where(on,A,p)
    th=np.arctan2(qy,qx);r=np.hypot(qx,qy);B=np.maximum(ln(r-.21-.05*np.cos(4*th),.026),sm((.07-r)/.02+.5));B=np.maximum(B,sm((.045-np.hypot(np.abs(qx)-.62,np.abs(qy)-.62))/.02+.5));p=np.where(e>0,B,p)
    b=getattr(t,'edge_',None)
    if b is not None:q=np.minimum(ln(b-.22,.035)+ln(b-.36,.02),1);p=np.where(b<.55,q,p)
    b=getattr(t,'bord_',None)
    if b is not None:along=u*np.sin(.9)+v*np.cos(.9);q=np.maximum(ln(np.abs(b)-.85,.035),ln(np.abs(b)-.68,.02));q=np.maximum(q,sm((.13-np.hypot((along/.62)%1*.62-.31,b))/.025+.5)-sm((.07-np.hypot((along/.62)%1*.62-.31,b))/.025+.5));p=np.where(np.abs(b)<1.05,q,p)
    a=field(t.X,1.2,t.seed);c=lay(c,deep,.85*sm((-f-.05)/.8));c=lay(c,light,.55*sm((f-.25)/.7));c*=(1+.03*np.clip(a,-1.5,1.5))[...,None];wear=.62+.25*sm((field(t.X,.6,t.seed+3)+.5)/1.2);c=lay(c,np.array(ink,float)*(1-.45*sm((-f)/.8))[...,None],p*wear);w=np.sin(u*13*2*np.pi)*np.sin(v*13*2*np.pi);return c,.002*w+.002*p,222-14*p
MAT=dict(wood=wood,rubber=rubber,leather=leather,cloth=cloth,cord=cord,cotton=cotton,silver=silver,pearl=pearl,river=river,terry=terry,silicone=silicone,bandana=bandana)
# ---------------------------------------------------------------- the prop
class Tile:pass
class Prop:
    least=30      # dots per cm
    def __init__(s,seed=1,size=1024,over=2,angle=34):s.G=[];s.seed=seed;s.size=size;s.over=over;s.cos=np.cos(np.radians(angle));s.t0=time.time()
    def add(s,name,grid,mat='wood',mirror=False,density=1.,paint=None,tint=None,maps=None,**kw):
        """mirror: a twin on the other side shares the paint. density: more dots for what the player sees from near. maps: numbers for every point of the grid that the paint can use (folds, steps). paint: own function(tile,c,h,r)"""
        g=np.array(grid,float)
        if np.allclose(g[:,0],g[:,-1],atol=1e-6):g[:,-1]=g[:,0]
        s.G.append(dict(name=name,g=g,mat=mat,mirror=mirror,density=density,paint=paint,tint=tint,maps=maps or {},ao=kw.pop('ao',1.),kw=kw));return s
    def pack(s):
        PX=s.size*s.over;gap=8*s.over;B=[];tot=sum(np.linalg.norm(np.diff(q['g'],axis=0),axis=2).mean(1).sum()*np.linalg.norm(np.diff(q['g'],axis=1),axis=2).sum(1).max() for q in s.G);s.long_=.62*np.sqrt(tot)
        for q in s.G:
            g=q['g'];u=np.linalg.norm(np.diff(g,axis=1),axis=2).sum(1).max();d=np.linalg.norm(np.diff(g,axis=0),axis=2).mean(1);v=np.r_[0,np.cumsum(np.maximum(d,1e-3))];q['u'],q['v']=max(u,.05),v/v[-1];L=v[-1];n=max(1,int(np.ceil(L/max(s.long_,1.6*q['u']))));ct=np.unique(np.searchsorted(v,np.linspace(0,L,n+1)[1:-1]).clip(1,len(v)-2)) if n>1 else np.array([],int);q['cuts']=np.r_[0,ct,len(v)-1].astype(int);q['rect']=[None]*(len(q['cuts'])-1);q['L']=L
            for j,(a_,b_) in enumerate(zip(q['cuts'],q['cuts'][1:])):B.append((q['u']*q['density'],(v[b_]-v[a_])*q['density'],q,j))
        B.sort(key=lambda b:-max(b[0],b[1])-.2*min(b[0],b[1]))
        def go(k):
            free=[(gap/2,gap/2,PX-gap,PX-gap)];pos=[]
            for w,h,q,_ in B:
                best=None
                for rot in(0,1):
                    W,H=((h,w) if rot else (w,h));W=W*k+gap;H=H*k+gap
                    for x,y,fw,fh in free:
                        if W<=fw and H<=fh and (best is None or min(fw-W,fh-H)<best[0]):best=(min(fw-W,fh-H),x,y,W,H,rot)
                if best is None:return None
                _,x,y,W,H,rot=best;pos.append((x,y,W,H,rot));n=[]
                for fx,fy,fw,fh in free:
                    if x>=fx+fw or x+W<=fx or y>=fy+fh or y+H<=fy:n.append((fx,fy,fw,fh));continue
                    if x>fx:n.append((fx,fy,x-fx,fh))
                    if x+W<fx+fw:n.append((x+W,fy,fx+fw-x-W,fh))
                    if y>fy:n.append((fx,fy,fw,y-fy))
                    if y+H<fy+fh:n.append((fx,y+H,fw,fy+fh-y-H))
                free=[a for i,a in enumerate(n) if not any(j!=i and b[0]<=a[0] and b[1]<=a[1] and b[0]+b[2]>=a[0]+a[2] and b[1]+b[3]>=a[1]+a[3] and (a!=b or j<i) for j,b in enumerate(n))]
            return pos
        lo,hi=1.,400.*s.over                       # half and half search: a few tries, not hundreds
        for _ in range(16):
            m=(lo+hi)/2;lo,hi=(m,hi) if go(m) else (lo,m)
        for (w,h,q,j),(x,y,W,H,rot) in zip(B,go(lo)):q['rect'][j]=(int(x+gap/2),int(y+gap/2),rot);q.update(W=max(int(w*lo),2),H=max(int(q['L']*q['density']*lo),2),sc=lo*q['density'])
        s.dens=lo/s.over;s.use=sum(b[0]*b[1] for b in B)*lo*lo/PX**2;return s
    def mesh(s):
        PX=s.size*s.over;p,n,u,I,own=[],[],[],[],[];s.report=[]
        for gi,q in enumerate(s.G):
            g=q['g'];R,C=g.shape[:2];key=lambda a:tuple(np.round(a,4));F=[];at={}
            ax=g.mean(1);a,b,c,d=g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1];nf=np.cross(c-a,d-b);mid=((ax[1:]+ax[:-1])/2)[:,None];sg=-1 if (nf*((a+c)/2-mid)).sum()<0 else 1
            for r in range(R-1):
                for k in range(C-1):
                    w=[(r,k),(r,k+1),(r+1,k+1),(r+1,k)];l=np.linalg.norm(nf[r,k])
                    if l<1e-7:continue
                    f=(w,nf[r,k]/l,l);F.append(f)
                    for v in w:at.setdefault(key(g[v]),[]).append(f)
            q['faceN']=np.array([[0,0,0.]]) if not F else np.array([f[1]*sg for f in F]);sharp=np.full((R,C),1.)
            for r in range(R):
                for k in range(C):
                    L=at.get(key(g[r,k]),[]);sharp[r,k]=min([x[1]@y[1] for x in L for y in L] or [1.])
            un=nz(nf);er=np.ones((R,C-1));er[1:-1]=(un[1:]*un[:-1]).sum(-1);ec=np.ones((R-1,C));ec[:,1:-1]=(un[:,1:]*un[:,:-1]).sum(-1)
            if np.allclose(g[:,0],g[:,-1]):ec[:,0]=ec[:,-1]=(un[:,0]*un[:,-1]).sum(-1)
            small=np.linalg.norm(nf,axis=-1)<1e-7;er[1:-1][small[1:]|small[:-1]]=1;q['er'],q['ec']=er,ec
            q['sharp']=sharp;W_=np.linspace(0,1,C)*q['W'];H_=q['v']*q['H'];uu,vv=np.meshgrid(W_,H_);UV=[]
            for (x_,y_,rot),a_ in zip(q['rect'],q['cuts']):z_=vv-int(q['v'][a_]*q['H']);UV.append((np.stack([x_+z_,y_+q['W']-uu],-1) if rot else np.stack([x_+uu,y_+z_],-1))/PX)
            for m in((1,-1) if q['mirror'] else (1,)):
                seen={};M=V(m,1,1);fl=(sg<0)!=(m<0)
                for w,nn,l in F:
                    ids=[];ch=int(np.searchsorted(q['cuts'],w[0][0],side='right')-1)
                    for v in w:
                        z=nz(sum(f[1]*f[2] for f in at[key(g[v])] if f[1]@nn>s.cos))*sg;k=(v,ch,tuple(np.round(z,2)))
                        if k not in seen:seen[k]=len(p);p.append(g[v]*M);n.append(z*M);u.append(UV[ch][v]);own.append(gi)
                        ids.append(seen[k])
                    for t in((0,1,2),(0,2,3)):
                        t=[ids[z] for z in t]
                        if np.linalg.norm(np.cross(p[t[1]]-p[t[0]],p[t[2]]-p[t[0]]))>1e-8:I+=t[::-1] if fl else t
        s.p,s.n,s.u,s.i,s.own=np.array(p),np.array(n),np.array(u),np.array(I).reshape(-1,3),np.array(own);return s
    def cloud(s,n=60000):
        a=s.p[s.i];c=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);A=np.linalg.norm(c,axis=1);r=np.random.default_rng(0);k=r.choice(len(a),n,p=A/A.sum());b=r.dirichlet((1,1,1),n);return np.einsum('ij,ijk->ik',b,a[k]),nz(c[k]),A.sum()/2/n
    def paint(s,ao=1.,reach=.9,soft=.8):
        PX=s.size*s.over;pic=np.zeros((PX,PX,3))+[60,48,36];hei=np.zeros((PX,PX));rou=np.full((PX,PX),180.);s.id=np.full((PX,PX),-1);Q,QN,qa=s.cloud();K=cKDTree(Q)
        for gi,q in enumerate(s.G):
            g=q['g'];R,C=g.shape[:2];E=3*s.over;w,h=q['W'],q['H'];cc,rr=np.meshgrid(((np.arange(-E,w+E)+.5)/w).clip(0,1),((np.arange(-E,h+E)+.5)/h).clip(0,1));ri=np.interp(rr,q['v'],np.arange(R));co=cc*(C-1);t=Tile()
            t.X=np.stack([nd.map_coordinates(g[...,k],[ri,co],order=1) for k in range(3)],-1);t.cc,t.rr,t.shape,t.seed,t.sc=cc,rr,cc.shape,s.seed*100+gi*7,q['sc'];t.al,t.ac=rr*h/t.sc,cc*w/t.sc
            r0=np.floor(ri).astype(int).clip(0,R-2);c0=np.floor(co).astype(int).clip(0,C-2);t.face=np.cumsum(q['sharp'][min(R//2,R-1),:-1]<.985)[c0]*17
            # distance in cm to the next sharp edge of the net, for the thin light line that reads as VALORANT
            ed=np.full(cc.shape,9.);fr,fc=ri-r0,co-c0;dr=np.diff(q['v'])[r0]*h/t.sc;dc=w/t.sc/(C-1);lim=s.cos
            for a,d in((q['er'][r0,c0],fr*dr),(q['er'][r0+1,c0],(1-fr)*dr),(q['ec'][r0,c0],fc*dc),(q['ec'][r0,c0+1],(1-fc)*dc)):ed=np.where(a<lim,np.minimum(ed,d),ed)
            t.edge=ed;L=g.mean(1);t.long=nz(L[-2]-L[1]) if R>3 and np.linalg.norm(L[-2]-L[1])>.2 else V(1,0,0);t.side=nz(np.cross(t.long,V(.3,.9,.2)));[setattr(t,k_,nd.map_coordinates(np.asarray(z_,float),[ri,co],order=1)) for k_,z_ in q['maps'].items()];c,H,ro=MAT[q['mat']](t,**q['kw'])
            # soft dark where parts meet: light that other faces take away, worked out once per 3 dots
            st=3*s.over;x=t.X[::st,::st];nr=nz(np.stack([nd.map_coordinates(nz(np.cross(np.gradient(g,axis=0),np.gradient(g,axis=1)))[...,k],[ri[::st,::st],co[::st,::st]],order=1) for k in range(3)],-1));m=s.own==gi
            if m.any():nr*=np.sign((nr*s.n[m][cKDTree(s.p[m]).query(x)[1]]).sum(-1).mean()) or 1
            xf=(x+nr*.03).reshape(-1,3);nf=nr.reshape(-1,3);d,i=K.query(xf,96,distance_upper_bound=reach);ok=np.isfinite(d);i=np.where(ok,i,0);dv=Q[i]-xf[:,None];cs=(dv*nf[:,None]).sum(-1)/np.maximum(d,.04);cs=np.where(ok&(cs>.12),cs,0)
            frac=(cs*np.where(ok,(1-(np.where(ok,d,reach)/reach))**1.5,0)*qa/np.maximum(np.where(ok,d,9)**2,.012)).sum(1)/np.pi;o=nd.gaussian_filter(np.clip(1-ao*q.get('ao',1.)*1.15*frac,.22,1).reshape(x.shape[:2]),soft)
            o=nd.zoom(o,(cc.shape[0]/o.shape[0],cc.shape[1]/o.shape[1]),order=1)[:cc.shape[0],:cc.shape[1]];o=np.pad(o,((0,cc.shape[0]-o.shape[0]),(0,cc.shape[1]-o.shape[1])),mode='edge');c=c*o[...,None]**np.array([.88,1.,1.1])
            if q['tint'] is not None:c=c*np.array(q['tint'],float)
            if q['paint']:c,H,ro=q['paint'](t,c,H,ro)
            c,H,ro=(np.broadcast_to(np.asarray(a,float),t.shape+np.shape(c)[2:]*(k==0)) for k,a in enumerate((c,H,ro)))
            for (x0,y0,rot),a_,b_ in zip(q['rect'],q['cuts'],q['cuts'][1:]):
                r0_,r1_=int(q['v'][a_]*h),int(np.ceil(q['v'][b_]*h));P3=[a[r0_:r1_+2*E] for a in(c,H,ro)]
                if rot:P3=[np.rot90(a) for a in P3]
                a0,b0=max(E-y0,0),max(E-x0,0)
                for dst,a in zip((pic,hei,rou),P3):
                    a=a[a0:,b0:];ys,xs=max(y0-E,0),max(x0-E,0);a=a[:PX-ys,:PX-xs];dst[ys:ys+a.shape[0],xs:xs+a.shape[1]]=a
        gy,gx=np.gradient(nd.gaussian_filter(hei,.5*s.over));k=s.dens*s.over;s.im=dict(c=pic,n=nz(np.stack([-gx*k,-gy*k,np.ones_like(gx)],-1))*127.5+127.5,r=np.repeat(rou[...,None],3,2));return s
    def save(s,out,**kw):
        import os;os.makedirs(out,exist_ok=True);s.pack();s.mesh();s.paint(**kw)
        for k,a in s.im.items():Image.fromarray(a.clip(0,255).round().astype(np.uint8)).resize((s.size,s.size),Image.LANCZOS).save(f'{out}/prop_{k}.png',optimize=True)
        json.dump(dict(p=enc(s.p.astype(np.float32)),n=enc(s.n.astype(np.float32)),u=enc(s.u.astype(np.float32)),i=enc(s.i.astype(np.uint32)),parts=[q['name'] for q in s.G],mats=[q['mat'] for q in s.G],own=s.own.tolist()),open(out+'/prop.json','w'));return s.check()
    def check(s):
        """numbers that must hold before anyone looks"""
        a=s.p[s.i];e=np.linalg.norm(a-np.roll(a,1,1),axis=2);from collections import Counter;w=np.unique(s.p.round(3),axis=0,return_inverse=True)[1].ravel();E=Counter(tuple(sorted((w[t[k]],w[t[(k+1)%3]]))) for t in s.i for k in range(3));op=[k for k,c in E.items() if c==1];lo,hi=s.p.min(0),s.p.max(0);f=[]
        if op:f.append(f'{len(op)} open edges')
        if s.dens<s.least:f.append(f'under {s.least} dots per cm')
        if e.min()<.004:f.append('faces thinner than a hair')
        if op:print('open near',[np.round(s.p[np.where(w==k[0])[0][0]],2).tolist() for k in op[:3]],[s.G[s.own[np.where(w==k[0])[0][0]]]['name'] for k in op[:3]])
        print(f'size {(hi-lo).round(2).tolist()} cm | {len(s.i)} triangles, {len(s.p)} points | sheet {s.size}, {s.dens:.0f} dots per cm, {s.use*100:.0f}% used | {time.time()-s.t0:.1f} s |','OK' if not f else 'LOOK AT: '+', '.join(f));return s
