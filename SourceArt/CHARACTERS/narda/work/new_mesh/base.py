# all parts of the new hero mesh in one file: old parts that stay, new arms, legs, glasses, necklace, soles, and clean weights
import json,collections
from geo import *
W_='../';S=149.68;C=np.load(W_+'clips0.npz');X=np.load('../ready/fix.npz');HZ=np.load('../ready/hair.npz');M=np.load('../ready/m.npz');T=C['tri'].astype(int);lab=X['lab'];OC=C['co']*S;co=np.load('leg.npz')['co'];hair=np.zeros(len(co),bool);hair[X['hair']]=1
N=[str(x) for x in C['names']]+[str(x) for x in HZ['names']];ix={b:i for i,b in enumerate(N)};H=np.r_[C['rest'][:,:3,3]*S,HZ['head']*S];nb=len(N);h=lambda b:H[ix[b]]
WD=np.zeros((len(co),nb));
for k in range(4):np.add.at(WD,(np.arange(len(co)),HZ['wi'][:,k]),HZ['ww'][:,k])
blink=[(M['sk_eyeBlink'+s]-M['b_v'])*S for s in('Left','Right')]
fl=lab[T[:,0]].copy();fl[hair[T].sum(1)>=2]=18
# the old glasses hang on the hair piece: one loose shell of 104 faces
I=np.where(fl==18)[0];p={}
def f(a):
    p.setdefault(a,a)
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
ed=collections.defaultdict(list)
for i in I:
    for a,b in((0,1),(1,2),(2,0)):ed[tuple(sorted((T[i][a],T[i][b])))].append(i)
for v in ed.values():
    for q in v[1:]:p[f(q)]=f(v[0])
g=collections.defaultdict(list)
for i in I:g[f(i)].append(i)
old=[v for v in g.values() if len(v)<200];print('old glasses faces taken out',sum(map(len,old)));fl[np.concatenate(old)]=-1
PT=[]     # name, points, faces, weights, first place of the points, along and around values
def part(name,V,F,W,OP=None,par=None,bl=None,cl=None):
    V=np.asarray(V,float);PT.append(dict(name=name,cl=np.zeros(len(F),int) if cl is None else np.asarray(cl),V=V,F=[list(map(int,x)) for x in F],W=W,OP=V.copy() if OP is None else OP,par=np.zeros((len(V),2)) if par is None else np.asarray(par,float),bl=np.zeros((2,len(V),3)) if bl is None else bl))
def take(name,ls):
    k=np.isin(fl,ls);t=T[k];u=np.unique(t);m=np.full(len(co),-1);m[u]=np.arange(len(u));part(name,co[u],m[t],WD[u].copy(),OC[u],None,np.array([b[u] for b in blink]));return u
take('skirt',[4]);U=take('leg',[2]);take('head',[8,9,10,16,17]);take('band',[11]);take('hair',[18]);take('shirt',[5]);take('strap',[3,14])
G={p['name']:p for p in PT}
hd=G['head'];q=hd['V'];ad=[set() for _ in q]
for t in hd['F']:
    for a in range(3):ad[t[a]].update((t[(a+1)%3],t[(a+2)%3]))
dx,dz=np.abs(q[:,0])-4.25,q[:,2]-133.0;w=sm((3.9-np.hypot(dx*.8,dz))/1.1)*(((dx/2.2)**2+(dz/1.2)**2)>1)*(q[:,1]<-6)*(q[:,2]<132.6)*.55;y=q.copy()
for _ in range(5):y=y+(np.array([y[list(a)].mean(0) if a else y[i] for i,a in enumerate(ad)])-y)*w[:,None]
print('lower lids evened, most cm',np.abs(y-q).max().round(2));hd['V']=y
# hair stands off the shirt: at least 1.1 cm outside of the cloth on the back
sh=G['shirt'];hr=G['hair'];sT=np.array(sh['F']);vn=np.zeros_like(sh['V']);fn=np.cross(sh['V'][sT[:,1]]-sh['V'][sT[:,0]],sh['V'][sT[:,2]]-sh['V'][sT[:,0]])
for i in range(3):np.add.at(vn,sT[:,i],fn)
V=hr['V'];cl=closest(sh['V'],sT,V,40);fc=sh['V'][sT].mean(1);
def sd(P):
    c=closest(sh['V'],sT,P,30);_,i=cKDTree(fc).query(c,k=6);n=nz(fn[i].sum(1));d=((P-c)*n).sum(1);return d,n,np.linalg.norm(P-c,axis=1)
