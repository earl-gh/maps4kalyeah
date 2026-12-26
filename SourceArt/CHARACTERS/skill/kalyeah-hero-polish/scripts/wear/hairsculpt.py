"""hairsculpt: hair as one sculpted solid (needs: pip install scikit-image trimesh pyfqmr xatlas numba). Order: masses by hand -> sculpt in a volume -> clean net -> unwrap -> bake -> paint.
A mass is a bundle of strands that melt into each other at the root and part at the ends, so grooves grow out of the form. Units cm, z up, front -y, left +x."""
import sys,os,json,time,base64,pickle,numpy as np,numba as nb
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from wearkit import *
from skimage import measure
def carry(P,N):
    """the outside direction taken along a line without a twist"""
    T=nz(np.gradient(P,axis=0));o=[nz(N-T[0]*(N@T[0]))]
    for t in T[1:]:o.append(nz(o[-1]-t*(o[-1]@t)))
    return np.array(o)
def curve(P,n):return line_(np.array(P,float),n)
class Mass:
    """P: points of the middle line, root to tip. w: half width, h: half thickness, n: strands. fan: how far the ends part, split: where they begin to part (0..1), N0: points along it (90 for long hair), prof: width along it as two lists (long hair stays wide until the last quarter)"""
    def __init__(m,P,w,h=None,n=0,fan=1.,split=.58,groove=1.,seed=0,out=None,twist=0.,short=(.62,.93),flat=.55,root=.70,N0=44,prof=None,soft=3):m.__dict__.update(locals())
def strands(m,s):
    """one strong flame shaped body and a few ribs melted into it. A rib leaves the body late, the body itself makes the longest point"""
    N0=m.N0;r=np.random.default_rng(m.seed);C=curve(m.P,N0);C=np.stack([nd.gaussian_filter1d(C[:,k],m.soft,mode='nearest') for k in range(3)],1);C[-1]=m.P[-1];C=curve(C[::5].tolist()+[C[-1]],N0);u=np.linspace(0,1,N0);O=carry(C,s.out(C[:1])[0] if m.out is None else nz(V(*m.out)));T,B,N=frames(C,O);a=m.twist*u;B,N=B*np.cos(a)[:,None]+N*np.sin(a)[:,None],N*np.cos(a)[:,None]-B*np.sin(a)[:,None];h=m.h or m.w*.6;I=lambda A,v:np.stack([np.interp(v,u,A[:,j]) for j in range(3)],1)
    pr=lambda v:nd.gaussian_filter1d(np.interp(v,*(m.prof or ([0,.10,.30,.50,.70,.86,1],[m.root,.5*m.root+.53,1.,.90,.60,.27,.0]))),2,mode='nearest');K=lambda a,b:np.interp(u,[0,m.split,1],[a,(a+b)/2,b])
    out=[(C,B,N,np.maximum(m.w*pr(u),.045),np.maximum(h*pr(u)**.85,.045),K(.9,.16))];side=r.choice([-1,1])
    for k in range(m.n):
        sg=side*(-1)**k;q=[.62,.50,.18,.34,.8][k%5]*r.uniform(.85,1.15);l=r.uniform(*m.short);v=u*l;b,n_=I(B,v),I(N,v);p=pr(v);part=sm((u-m.split)/(1-m.split));off=sg*m.w*(q*p*1.0+m.fan*(.42+.60*q)*part**1.15);up=h*(.62*np.sqrt(max(1-q*q,0))*p+r.uniform(-.1,.35)*part)
        P=I(C,v)+b*off[:,None]+n_*up[:,None];wi=m.w*r.uniform(.46,.62);R=np.interp(u,[0,.2,.45,.66,.85,1],[.5,.85,1.,.70,.32,.0]);R=nd.gaussian_filter1d(R,2,mode='nearest');t=nz(np.gradient(P,axis=0));n2=nz(n_-t*(n_*t).sum(-1,keepdims=True));out.append((P,np.cross(n2,t),n2,np.maximum(wi*R,.045),np.maximum(wi*.62*R,.045),K(.62,.10)))
    return out
