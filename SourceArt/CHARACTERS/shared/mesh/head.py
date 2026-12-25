# head: her own quads, with new even rings round both eyes and the mouth, true eyeballs, lids that slide over them
import heapq
from geo import *
from qk import *
z=np.load('base_v43.npz');V=z['V'].copy();Q0=np.load('q_head.npy');Tz=lambda F:np.array([t[:3] for t in F]+[[t[0],t[2],t[3]] for t in F if t[3]>=0])
def comps(F):
    p={}
    def f(a):
        p.setdefault(a,a)
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for a,b in edges(F):p[f(a)]=f(b)
    return np.array([f(t[0]) for t in F])
def bye(F):
    g=list(range(len(F)))
    def f(a):
        while g[a]!=a:g[a]=g[g[a]];a=g[a]
        return a
    for l in edges(F).values():
        for i in l[1:]:g[f(i)]=f(l[0])
    return np.array([f(i) for i in range(len(F))])
c=bye(Q0);big=np.bincount(c).argmax();print('pieces of the old head',np.sort(np.bincount(c))[::-1][:9]);F=Q0[c==big];TH=Tz(F);
EY=dict(l=np.array([4.05,-8.78,133.12]),r=np.array([-4.05,-8.78,133.12]));RB=2.15
VH=V.copy()
def height(x,zz):
    t=ray(VH,TH,np.array([[x,-40.,zz]]),np.array([[0,1.,0]]),'near')[0];return -40+t if np.isfinite(t) else np.nan
def cycle(F,cx,cz,a,b,zmax=1e9,pw=60,ec=.9):
    # shortest closed line of edges round a centre, near an ellipse
    E=edges(F);g=collections.defaultdict(list);cr=[]
    ro=lambda p:np.hypot((p[0]-cx)/a,(p[2]-cz)/b)
    for (u,v),l in E.items():
        m=(V[u]+V[v])/2
        if m[1]>-3 or not .45<ro(m)<1.9 or len(l)!=2:continue
        w=np.linalg.norm(V[u]-V[v])*(1+pw*(max(ro(m)-1,1-ro(m))**2))+ec+9*max(m[2]-zmax,0)
        d0,d1=V[u][2]-cz,V[v][2]-cz
        if (d0<0)!=(d1<0) and m[0]<cx:cr.append((u,v,w));continue
        g[u].append((v,w));g[v].append((u,w))
    best=(1e9,)
    for u,v,w in cr:
        D={u:0};P={};h=[(0,u)]
        while h:
            d,x=heapq.heappop(h)
            if x==v:break
            if d>D[x] or d+w>best[0]:continue
            for y,e in g[x]:
                if d+e<D.get(y,1e9):D[y]=d+e;P[y]=x;heapq.heappush(h,(d+e,y))
        if v in D and D[v]+w<best[0]:
            p=[v]
            while p[-1]!=u:p.append(P[p[-1]])
            best=(D[v]+w,p)
    p=best[1];A=np.unwrap(np.arctan2(V[p][:,2]-cz,V[p][:,0]-cx));return p if A[-1]>A[0] else p[::-1]
def cutout(F,loop,cx,cz):
    # the faces inside the loop. The loop splits the sheet: the biggest area is always the outside, also for a loop that bends inward
    E=edges(F);cut={tuple(sorted(x)) for x in zip(loop,loop[1:]+loop[:1])};ad=collections.defaultdict(list)
    for e,l in E.items():
        if e not in cut:
            for i in l:ad[i]+=[j for j in l if j!=i]
    co={};sz=[]
    for i in range(len(F)):
        if i in co:continue
        co[i]=len(sz);st=[i];k=0
        while st:
            x=st.pop();k+=1
            for y in ad[x]:
                if y not in co:co[y]=len(sz);st.append(y)
        sz.append(k)
    big=int(np.argmax(sz));side={co[i] for e in cut for i in E[e]}-{big};assert side,'the loop does not split the sheet'
    r={i for i in co if co[i] in side};assert len(r)<.4*len(F),len(r);return r