adj=[set() for _ in V]
for t in hr['F']:
    for a in range(3):adj[t[a]].update((t[(a+1)%3],t[(a+2)%3]))
z=V[:,2];area=(z<119)&(V[:,1]>-6);GAP=1.1;D=np.zeros_like(V)
for it in range(40):
    d,n,di=sd(V+D);out=np.where((d<0)|(di<GAP),GAP-np.where(np.abs(d)<di*.3,np.sign(d+1e-9)*di,d),0)*area;out=np.clip(out,0,3.2)*sm((119.5-z)/3)
    # push to the side the cloth faces, mostly back
    dr=nz(n*np.array([.6,1,.25])+np.array([0,.35,0]));D+=dr*(out*.6)[:,None]
    if it<34:D=.55*D+.45*np.array([D[list(a)].mean(0) for a in adj])
d,n,di=sd(V+D);print('hair moved most cm',np.linalg.norm(D,axis=1).max().round(2),'hair points under the cloth before',int(((sd(V)[0]<0)&area).sum()),'after',int(((d<0)&area&(z<117)).sum()));hr['V']=V+D
# weights that keep bones straight -------------------------------------------------
def ramp(u,ks,bs,W,rows):
    # u along the bone, ks where each bone has all the weight
    for i,b in enumerate(bs):
        w=np.interp(u,ks,np.eye(len(ks))[i]);W[rows,ix[b]]+=w
def along(P,a,b):d=b-a;return (P-a)@d/(d@d)
lg=G['leg'];P=lg['V'];W0=lg['W'].copy();W=np.zeros_like(W0)
for q,s in(('_l',1),('_r',-1)):
    r=np.where(P[:,0]*s>=0)[0];th,kn,an=h('thigh'+q),h('calf'+q),h('foot'+q);ut=along(P[r],th,kn);uc=along(P[r],kn,an);Lc=np.linalg.norm(an-kn)
    bis=nz(nz(kn-th)+nz(an-kn));k=(P[r]-kn)@bis;w=sm((k+4.6)/9.2)         # 1 under the knee, blend over the knee cap only
    a=np.zeros_like(W);ramp(ut,[.10,.45,.9],['thigh'+q,'thigh_twist_01'+q,'thigh_twist_02'+q],a,r) if False else a.__setitem__((r,ix['thigh'+q]),1)
    b=np.zeros_like(W);ramp(uc,[.35,.62,.86],['calf'+q,'calf_twist_02'+q,'calf_twist_01'+q],b,r)
    M_=a[r]*(1-w)[:,None]+b[r]*w[:,None];lo=sm((uc-.93)/.13)[:,None];foot=W0[r]*np.isin(np.arange(nb),[ix['foot'+q],ix['ball'+q]]);fs=foot.sum(1);foot=np.where((fs>.05)[:,None],foot/np.maximum(fs,1e-6)[:,None],np.eye(nb)[ix['foot'+q]]);foot2=np.eye(nb)[ix['foot'+q]]*(1-sm((uc-1.0)/.12))[:,None]+foot*sm((uc-1.0)/.12)[:,None]
    M_=M_*(1-lo)+foot2*lo;hi=sm((.42-ut)/.3)[:,None];W[r]=M_*(1-hi)+W0[r]*hi