@nb.njit(parallel=True,fastmath=True,cache=True)
def dist(X,P,B,N,W,H,K,pw):
    """distance to one strand with a lens shaped section: the smallest over all sections, so the inside of a bend stays smooth. Also the way along it"""
    n=len(X);D=np.empty(n,np.float32);U=np.empty(n,np.float32);A=np.empty(n,np.float32);KK=np.empty(n,np.float32);m=len(P);big=max(W.max(),H.max())
    for i in nb.prange(n):
        best=1e9;bu=0.;ba=0.;bk=.1;x,y,z=X[i,0],X[i,1],X[i,2]
        for j in range(m-1):
            dx,dy,dz=P[j+1,0]-P[j,0],P[j+1,1]-P[j,1],P[j+1,2]-P[j,2];q=((x-P[j,0])*dx+(y-P[j,1])*dy+(z-P[j,2])*dz)/(dx*dx+dy*dy+dz*dz+1e-12);q=min(max(q,0.),1.);p=1-q;ex,ey,ez=x-P[j,0]-q*dx,y-P[j,1]-q*dy,z-P[j,2]-q*dz;e=ex*ex+ey*ey+ez*ez
            if np.sqrt(e)-1.02*max(W[j],W[j+1],H[j],H[j+1])>best:continue
            w=W[j]*p+W[j+1]*q;h=H[j]*p+H[j+1]*q;b=ex*(B[j,0]*p+B[j+1,0]*q)+ey*(B[j,1]*p+B[j+1,1]*q)+ez*(B[j,2]*p+B[j+1,2]*q);o=ex*(N[j,0]*p+N[j+1,0]*q)+ey*(N[j,1]*p+N[j+1,1]*q)+ez*(N[j,2]*p+N[j+1,2]*q);t2=max(e-b*b-o*o,0.)
            g=(abs(b/w)**pw+abs(o/h)**pw)**(1/pw);l=np.sqrt(b*b+o*o)+1e-9;d=l*(1-1/g) if g>1e-3 else -min(w,h);d=np.sqrt(d*d+t2) if d>0 else (d+np.sqrt(t2) if t2>1e-6 else d)
            if d<best:best=d;bu=j+q;ba=b/w;bk=K[j]*p+K[j+1]*q
        D[i]=best;U[i]=bu/(m-1);A[i]=ba;KK[i]=bk
    return D,U,A,KK