def even(L,it=14,top=1e9):
    # the outer line gets smooth: its points slide along the skin, the points around follow
    nb=collections.defaultdict(set)
    for a,b in edges(F):nb[a].add(b);nb[b].add(a)
    V0=V.copy();n=len(L);fr=V[:,2]>top;r1={j for i in L for j in nb[i]}-set(L);r2={j for i in r1 for j in nb[i]}-set(L)-r1
    for k in range(it):
        q=V[L];m=(np.roll(q,1,0)+np.roll(q,-1,0))/2;m2=(np.roll(q,2,0)+np.roll(q,-2,0))/2;V[L]=q+.55*((4*m-m2)/3-q)+(.12*(m-q) if k<5 else 0)
        for R,w in((r1,.35),(r2,.2)):
            R=list(R);V[R]=V[R]+w*(np.array([V[list(nb[i])].mean(0) for i in R])-V[R])
        a=list(L)+list(r1)+list(r2);V[a]=closest(V0,TH,V[a],30);V[fr]=V0[fr]
from scipy.interpolate import RBFInterpolator,PchipInterpolator
P=list(V);NF=[];kill=set();ring={};BL=np.zeros((2,0,3));TAG={}
def add(p,t=None):
    P.append(np.asarray(p,float))
    if t is not None:TAG[len(P)-1]=t
    return len(P)-1
def rings(R):
    n=len(R[0])
    for A,B in zip(R,R[1:]):
        for i in range(n):NF.append([A[i],A[(i+1)%n],B[(i+1)%n],B[i]])
# --- eyes ---
LX=dict(o=(1.95,.10),i=(-1.78,-.42),up=1.06,lo=-1.0)
def lidline(ph):
    # almond: corner to corner over the top, back under the bottom. ph 0 outer corner, pi inner corner
    xo,zo=LX['o'];xi,zi=LX['i'];t=(1-np.cos(ph))/2;x=xo+(xi-xo)*t;zc=zo+(zi-zo)*t;up=np.sin(ph)>=0;s=np.abs(np.sin(ph))
    return np.array([x,np.where(up,zc+(LX['up']-(zo+zi)/2)*s**.92*(1+.10*np.cos(ph)*-1*s),zc+(LX['lo']-(zo+zi)/2)*s**1.05)]).T