lg['W']=W
# arms -------------------------------------------------------------------------------
HD=np.load('hand.npz')
for q in'lr':
    V,F=HD['V'+q],HD['F'+q];Q='_'+q;A,E,R=h('upperarm'+Q),h('lowerarm'+Q),h('hand'+Q);W=np.zeros((len(V),nb));al=np.arange(len(V));uu=along(V,A,E);uf=along(V,E,R);bis=nz(nz(E-A)+nz(R-E));k=(V-E)@bis;w=sm((k+2.7)/5.4)
    a=np.zeros_like(W);ramp(uu,[.12,.45,.80],['upperarm_twist_01'+Q,'upperarm_twist_02'+Q,'upperarm'+Q],a,al);b=np.zeros_like(W);ramp(uf,[.18,.50,.86],['lowerarm'+Q,'lowerarm_twist_02'+Q,'lowerarm_twist_01'+Q],b,al);W=a*(1-w)[:,None]+b*w[:,None]
    m0=h('middle_01'+Q);gd=nz(m0-R);d2=(V-R)@nz(nz(R-E)+gd);w=sm((d2+1.3)/2.6)[:,None];hw=np.zeros_like(W);hw[:,ix['hand'+Q]]=1
    # palm: each finger's palm bone carries the outer half of the palm
    ku=h('pinky_01'+Q)-h('index_01'+Q);kx=(V-h('index_01'+Q))@ku/(ku@ku);um=(V-R)@gd/np.linalg.norm(m0-R);pm=np.zeros_like(W);ramp(kx,[0,.36,.68,1.],[f+'_metacarpal'+Q for f in('index','middle','ring','pinky')],pm,al);c=(sm((um-.25)/.5)*.7)[:,None];hw=hw*(1-c)+pm*c
    # fingers: the chain a point lies closest to, faces of the hand tell which finger it belongs to
    ch={f_:[h(f'{f_}_0{i}{Q}') for i in(1,2,3)] for f_ in('thumb','index','middle','ring','pinky')};D_=[];nm=list(ch)
    for f_ in nm:
        J=ch[f_];J=J+[J[2]+nz(J[2]-J[1])*2.6];st=[J[0]*.0+J[0]]+J[1:];best=np.full(len(V),1e9)
        for i in range(3):
            t=np.clip(along(V,J[i],J[i+1]),0,1);best=np.minimum(best,np.linalg.norm(V-(J[i]+np.outer(t,J[i+1]-J[i])),axis=1))
        D_.append(best)
    D_=np.array(D_).T;fi=D_.argmin(1);fw=np.zeros_like(W);amt=np.zeros(len(V))
    for j,f_ in enumerate(nm):
        J=ch[f_];L=[np.linalg.norm(J[1]-J[0]),np.linalg.norm(J[2]-J[1])];d=[nz(J[1]-J[0]),nz(nz(J[1]-J[0])+nz(J[2]-J[1])),nz(J[2]-J[1])];r=np.where(fi==j)[0];s0=(V[r]-J[0])@d[0];b2=sm(((V[r]-J[1])@d[1]+.42)/.84);b3=sm(((V[r]-J[2])@d[2]+.36)/.72);b2=np.maximum(b2,b3)
        fw[r,ix[f'{f_}_01{Q}']]=1-b2;fw[r,ix[f'{f_}_02{Q}']]=b2-b3;fw[r,ix[f'{f_}_03{Q}']]=b3
        amt[r]=sm((s0+.55)/1.5) if f_!='thumb' else sm((s0-.2)/2.2)*sm((3.4-D_[r,j])/1.4)
        if f_=='thumb':
            # the thumb pad belongs half to the palm
            amt[r]=np.maximum(amt[r]*.75,sm((s0-2.0)/1.2))
    amt=amt[:,None];hw=hw*(1-amt)+fw*amt;W=W*(1-w)+hw*w
    # even over neighbours in palm and webs
    ad=[set() for _ in V]
    for t in F:
        for i in range(4):ad[t[i]].add(t[(i+1)%4]);ad[t[(i+1)%4]].add(t[i])
    for _ in range(2):W=.65*W+.35*np.array([W[list(a_)].mean(0) for a_ in ad])
    s=nz(np.cross(gd,HD['up'+q]));par=np.c_[(V-R)@gd,(V-R)@HD['up'+q]];F=F if q=='r' else F
    c=V[F].mean(1);nn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);ax=A+np.outer(np.clip(along(c,A,E),0,1),E-A);u_=along(c,A,E)<.7
    if (((c-ax)*nn).sum(1)[u_]>0).mean()<.5:F=F[:,::-1]
    part('arm_'+q,V,F,W,None,par,None,HD['K'+q])