def smin(a,b,k):h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*h*k/6
class Sculpt:
    def __init__(o,s,masses,step=.17,pw=1.75,base=.55,line=hairline,seam=.35,trim=None):
        o.s=s;o.M=masses;o.step=step;o.t0=time.time();o.St=[strands(m,s) for m in masses];A=np.concatenate([p[0] for S in o.St for p in S]);lo=np.minimum(A.min(0),s.at(way(np.linspace(0,360,30),-20)).min(0))-3;hi=np.maximum(A.max(0),s.at(way(0,90))+1)+3;o.lo=lo;o.sh=np.ceil((hi-lo)/step).astype(int);ax=[lo[k]+np.arange(o.sh[k])*step for k in range(3)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype(np.float32)
        # the closed base on the head: ends at the hairline
        d=G-s.c.astype(np.float32);r=np.linalg.norm(d,axis=-1);u=d/np.maximum(r,1e-6)[...,None];q=way(np.arange(0,361,3)[:,None],np.arange(-90,91,3)[None]);tab=s.f(q);az=np.degrees(np.arctan2(u[...,0],-u[...,1]))%360;el=np.degrees(np.arcsin(np.clip(u[...,2],-1,1)));f=nd.map_coordinates(tab,[az/3,(el+90)/3],order=1);skin=r-f;edge=(line(az)-el)*np.pi/180*9;F=np.maximum(skin-base*sm((-edge+.2)/2.),edge*.8);o.skin=skin.astype(np.float32);F=np.maximum(F,-(skin+1.6));o.F=F.astype(np.float32);o.pw=pw;o.G=G
        for m,S in zip(o.M,o.St):
            X=np.concatenate([p[0] for p in S]);pad=m.w+1.2;a=np.maximum(np.floor((X.min(0)-pad-lo)/step).astype(int),0);b=np.minimum(np.ceil((X.max(0)+pad-lo)/step).astype(int),o.sh);sl=tuple(slice(i,j) for i,j in zip(a,b));q=[np.arange(i,j) for i,j in zip(a,b)];B5=np.stack(np.meshgrid(*[lo[k]+(q[k][::5]+2)*step for k in range(3)],indexing='ij'),-1);nr=cKDTree(X).query(B5.reshape(-1,3),workers=-1,distance_upper_bound=pad+4.4*step)[0].reshape(B5.shape[:3])<1e8;nr=nr.repeat(5,0).repeat(5,1).repeat(5,2)[tuple(slice(0,n) for n in b-a)];g=G[sl][nr].astype(np.float64);      # only the places near the lock: a long one runs through a big box
            Z=0;ks=0;D_=[]
            E=[dist(g,*[np.ascontiguousarray(z,np.float64) for z in p],pw) for p in S];mn=np.min([e[0] for e in E],0);kk=np.array([e[3] for e in E]);i=np.argmin([e[0] for e in E],0);k=np.maximum(kk[i,np.arange(len(g))],.05);acc=np.zeros(len(g))
            for e in E:acc+=np.exp(-np.minimum((e[0]-mn)/k*3.2,40))
            gr=np.random.default_rng(m.seed+900);u0,a0=E[0][1],E[0][2];top=sm((np.abs(E[0][0])-0)*0+1);cut=0
            for _ in range(gr.integers(3,5)):c_=gr.uniform(-.75,.75);wd=gr.uniform(.08,.17);cut=cut+m.groove*gr.uniform(.05,.14)*np.exp(-((a0-c_*(1-.25*u0)-.10*np.sin(u0*5+c_*9))/wd)**2)*sm((u0-gr.uniform(.02,.2))/.2)*(1-sm((u0-.86)/.12))
            dm=mn-k/3.2*np.log(acc)+cut*min(m.w/2.6,1);z=o.F[sl];z[nr]=smin(z[nr],dm.astype(np.float32),seam)
        if trim is not None:o.F=np.maximum(o.F,trim(G).astype(np.float32))      # a band or a strap presses the hair: nothing comes through it
    def high(o):
        """the sculpt as a fine net"""
        o.F=np.maximum(o.F,-(o.skin+.9));v,f,_,_=measure.marching_cubes(nd.gaussian_filter(o.F,.8),0.,spacing=(o.step,)*3);v=v+o.lo;l=measure.label(o.F<0);import trimesh;t=trimesh.Trimesh(v,f[:,::-1],process=True);c=t.split(only_watertight=False);t=max(c,key=lambda q:len(q.faces));trimesh.smoothing.filter_taubin(t,lamb=.5,nu=.52,iterations=10);t.fix_normals();o.hi=t;print('sculpt',len(o.M),'masses',sum(map(len,o.St)),'strands |',len(t.faces),'fine triangles |',len(c),'pieces |',round(time.time()-o.t0,1),'s');return t

def reduce(t,faces=15000,s=None):
    """the game net: fewer triangles where the form is calm, more at bends and points"""
    import pyfqmr;q=pyfqmr.Simplify();q.setMesh(np.asarray(t.vertices),np.asarray(t.faces));q.simplify_mesh(target_count=faces,aggressiveness=4,preserve_border=True,verbose=False);v,f,n=q.getMesh();import trimesh;l=trimesh.Trimesh(v,f,process=True);l.update_faces(l.nondegenerate_faces());l.remove_unreferenced_vertices()
    if s is not None:n0=len(l.faces);l.update_faces((s.height(l.vertices)[l.faces]>-.35).any(1));l.remove_unreferenced_vertices();print(n0-len(l.faces),'hidden faces inside the head taken away')      # nobody sees them, they only eat the sheet
    d=cKDTree(t.vertices).query(l.triangles_center)[0]
    q_=t.vertices[::7];q_=q_ if s is None else q_[s.height(q_)>.1];e=cKDTree(l.sample(200000)).query(q_)[0];print(f'net {len(l.faces)} triangles, away from the sculpt: usual {np.median(e):.3f}, worst 1% {np.percentile(e,99):.3f}, most {e.max():.2f} cm');return l
def unwrap(l,size=2048,pad=6):
    import xatlas;a=xatlas.Atlas();a.add_mesh(l.vertices.astype(np.float32),l.faces.astype(np.uint32),l.vertex_normals.astype(np.float32));c=xatlas.ChartOptions();c.max_cost=16.;c.normal_deviation_weight=.6;c.max_iterations=3;p=xatlas.PackOptions();p.resolution=size;p.padding=pad;p.bilinear=True;a.generate(c,p);m,i,u=a[0];print(f'sheet: {a.chart_count} islands, {a.utilization*100:.0f}% used');return l.vertices[m],np.asarray(l.vertex_normals)[m],u,i.astype(np.int64)
@nb.njit(cache=True)
def raster(U,I,S):
    F=np.full((S,S),-1,np.int32);Q=np.full((S,S),-9.,np.float32);W=np.zeros((S,S,3),np.float32)
    for t in range(len(I)):
        a,b,c=U[I[t,0]]*S,U[I[t,1]]*S,U[I[t,2]]*S;d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-9:continue
        l0,l1,l2=(np.hypot(b[0]-c[0],b[1]-c[1]),np.hypot(a[0]-c[0],a[1]-c[1]),np.hypot(a[0]-b[0],a[1]-b[1]));x0,x1=int(max(min(a[0],b[0],c[0])-2,0)),int(min(max(a[0],b[0],c[0])+2,S-1));y0,y1=int(max(min(a[1],b[1],c[1])-2,0)),int(min(max(a[1],b[1],c[1])+2,S-1))
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px,py=x+.5,y+.5;w1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/d;w2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/d;w0=1-w1-w2;m=min(w0*abs(d)/l0,w1*abs(d)/l1,w2*abs(d)/l2)      # in dots: only the own edge and one dot around it
                if m>-1.5 and m>Q[y,x] and Q[y,x]<0:Q[y,x]=m;F[y,x]=t;W[y,x,0]=w0;W[y,x,1]=w1;W[y,x,2]=w2
    return F,W
def bake(o,V_,N_,U,I,size=2048):
    """what the sculpt knows, on the sheet: fine normals, soft dark, ridges and grooves, the way along and across every mass"""
    F,W=raster(U.astype(np.float64),I,size);m=F>=0;t=I[F[m]];w=W[m][...,None].astype(float);w=np.clip(w,-.05,1.05);X=(V_[t]*w).sum(1);n=nz((N_[t]*w).sum(1));H=o.hi;K=cKDTree(H.vertices);d,i=K.query(X,6,workers=-1);HN=np.asarray(H.vertex_normals);ok=(HN[i]*n[:,None]).sum(-1)>.1;g=np.exp(-(d/.15)**2)*ok+1e-9;g/=g.sum(1,keepdims=True);nh=nz((HN[i]*g[...,None]).sum(1))
    # frame of the sheet
    a,b,c=(V_[I[:,k]] for k in range(3));ua,ub,uc=(U[I[:,k]] for k in range(3));e1,e2=b-a,c-a;q1,q2=ub-ua,uc-ua;D=(q1[:,0]*q2[:,1]-q1[:,1]*q2[:,0]);D=np.where(np.abs(D)<1e-12,1e-12,D)[:,None];T=(e1*q2[:,1:]-e2*q1[:,1:])/D;B=(e2*q1[:,:1]-e1*q2[:,:1])/D;T,B=T[F[m]],B[F[m]];T=nz(T-n*(T*n).sum(-1,keepdims=True));B=nz(B-n*(B*n).sum(-1,keepdims=True));nt=np.stack([(nh*T).sum(-1),(nh*B).sum(-1),(nh*n).sum(-1).clip(.2,1)],-1);nt=nz(nt)
    S=lambda f,p,od=1:nd.map_coordinates(f,((p-o.lo)/o.step).T,order=od,mode='nearest');occ=0
    for h,k in((.35,.9),(.8,.7),(1.6,.55),(3.,.45)):occ=occ+k*np.clip((h-S(o.F,X+nh*h))/h,0,1)
    cav=[S(nd.gaussian_filter(o.F,g_)-o.F,X) for g_ in(2.,5.)]                         # + is a ridge, - is a groove
    # along and across, from the fine net, for the mass that owns the place
    P=np.asarray(H.vertices);best=np.full(len(P),1e9);own=np.zeros(len(P),int);al=np.zeros(len(P));ac=np.zeros(len(P));u_=np.zeros(len(P));bs=S(np.zeros((2,2,2)),P[:1])
    for k,(M_,St) in enumerate(zip(o.M,o.St)):
        L=np.linalg.norm(np.diff(St[0][0],axis=0),axis=1).sum();e=np.where(cKDTree(np.concatenate([p[0] for p in St])).query(P,workers=-1,distance_upper_bound=M_.w+1.6)[0]<1e8)[0]
        if not len(e):continue
        Q=P[e];c0=dist(Q,*[np.ascontiguousarray(z,np.float64) for z in St[0]],o.pw);dm=c0[0].astype(float)
        for p in St[1:]:dm=np.minimum(dm,dist(Q,*[np.ascontiguousarray(z,np.float64) for z in p],o.pw)[0])
        z=dm<best[e];y=e[z];best[y]=dm[z];own[y]=k;al[y]=c0[1][z]*L;u_[y]=c0[1][z];ac[y]=c0[2][z]*np.interp(c0[1][z],np.linspace(0,1,len(St[0][3])),St[0][3])
    j=i[:,0];same=own[i]==own[j][:,None];g2=np.exp(-(d/.15)**2)*same+1e-9;g2/=g2.sum(1,keepdims=True);mix=lambda q:(q[i]*g2).sum(1);return dict(m=m,X=X,n=nh,nt=nt,occ=occ,r1=cav[0],r2=cav[1],own=own[j],al=mix(al),ac=mix(ac),u=mix(u_),far=best[j],size=size)

class Skin:
    """the real skin of a hero around an upright axis: hair at the edge is laid on it, so it grows out of the head and ends on the neck. P: points of head and scalp, ear: box (y0,y1,z0,z1) that is left out"""
    def __init__(o,P,ax=-3.,ear=(-3.6,3.4,130.6,139.)):
        P=P[~((P[:,1]>ear[0])&(P[:,1]<ear[1])&(P[:,2]>ear[2])&(P[:,2]<ear[3]))];o.ax=ax;a=np.arctan2(P[:,0],-(P[:,1]-ax));r=np.hypot(P[:,0],P[:,1]-ax);k=o.q(a,P[:,2]);u=np.unique(np.round(k*14).astype(int),axis=0,return_inverse=True)[1].ravel();mx=np.full(u.max()+1,-1.);np.maximum.at(mx,u,r);g=r>mx[u]-.25;o.R=RBFInterpolator(k[g],r[g],neighbors=30,smoothing=.02,kernel='linear')
    def q(o,a,z):return np.stack([np.cos(a),np.sin(a),np.asarray(z)/9.],-1)
    def at(o,az,z,h=0.):a=np.radians(az);r=float(o.R(o.q(np.array([a]),np.array([z],float)))[0])+h;return V(np.sin(a)*r,o.ax-np.cos(a)*r,z)
    def lay(o,path,w,h=None,**k):
        """a small flat hair. path: (way around in degrees, height z, height over the skin), root to tip. A root at -.3 starts inside the skin"""
        a=np.radians(path[len(path)//2][0]);return Mass([o.at(*p) for p in path],w,h or w*.42,**{'out':(np.sin(a),-np.cos(a),.05),'root':.5,'groove':.6,**k})
def scalp(pic,v,uv,T,roots,color,keep=None,flip=True,above=None,rag=.10,soft=.55):
    """the skin under the hair takes the color of the root, with a soft ragged edge. A safety net for thin places, never in place of hair. keep: function of the points, True where the skin stays (ears)"""
    a=np.asarray(pic.convert('RGB')).astype(float).copy();S=len(a);U=uv.astype(float).copy()
    if flip:U[:,1]=1-U[:,1]
    F_,W_=raster(U,T.astype(np.int64),S);m=F_>=0;t=T[F_[m]].astype(np.int64);X=(v[t]*W_[m][...,None]).sum(1);C=[curve(q.P,24)[2:17] for q in roots];P=np.concatenate(C);R=np.concatenate([np.full(15,q.w) for q in roots]);d,i=cKDTree(P).query(X,8);e=(d/R[i]).min(1)
    r=np.random.default_rng(3);n=nd.gaussian_filter(r.standard_normal((400,400)),(1.2,6));n/=n.std();g=nd.map_coordinates(n,[np.degrees(np.arctan2(X[:,0],-(X[:,1]+3)))*2.2%400,X[:,2]*6%400],order=1,mode='grid-wrap');k=1-sm((e-.75-rag*g)/soft)
    if above is not None:k=np.maximum(k,above(X,g) if callable(above) else sm(X[:,2]-above))      # a number: all above it. a function of points and noise: a drawn hairline
    if keep is not None:k=k*(~keep(X))
    a[m]+=(np.array(color,float)-a[m])*(.92*k)[:,None];return Image.fromarray(a.clip(0,255).astype(np.uint8))
INGGO=((41,21,14),(70,39,24),(110,65,38),(138,56,25),(26,13,10))      # root, body, light end, warm stroke, deepest groove
INK=BLACK=((19,19,20),(36,37,38),(66,69,72),(48,53,62),(9,9,10),(11,11,12))
def paint(S_,b,out,pal=INGGO,warm=.42,shine=(150,104,80),at=.36,wide=.085,hairs=.035):
    """color, fine normals and roughness from the bake: out_c.png, out_n.png, out_r.png. Colors come from the sheet of the hero"""
    own,u,al,ac=b['own'],b['u'],b['al'],b['ac'];n=len(own);r=np.random.default_rng(4);W=np.array([q.w for q in S_.M]);L=al/np.maximum(u,1e-3);free=sm((b['far']+.02)/.35)      # 1: the base, no mass near
    # strokes that follow the hair: noise long along the mass, thin across
    def strokes(along,across,seed):
        R=np.random.default_rng(seed);z=nd.gaussian_filter(R.standard_normal((900,900)),(along*20,across*20),mode='wrap');z/=z.std();o=R.uniform(0,900,(len(S_.M),2));return nd.map_coordinates(z,[(al*20+o[own,0])%900,(ac*20*(1+.8*u)+o[own,1])%900],order=1,mode='grid-wrap')
    big,mid,fine=strokes(5.,.42,1),strokes(3.,.17,2),strokes(2.2,.06,3)
    m=b['m'];SZ=len(m);C=lambda *a:np.array(a,float);lay=lambda c,k,a:c+(k-c)*a[:,None]
    DARK,BASE,LIGHT,WARM,DEEP=(C(*q) for q in pal[:5]);HOLE=C(*(pal[5] if len(pal)>5 else (33,15,10)))
    g=sm((u-.05)/.9);c=DARK+(BASE-DARK)*sm(g*1.7)[:,None];c=lay(c,LIGHT,.42*sm((u-.45)/.5))
    c=lay(c,BASE*1.12,.45*sm((big-.1)/1.2));c=lay(c,DARK*.92,.50*sm((-big-.2)/1.2));c=lay(c,LIGHT,.30*sm((mid-.6)/1.));c=lay(c,DARK*.85,.28*sm((-mid-.7)/1.));c*=(1+hairs*np.clip(fine,-2,2)+.8*(hairs-.035)*np.clip(mid,-2,2))[:,None]
    hot=r.random(len(S_.M))<warm;c=lay(c,WARM,.55*hot[own]*np.exp(-((ac/W[own]-.12)/.26)**2)*sm((u-.18)/.2)*(1-sm((u-.72)/.2))*sm((big+.9)/1.2))                       # the red strokes of the sheet, one on some of the spikes
    rg,rv=np.clip(b['r2']/.30,0,1.4),np.clip(-b['r2']/.28,0,1.4);fg,fv=np.clip(b['r1']/.09,0,1.3),np.clip(-b['r1']/.08,0,1.3)
    c=lay(c,LIGHT*1.08,.34*rg*(1-.5*b['occ'].clip(0,1)));c=lay(c,LIGHT*1.18,.26*fg);c=lay(c,DEEP,.50*np.minimum(rv,1));c=lay(c,DEEP,.40*np.minimum(fv,1))
    o=sm(b['occ']/1.7);c=lay(c,HOLE,.74*o);up=b['n'][:,2];c*=(1+.07*np.clip(up,-1,1))[:,None]
    # one soft band of shine per mass with a ragged edge, only on what looks up and out
    band=np.exp(-((u-at-.05*np.clip(mid,-2,2)*wide/.085-.03*big)/wide)**2)*sm((up+.25)/.7)*(1-o)*sm((b['r2']+.1)/.2);c=lay(c,C(*shine),.42*band*sm((mid+1.2)/1.6))
    c=lay(c*.78,DARK*1.05,.6*(1-sm(u/.16)));rough=190+45*(1-sm(u/.2))-62*band-14*rg+26*o+5*np.clip(fine,-2,2);c=c.clip(8,235)
    pic=np.zeros((SZ,SZ,3))+DARK;nor=np.zeros((SZ,SZ,3))+C(127.5,127.5,255);rou=np.full((SZ,SZ),170.);pic[m]=c;hh=.010*fine+.018*mid;nt=b['nt'].copy();nor[m]=nt*127.5+127.5;rou[m]=rough
    O_=np.full((SZ,SZ),-1);O_[m]=own;bd=np.zeros((SZ,SZ),bool)
    for ax in(0,1):d_=(np.diff(O_,axis=ax)!=0)&(np.minimum(O_.take(range(1,SZ),ax),O_.take(range(SZ-1),ax))>=0);bd|=np.pad(d_,[(0,1) if a==ax else (0,0) for a in(0,1)])
    wt=nd.gaussian_filter(bd.astype(np.float32),4);wt=np.clip(wt/.10,0,1)[...,None]      # where two masses meet the paint melts, no steps
    wm=nd.gaussian_filter(m.astype(np.float32),3.)[...,None]+1e-6;pic=np.where(m[...,None],pic*(1-wt)+wt*np.stack([nd.gaussian_filter(pic[...,k]*m,3.) for k in range(3)],-1)/wm,pic)
    ix=nd.distance_transform_edt(~m,return_distances=False,return_indices=True);pic,nor,rou=pic[tuple(ix)],nor[tuple(ix)],rou[tuple(ix)]
    for k,a in(('c',pic),('n',nor),('r',np.repeat(rou[...,None],3,2))):Image.fromarray(a.clip(0,255).astype(np.uint8)).save(f'{out}_{k}.png')