CZ=132.95;CX=4.2
def eye(q):
    s=1 if q=='l' else -1;cb=EY[q];L=cycle(F,s*CX,133.1,3.35,2.75);n=len(L);ins=cutout(F,L,s*CX,133.1);kill.update(ins);sv_=V.copy();even(L);P[:len(V)]=list(V)
    if s<0:L=L[::-1]
    p=V[L]*[s,1,1];ph=np.unwrap(np.arctan2((p[:,2]-CZ)/.62,p[:,0]-CX))      # both eyes are made as a left eye
    # points of the lid line: between even steps and the direction of the outer point
    k0=int(np.argmin(np.abs((ph+np.pi)%(2*np.pi)-np.pi)));ph=np.roll(ph,-k0);L=L[k0:]+L[:k0];p=np.roll(p,-k0,0);ph=np.unwrap(ph);ev=ph[0]*.3+np.arange(n)*2*np.pi/n;a=.45*ph+.55*ev;a-=a[0]
    # inner corner exactly on a point
    j=int(np.argmin(np.abs(a-np.pi)));a=np.interp(np.arange(n+1),[0,j,n],[0,np.pi,2*np.pi])[:n]*.6+.4*np.r_[a[:j+1]*np.pi/a[j],np.pi+(a[j+1:]-a[j])*np.pi/(2*np.pi-a[j])]
    ll=lidline(a);up=np.sin(a)>1e-6;cor=np.minimum(np.abs(np.sin(a))/.5,1)
    # skin round the eye as a smooth sheet: her old skin away from the lids, the ball near them
    uu=np.unique(F[list(ins)]);uu=uu[uu>=0];g=sv_[uu]*[s,1,1];ro=np.hypot((g[:,0]-CX)/2.0,(g[:,2]-CZ-.05)/1.35);kk=[i for i in np.where((ro>1.32)&(g[:,1]<-6))[0] if abs(height(s*g[i,0],g[i,2])-g[i,1])<.12];nb=set(L)
    for t in F:
        if any(x in nb for x in t):nb.update(x for x in t if x>=0)
    far=V[list(nb)]*[s,1,1];far=far[far[:,1]<-4];cbl=cb*[s,1,1]
    ball=lambda x,zz,r:cbl[1]-np.sqrt(np.maximum(r*r-(x-cbl[0])**2-(zz-cbl[2])**2,.35))
    rim=[];
    for k in(1.0,1.18):
        xz=np.array([CX,CZ])+ll*k;rim.append(np.c_[xz[:,0],ball(xz[:,0],xz[:,1],RB+.30),xz[:,1]])
    S=np.concatenate([g[kk],far]+rim);S=S[np.unique(np.round(S[:,[0,2]],2),axis=0,return_index=True)[1]];f=RBFInterpolator(S[:,[0,2]],S[:,1],kernel='thin_plate_spline',smoothing=.02)
    E1=np.array([CX,CZ])+ll;R=[]
    d=p[:,[0,2]]-E1;ln=np.linalg.norm(d,axis=1)
    # steps from the lid line outward in cm: lid, crease, then even to the outer line
    lid=np.where(up,.62,.42)*(.45+.55*cor);cre=np.where(up,.92,.86)*(.55+.45*cor);dn=d/ln[:,None]
    lv=[(1-(1-t)*(1)) for t in(0,)]
    M1=E1+dn*(cre+(ln-cre)*.55)[:,None];M0=E1+dn*(cre+(ln-cre)*.0)[:,None];ML=E1+dn*lid[:,None]
    X=lambda q2,dy=0:np.c_[q2[:,0],f(q2)+dy,q2[:,1]]
    crd=np.where(up,.13,.03)*cor;rows=[X(M1),X(M0,crd),X(ML,-.05*up*cor)]
    y1=np.minimum(ball(E1[:,0],E1[:,1],RB+.27),f(E1)+.05);e1=np.c_[E1[:,0],y1-np.where(up,.10,.0)*cor,E1[:,1]]
    k=np.where(up,.93,.965)[:,None];E0=ll*k;y0=ball(CX+E0[:,0],CZ+E0[:,1],RB-.07);e0=np.c_[CX+E0[:,0],np.maximum(y0,y1+.02),CZ+E0[:,1]]
    rows+=[e1,e0]
    # blink: points turn round the ball. Upper lid travels 85 percent of the way, the lower the rest
    tb=[]
    top=lidline(np.linspace(0,np.pi,60));bot=lidline(np.linspace(2*np.pi,np.pi,60));o=np.argsort(top[:,0]);zt=lambda x:np.interp(x,top[o,0],top[o,1]);o2=np.argsort(bot[:,0]);zb=lambda x:np.interp(x,bot[o2,0],bot[o2,1])
    ids=[]
    for r,(row,w) in enumerate(zip(rows,(.04,.32,.72,1.,1.))):
        x=row[:,0]-CX;close=zb(x)+.17*(zt(x)-zb(x));tz=np.where(up,close,close-.0);cur=np.where(up,zt(x),zb(x));dz=(tz-cur)*w*np.where(up,1,1);zn=row[:,2]+dz
        if r>=3:zn=zn+np.where(up,-.03,.0)
        rad=np.linalg.norm((row-cbl)[:,1:],axis=1);  # turn in the plane of y and z
        yn=np.where(w>.5,ball(row[:,0],zn,RB+(-.04 if r==4 else .34 if r==3 else .30)),0);yn=np.where(w>.5,np.minimum(yn,row[:,1]+.35) if r<3 else yn,row[:,1]-.02)
        if r==3:yn=np.where(up,yn-.06,yn+.03)
        dl=np.c_[0*x,yn-row[:,1],zn-row[:,2]]*np.minimum(cor*1.6,1)[:,None]*w**.0
        if r<2:dl[:,1]*=0
        tb.append(dl);ids.append([add(v*[s,1,1],('eye'+q,r,a[i])) for i,v in enumerate(row)])
    O=[L]+ids
    if s>0:O=[x for x in O]
    else:O=[x[::-1] for x in O];tb=[t[::-1] for t in tb]
    rings(O[::1]);ring[q]=(O,np.array(tb)*[s,1,1])
    # the ball
    pole=add(cb+[0,-RB,0],('ball'+q,0,0));an=np.arange(12)*np.pi/6;prev=None
    for r,t in enumerate(np.radians([19,38,57,78])):
        cur=[add(cb+[RB*np.sin(t)*np.cos(x),-RB*np.cos(t),RB*np.sin(t)*np.sin(x)],('ball'+q,r+1,x)) for x in an]
        if prev is None:
            for i in range(0,12,2):NF.append([pole,cur[i],cur[i+1],cur[(i+2)%12]])
        else:
            for i in range(12):NF.append([prev[i],cur[i],cur[(i+1)%12],prev[(i+1)%12]])
        prev=cur
    return n