# soles: one smooth outline with rounded edges -----------------------------------------------
for q,ls in(('l',[13]),('r',[1])):
    t=T[np.isin(fl,ls)];u=np.unique(t);P=co[u];w=WD[u];c=P[:,:2].mean(0);fw_=nz(h('ball_'+q)[:2]-h('foot_'+q)[:2]);an=np.linspace(0,2*np.pi,22,False);sd_=np.array([-fw_[1],fw_[0]]);x=(P[:,:2]-c)@fw_;y=(P[:,:2]-c)@sd_
    ln=np.linspace(x.min(),x.max(),60);hi=np.array([y[np.abs(x-l)<1.3].max() for l in ln]);lo=np.array([y[np.abs(x-l)<1.3].min() for l in ln]);
    from scipy.ndimage import gaussian_filter1d as gf
    hi=gf(hi,3);lo=gf(lo,3);X0,X1=x.min(),x.max();tt=(1-np.cos(an))/2;xx=X0+(X1-X0)*(1-tt);half=np.sqrt(np.clip(1-((xx-(X0+X1)/2)/((X1-X0)/2))**6,0,1));mid=np.interp(xx,ln,(hi+lo)/2);wd=np.interp(xx,ln,(hi-lo)/2);yy=mid+np.where(np.sin(an)>=0,1,-1)*wd*half;z0,z1=P[:,2].min(),np.percentile(P[:,2],97)
    pts=[];
    for zz,k in((z0,.93),(z0+.35,1.),(z1-.3,1.),(z1,.95)):
        pts+= [np.r_[c+fw_*((a-(X0+X1)/2)*k+(X0+X1)/2)+sd_*((b-m)*k+m),zz] for a,b,m in zip(xx,yy,mid)]
    n=22;F=[[r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i] for r in range(3) for i in range(n)]
    for r,rev in((0,1),(3,0)):
        # strips of quads across
        for i in range(n//2-1):
            a,b,c_,d_=i,i+1,(n-1-i),(n-i)%n
            if i==0:qf=[r*n+0,r*n+1,r*n+n-1]
            else:qf=[r*n+i,r*n+i+1,r*n+n-1-i,r*n+n-i]
            F.append(qf[::-1] if rev else qf)
        F.append([r*n+n//2-1,r*n+n//2,r*n+n//2+1][::-1] if rev else [r*n+n//2-1,r*n+n//2,r*n+n//2+1])
    V=np.array(pts);cc=V.mean(0);f0=F[5];sg=np.cross(V[f0[1]]-V[f0[0]],V[f0[2]]-V[f0[0]])@(V[f0].mean(0)-cc)
    if sg<0:F=[a[::-1] for a in F]
    _,i=cKDTree(P).query(V);part('sole_'+q,V,F,w[i]);print('sole',q,'z',z0.round(2),z1.round(2),'faces',len(F))
# glasses: narrow silver rectangles ------------------------------------------------------------
hd=G['head'];hT=np.array(hd['F']);hV=hd['V']
def face_y(x,z):
    t=ray(hV,hT,np.array([[x,-40.,z]]),np.array([[0,1.,0]]),'near')[0];return -40+t if np.isfinite(t) else 0.
V=[];F=[];cx,cz,hw,hh_,rc=4.35,132.35,3.45,1.62,.62
def loop(s):
    o=[]
    for(sx,sz,a0)in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for a in(0,45,90):
            t=np.radians(a0+a);o.append((s*(cx+sx*(hw-rc)+rc*np.cos(t)),cz+sz*(hh_-rc)+rc*np.sin(t)))
    return o
need=max(-face_y(x,z_)-.0*abs(x)+.028*x*x for s in(1,-1) for x,z_ in loop(s)+[(0,cz+.5),(1.,cz+.3)]);Y0=-(need+.45);fy=lambda x:Y0+.028*x*x;print('glasses front at y',round(Y0,2),'face at the eye',round(face_y(cx,cz),2))
def tube(path,closed,wd,ht,nrm):
    b=len(V);n=len(path);path=np.array(path)
    for i in range(n):
        d=nz(path[(i+1)%n]-path[i-1]) if closed or 0<i<n-1 else nz(path[min(i+1,n-1)]-path[max(i-1,0)]);nn=nz(np.array(nrm)-d*(np.array(nrm)@d));sd_=np.cross(d,nn)
        for a,e in((1,1),(1,-1),(-1,-1),(-1,1)):V.append(path[i]+sd_*wd/2*a+nn*ht/2*e)
    for i in range(n if closed else n-1):
        for k in range(4):F.append([b+i*4+k,b+i*4+(k+1)%4,b+((i+1)%n)*4+(k+1)%4,b+((i+1)%n)*4+k])
    if not closed:F.append([b,b+1,b+2,b+3][::-1]);F.append([b+(n-1)*4+k for k in range(4)])
for s in(1,-1):tube([[x,fy(x),z_] for x,z_ in loop(s)],True,.30,.34,(0,-1,0))
xb=cx-hw;tube([[x,fy(x)-.12*(1-(x/xb)**2),cz+.55+.22*(1-(x/xb)**2)] for x in(-xb,-xb*.4,xb*.4,xb)],False,.28,.32,(0,-1,0))
for s in(1,-1):
    xo=cx+hw;ear=max(abs(hV[(np.abs(hV[:,1]+1)<2)&(np.abs(hV[:,2]-134)<2)][:,0]).max()*.86,9.2);z0=cz+.75
    # past the temple without touching the skin
    def side(y,z_):
        t=ray(hV,hT,np.array([[s*40.,y,z_]]),np.array([[-s*1.,0,0]]),'near')[0];return 40-t if np.isfinite(t) else 0
    pa=[[s*(xo-.05),fy(xo),z0],[s*(xo+.42),fy(xo)+.25,z0]]
    for y,z_ in((-7.,z0+.1),(-4.2,z0+.35),(-1.9,z0+.55)):pa.append([s*max(side(y,z_)+.32,xo+.5),y,z_])
    e=pa[-1];pa+=[[e[0]-s*.25,e[1]+1.5,e[2]-.2],[e[0]-s*.6,e[1]+2.6,e[2]-1.7]]
    tube(pa,False,.26,.36,(s,0,0) if False else (0,0,1))
W=np.zeros((len(V),nb));W[:,ix['head']]=1;part('glasses',V,F,W)
V=np.array(V);F=np.array(F);nn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]])
# necklace: one cord round the neck and one stone ------------------------------------------------
sv=np.r_[sh['V'],hV];sF=np.r_[sT,hT+len(sh['V'])];sW=np.r_[sh['W'],hd['W']];keep=(sv[sF][:,:,2].max(1)<122.5);sF=sF[keep]
ctl=np.array([[0,6.2,119.3],[2.9,5.6,119.4],[5.3,3.0,119.0],[6.0,-.4,117.4],[5.2,-4.6,114.9],[3.1,-8.2,111.9],[.55,-10.8,109.3]]);cu=np.r_[ctl,(ctl*[-1,1,1])[::-1][:-1]]
from scipy.interpolate import splprep,splev
tck,_=splprep(np.r_[ctl[0:],].T,s=0,k=3);hs_=np.array(splev(np.linspace(0,1,16),tck)).T
sfn=np.cross(sv[sF[:,1]]-sv[sF[:,0]],sv[sF[:,2]]-sv[sF[:,0]]);skd=cKDTree(sv[sF].mean(1))
def onto(P,r):
    c=closest(sv,sF,P,40);_,i=skd.query(c,k=5);n=nz(sfn[i].sum(1));return c+n*r
CR=.36;pth=np.r_[hs_,(hs_*[-1,1,1])[::-1][1:-1]]
tz=pth[:,2].copy();mir=(-np.arange(len(pth)))%len(pth)
for _ in range(30):
    pth=onto(pth,CR+.14);pth=.5*pth+.25*np.roll(pth,1,0)+.25*np.roll(pth,-1,0);pth[:,2]+=(tz-pth[:,2])*.55;pth=(pth+pth[mir]*[-1,1,1])/2
lo_=pth[:,2].argmin();pth=np.where(True,onto(pth,CR+.10),pth)
n=len(pth);V=[];par=[];F=[];sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[pth,pth[:1]],axis=0),axis=1))];R_=6
for i in range(n):
    d=nz(pth[(i+1)%n]-pth[i-1]);c=closest(sv,sF,pth[i:i+1],20)[0];u=nz(pth[i]-c);u=nz(u-d*(u@d));v=np.cross(d,u)
    for k in range(R_):a=2*np.pi*k/R_;V.append(pth[i]+(u*np.cos(a)+v*np.sin(a))*CR);par.append([sl[i],a])
for i in range(n):
    for k in range(R_):F.append([i*R_+k,((i+1)%n)*R_+k,((i+1)%n)*R_+(k+1)%R_,i*R_+(k+1)%R_])