print('eye rings of',eye('l'),eye('r'))
# --- mouth ---
def mouth():
    L=cycle(F,0,126.2,3.9,2.15,128.1);ins=cutout(F,L,0,126.2);kill.update(ins);even(L,14,128.45);P[:len(V)]=list(V);n=len(L);p=V[L];HC=3.12;ZL=lambda x:125.93+.36*(np.abs(x)/HC)**2.2;ph=np.unwrap(np.arctan2((p[:,2]-126.1)/.6,p[:,0]));k0=int(np.argmin(np.abs((ph+np.pi)%(2*np.pi)-np.pi)));L=L[k0:]+L[:k0];p=V[L];ph=np.unwrap(np.arctan2((p[:,2]-126.1)/.6,p[:,0]));ph-=2*np.pi*round(ph[0]/(2*np.pi));j=int(np.argmin(np.abs(ph-np.pi)))
    a=np.interp(np.arange(n+1),[0,j,n],[0,np.pi,2*np.pi])[:n]*.5+.5*np.r_[(ph[:j+1]-ph[0])*np.pi/(ph[j]-ph[0]),np.pi+(ph[j+1:]-ph[j])*np.pi/(2*np.pi+ph[0]-ph[j])];up=np.sin(a)>1e-6;co=np.abs(np.sin(a));x=HC*np.cos(a)*(1.0)
    # lips: border and fullest line by height over and under the mouth line
    ub=PchipInterpolator([0,.35,.9,1.7,2.5,3.12],[1.32,1.42,1.40,1.12,.62,.10]);lb=PchipInterpolator([0,.9,1.7,2.5,3.12],[-1.28,-1.2,-.95,-.5,-.08]);ax=np.abs(x);bz=np.where(up,ub(ax),lb(ax));mz=np.where(up,ub(ax)*.66,lb(ax)*.45)
    def hs(xx,zz,sm_=.09):
        o=[height(xx+dx,zz+dz) for dx in(-sm_,sm_) for dz in(-sm_,0,sm_)]+[height(-xx+dx,zz) for dx in(-sm_,sm_)];return np.nanmean(o)
    B=np.array([[xx,hs(xx,zz),zz] for xx,zz in zip(x*(1+.085*(1-co)),ZL(x)+bz)]);Mi=np.array([[xx,hs(xx,zz),zz] for xx,zz in zip(x*(.985+.05*(1-co)),ZL(x*.985)+mz)]);
    c_=np.array([[xx,hs(xx,126.05)] for xx in(0,.8,1.6,2.4,2.9,3.12)]);yl=PchipInterpolator(c_[:,0],[-12.18,-12.07,-11.80,-11.33,-10.93,c_[-1,1]+.02])
    Li=np.c_[x*.97,yl(np.abs(x*.97)),ZL(x*.97)+np.where(up,.02,-.02)*co];In=np.c_[x*.93,yl(np.abs(x*.93))+.75*co+.12,ZL(x*.93)+np.where(up,.12,-.12)*co]
    # one row between the outer line and the border of the lips
    d=(p+B)/2;Mo=np.array([[q[0],hs(q[0],q[2],.15),q[2]] for q in d]);Mo[:,1]=.5*Mo[:,1]+.5*np.minimum(d[:,1],Mo[:,1]+.3)
    R=[L]+[[add(v,('mouth',r,a[i])) for i,v in enumerate(q)] for r,q in enumerate((Mo,B,Mi,Li,In))];rings(R);return n