V=np.array(V);_,j=cKDTree(sv[np.unique(sF)]).query(pth,k=4);us=np.unique(sF);pw=np.array([sW[us[a]].mean(0) for a in j]);
for _ in range(3):pw=(pw+np.roll(pw,1,0)+np.roll(pw,-1,0))/3
part('cord',V,F,np.repeat(pw,R_,0),None,par);low=pth[pth[:,2].argmin()];print('cord',n,'rings, lowest point',low.round(1),'length',sl[-1].round(1))
# the stone: flat river pebble, 10 by 5, hangs from the lowest point and lies on the cloth
sc=low+[-low[0],0,-2.15];sy=face=ray(sv,sF,np.array([[0,-40.,sc[2]]]),np.array([[0,1.,0]]),'near')[0]-40;sc[1]=min(sy-.72,low[1]+.2);V=[];F=[];par=[];na,nr=12,5;rx,ry,rz=1.42,.62,1.78
for i in range(1,nr+1):
    b=np.pi*i/(nr+1)
    for k in range(na):
        a=2*np.pi*k/na;wob=1+.05*np.sin(2*a+.8)+.04*np.sin(3*a+2);V.append(sc+[rx*wob*np.cos(a)*np.sin(b)**.8,-ry*np.cos(b),rz*wob*np.sin(a)*np.sin(b)**.8]);par.append([np.cos(a)*np.sin(b),np.sin(a)*np.sin(b)])
V+= [sc+[0,-ry,0],sc+[0,ry,0]];par+=[[0,0],[0,0]]
for i in range(nr-1):
    for k in range(na):F.append([i*na+k,(i+1)*na+k,(i+1)*na+(k+1)%na,i*na+(k+1)%na])
for k in range(0,na,2):F.append([len(V)-2,k,k+1,(k+2)%na]);b=(nr-1)*na;F.append([len(V)-1,b+(k+2)%na,b+k+1,b+k])
V=np.array(V);w0=sW[us[cKDTree(sv[us]).query(sc,k=6)[1]]].mean(0);n0=np.cross(V[F[0][1]]-V[F[0][0]],V[F[0][2]]-V[F[0][0]])@(V[F[0]].mean(0)-sc);F=[a[::-1] for a in F] if n0<0 else F;part('stone',V,F,np.repeat(w0[None],len(V),0),None,par)
# cord wrapped over the stone: a loop over the top and one band across
V=[];F=[];par=[]
def cordy(pt,closed,r=.2,R_=5,up=(0,-1,0)):
    b=len(V);n=len(pt);pt=np.array(pt);s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pt,axis=0),axis=1))]
    for i in range(n):
        d=nz(pt[(i+1)%n]-pt[i-1]) if closed else nz(pt[min(i+1,n-1)]-pt[max(i-1,0)]);u=nz(pt[i]-sc);u=nz(u-d*(u@d));v=np.cross(d,u)
        for k in range(R_):a=2*np.pi*k/R_;V.append(pt[i]+(u*np.cos(a)+v*np.sin(a))*r);par.append([s_[i],a])
    for i in range(n if closed else n-1):
        for k in range(R_):F.append([b+i*R_+k,b+((i+1)%n)*R_+k,b+((i+1)%n)*R_+(k+1)%R_,b+i*R_+(k+1)%R_])
e=lambda a,x0=0.:[x0,-(ry+.06)*np.cos(a)*np.sqrt(max(1-(x0/rx)**2,0)),(rz+.08)*np.sin(a)*np.sqrt(max(1-(x0/rx)**2,0))]
def dia(t,zz,n=9):
    # a turn of cord round the pebble in a slanted plane
    o=[]
    for a in np.linspace(0,2*np.pi,n,False):
        dx,dz=np.cos(t)*np.cos(a),np.sin(t)*np.cos(a);R=1/np.sqrt((dx/(rx+.06))**2+(np.sin(a)/(ry+.08))**2+(dz/(rz+.06))**2);o.append(sc+[dx*R,-np.sin(a)*R,dz*R+zz])
    return o
for t in(.62,-.62):cordy(dia(t,.18),True,.17,4)
# the knot that joins cord and stone
top=sc+[0,-.05,rz+.05];cordy([top+[0,0,-.1],(top+low)/2+[0,-.25,0],low+[0,-.12,.25]],False,.34,6);part('wrap',V,F,np.repeat(w0[None],len(V),0),None,par)
# together --------------------------------------------------------------------------------------
of=0;V=[];F=[];FP=[];VP=[];WA=[];OP=[];PA=[];BL=[]
for i,p in enumerate(PT):
    V.append(p['V']);F+=[[a+of for a in f_]+([-1] if len(f_)==3 else []) for f_ in p['F']];FP+=[i]*len(p['F']);VP+=[i]*len(p['V']);WA.append(p['W']);OP.append(p['OP']);PA.append(p['par']);BL.append(p['bl']);of+=len(p['V']);print(p['name'].ljust(9),'points',len(p['V']),'triangles',sum(len(f_)-2 for f_ in p['F']))
W=np.concatenate(WA);o=np.argsort(-W,1)[:,:4];ww=np.take_along_axis(W,o,1);ww[ww<.012]=0;ww/=ww.sum(1)[:,None];F=np.array(F);print('all points',of,'triangles',(F[:,3]>=0).sum()+len(F),'bones cut off, most weight lost',(1-np.sort(W,1)[:,-4:].sum(1)/W.sum(1)).max().round(3))
np.savez('base.npz',V=np.concatenate(V),F=F,CL=np.concatenate([p['cl'] for p in PT]),FP=np.array(FP),VP=np.array(VP),wi=o,ww=ww,OP=np.concatenate(OP),par=np.concatenate(PA),bl=np.concatenate(BL,1),parts=np.array([p['name'] for p in PT]),names=np.array(N),H=H)