print('mouth ring of',mouth())
P=np.array(P);FA=np.r_[np.array([F[i] for i in range(len(F)) if i not in kill]),np.array(NF)]
FA=np.c_[FA] 
# points move a little along the skin round the new rings, so that no face is crooked
nb=collections.defaultdict(set)
for a,b in edges(FA):nb[a].add(b);nb[b].add(a)
soft={i:.5 for q in'lr' for i in ring[q][0][0]};
for i in list(soft):
    for j in nb[i]:
        if j<len(V):soft.setdefault(j,.35)
VO=P.copy();op=[k for k,l in edges(FA).items() if len(l)==1];fixed={x for e in op for x in e}
for _ in range(5):
    Q=P.copy()
    for i,w in soft.items():
        if i in fixed or VO[i][1]>-5:continue
        Q[i]=P[i]+w*(P[list(nb[i])].mean(0)-P[i])
    k=[i for i in soft if i not in fixed and VO[i][1]<=-5];Q[k]=closest(VO,Tz(FA),Q[k],30);P=Q
# the floor of the nostrils: even points between the lip and the nose
nf=[i for i in range(len(P)) if i in nb and i not in fixed and abs(P[i][0])<3.1 and 127.35<P[i][2]<128.75 and -12.98<P[i][1]<-11]
for _ in range(10):
    Q=P.copy()
    for i in nf:Q[i]=P[i]+.5*(P[list(nb[i])].mean(0)-P[i])
    P=Q
print('nostril floor points',len(nf))
bl=np.zeros((2,len(P),3))
for h_,q in enumerate('lr'):
    O,tb=ring[q]
    for ids,t in zip(O[1:],tb):bl[h_,ids]=t

np.savez('head0.npz',V=P,F=FA,bl=bl,tag=np.array([str(TAG.get(i,'')) for i in range(len(P))]))
if __name__=='__main__':
    from wire import *
    w=lambda q,a,c,h:view(q,FA,a,c,h)
    c_=np.cos(np.radians(-40));s_=np.sin(np.radians(-40));LO=np.array([[1,0,0],[0,c_,-s_],[0,s_,c_]]);B=P+bl.sum(0);Hf=P+bl.sum(0)*.5
    print('faces',len(FA),'closed',closed_faces(FA).mean().round(3),'edges with 3',sum(len(l)>2 for l in edges(FA).values()))
    sheet([w(P,0,[4.2,0,133],8),w(P,45,[4.2,-9,133],8),w(B,0,[4.2,0,133],8),w(Hf,20,[4.2,-9,133],8),w(P,0,[0,0,126.4],9),w(P,50,[0,-11,126.4],9),w(P,90,[0,-10,128],16),w(P,0,[0,0,131],26),view(P@LO.T,FA,0,[0,0,(LO@np.array([0,-12,128.3]))[2]],6),view(P@LO.T,FA,40,[0,(LO@np.array([0,-12,128.3]))[1],(LO@np.array([0,-12,128.3]))[2]],6)],4,'w_a.png')
