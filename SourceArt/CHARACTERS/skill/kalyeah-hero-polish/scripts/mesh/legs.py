# new legs and shorts: 16 points round each leg, 24 round the hips, all closed rings. Shape of the free child body at the sizes of real children. Her own feet stay
from geo import *
from qk import *
from scipy.spatial import ConvexHull
z=np.load('base.npz') if not __import__('os').path.exists('base_v43.npz') else np.load('base_v43.npz');V0=z['V'];N=[str(x) for x in z['names']];H=dict(zip(N,z['H']));FL=np.load('q_leg.npy');T0=z['F'][z['FP']==1][:,:3]
K=np.load('mh.npz');kn=[str(x) for x in K['names']];kh=dict(zip(kn,K['H']));KV=K['V'][:13380];KW=K['W'][:13380]
NR=16;HEM=42.6
P=[];F=[];OP=[];tag=[]     # points, faces, place on the old skin
def add(p):P.append(np.asarray(p,float));return len(P)-1
def frames(h,q):
    a,b,c=h['thigh_'+q],h['calf_'+q],h['foot_'+q];d1,d2=nz(b-a),nz(c-b);bi=nz(d1+d2);return a,b,c,d1,d2,bi
def field(h,q,KV,KW):
    # distance of the child's skin from the bone line, by place along the leg (0 hip, 1 knee, 2 ankle) and angle (0 front, 90 outside)
    a,b,c,d1,d2,bi=frames(h,q);s=1 if q=='l' else -1;w=KW[:,[i for i,n in enumerate(kn) if n[:4] in('thig','calf','foot') and n.endswith('_'+q)]].sum(1);X=KV[w>.25];lo=(X-b)@bi>0;u=np.where(lo,1+(X-b)@d2/np.linalg.norm(c-b),(X-a)@d1/np.linalg.norm(b-a));o=np.where(lo[:,None],b+np.outer((X-b)@d2,d2),a+np.outer((X-a)@d1,d1))
    e=X-o;f=nz(np.array([0,-1,0])-d1*(-d1[1]));sd=np.array([s,0,0]);sd=nz(sd-d1*(sd@d1)-f*(sd@f));r=np.linalg.norm(e,axis=1);th=np.arctan2(e@sd,e@f);return u,th,r
def smooth(u,th,r,U,A):
    o=np.zeros((len(U),len(A)))
    for i,x in enumerate(U):
        for j,t in enumerate(A):
            da=(th-t+np.pi)%(2*np.pi)-np.pi;bw=.045;
            while 1:
                w=np.exp(-((u-x)/bw)**2-(da/.30)**2)
                if w.sum()>1.2 or bw>.3:break
                bw*=1.3
            o[i,j]=(w*r).sum()/w.sum()
    return o
def girth(p,n):
    u=nz(np.cross(n,[0,1,.2]));v=np.cross(n,u);return ConvexHull(np.c_[p@u,p@v]).area
# sizes round the leg: real children of 1.30 m (thigh 39, calf 26, ankle 17.6), the places between by the child body
GU=[0,.12,.25,.4,.55,.7,.85,1.0,1.10,1.22,1.36,1.52,1.68,1.80,1.92,2.0];GG=[42,40.5,39.2,37.4,34.6,31.6,29.2,28.6,27.4,26.5,26.4,24.6,21.2,18.8,17.6,17.6]
ang=np.radians(np.arange(NR)*360/NR)          # 0 front, then to the outside, back, inside
idx={}
for q,s in(('l',1),('r',-1)):
    a,b,c,d1,d2,bi=frames(H,q);L1,L2=np.linalg.norm(b-a),np.linalg.norm(c-b);kf=field(kh,q,KV,KW)
    f1=nz(np.array([0,-1,0])-d1*(-d1[1]));sd=nz(np.array([s,0,0.])-d1*(s*d1[0]));sd=nz(sd-f1*(sd@f1))
    turn=0.
    # rows from top to bottom: place, tilt of the row at the knee (V open to the front)
    rows=[.40,.55,.70,.83,.92,.965,1.0,1.04,1.085,1.15,1.25,1.39,1.56,1.74]
    U=np.array(rows);R=smooth(*kf,U,ang);idx[q]=[]
    for i,u in enumerate(U):
        # the plane of a row turns from thigh to shin over the knee
        k=sm((u-.80)/.40);n=nz(d1*(1-k)+d2*k);o=a+d1*L1*u if u<=1 else b+d2*L2*(u-1);p=[]
        for j,t in enumerate(ang):
            e=f1*np.cos(t)+sd*np.sin(t);e=nz(e-n*(e@n));
            # rows spread at the front of the knee and close up behind it
            v=np.cos(t)*np.interp(u,[.92,.965,1,1.085,1.2],[0,-.3,0,.35,0]);p.append(o+e*R[i,j]+(d1 if u<1 else d2)*v)
        p=np.array(p);g=girth(p,n);p=o+(p-o)*(np.interp(u,GU,GG)/g)
        if u<=.92:   # cloth of the shorts, 3 mm thick
            if u==.92:p+=np.outer((HEM-p[:,2])/d1[2],d1)
            c_=p+nz(p-o)*.32
            if u==.92:c_[:,2]+=.10
            idx[q].append([add(x) for x in c_])
            if u==.92:idx[q].append([add(x-[0,0,.02]) for x in p])
        else:idx[q].append([add(x) for x in p])
    # hem of the shorts: a thin step in the cloth just above the knee
    G=idx[q]
    # lower end: the ring of her own ankle, 12 points
    E12=[l for l in point_loops(FL) if len(l)==12 and 13<V0[l][:,2].mean()<15 and V0[l][:,0].mean()*s>0][0];cc=V0[E12].mean(0);an=lambda p,c0:np.arctan2((p-c0)@sd,(p-c0)@f1)
    th=np.array([an(V0[i],cc) for i in E12]);o=np.argsort(-((th+2*np.pi+1e-3)%(2*np.pi)));o=o[::-1];E12=[E12[i] for i in o];th=np.sort((th+2*np.pi+1e-3)%(2*np.pi));idx[q+'a']=(E12,th)

# hips: 11 points of each leg go up into the 24 of the hip, 5 points under the body belong to both legs
AX=np.array([.3,-1.2]);
def hip(az,zz):
    d=np.array([np.sin(az),-np.cos(az),0]);o=np.array([AX[0],AX[1],zz]);t=ray(V0,T0,o[None],d[None],'far')[0];return o+d*(t if np.isfinite(t) else 10)
OUT=[15,0,1,2,3,4,5,6,7,8,9];INN=[14,13,12,11,10]
fr,bk=hip(0,67.2),hip(np.pi,66.4);mid=[np.array([.3,fr[1]*.62,63.9]),np.array([.3,1.0,63.3]),np.array([.3,bk[1]*.62,63.8])]
cr=[add(fr)]+[add(x) for x in mid]+[add(bk)]
ring0={}
for q,s in(('l',1),('r',-1)):
    g=[0]*16
    for j,i in enumerate(OUT):
        az=np.radians(15*(j+1));zz=67.0+4.2*np.sin(az)**1.5;g[i]=add(hip(s*az,zz))
    for i,c in zip(INN,cr):g[i]=c
    ring0[q]=g
def quad(a,b,c,d,s):F.append([a,b,c,d] if s<0 else [d,c,b,a])
def band(A,B,s):
    n=len(A)
    for i in range(n):quad(A[i],A[(i+1)%n],B[(i+1)%n],B[i],s)
hp=[ring0['l'][i] for i in OUT]+[cr[4]]+[ring0['r'][i] for i in OUT[::-1]]+[cr[0]]
pr=hp
for zz in(74.6,79.5):
    r=[add(hip(np.radians(15*(j+1)),zz)) for j in range(24)];band(r,pr,1);pr=r
for q,s in(('l',1),('r',-1)):
    G=[ring0[q]]+idx[q]
    for a,b in zip(G,G[1:]):band(a,b,s)
    # 16 to 12 at the ankle: one side of the ring opens into three at the outside and at the inside, all quads
    E12,th=idx[q+'a'];top=G[-1];Q=np.array([V0[i] for i in E12]);A_=th
    mids=[(A_[i]+((A_[(i+1)%12]-A_[i])%(2*np.pi))/2)%(2*np.pi) for i in range(12)];e1=int(np.argmin([abs((m-np.pi/2+np.pi)%(2*np.pi)-np.pi) for m in mids]));e2=int(np.argmin([abs((m-3*np.pi/2+np.pi)%(2*np.pi)-np.pi) for m in mids]))
    best=None
    for o in range(16):
        t=[o]
        for i in range(12):t.append(t[-1]+(3 if i in(e1,e2) else 1))
        d=sum(abs((ang[t[i]%16]-A_[i]+np.pi)%(2*np.pi)-np.pi) for i in range(12))
        if best is None or d<best[0]:best=(d,t)
    t=best[1];e12=[add(x) for x in Q];foot0=dict(zip(E12,e12))
    for i in range(12):
        a,b=e12[i],e12[(i+1)%12];T=[top[k%16] for k in range(t[i],t[i+1]+1)]
        if len(T)==2:quad(T[0],T[1],b,a,s)
        else:
            m1=add((P[T[1]]*.5+P[a]*.32+P[b]*.18));m2=add((P[T[2]]*.5+P[b]*.32+P[a]*.18));quad(m1,m2,b,a,s);quad(T[0],T[1],m1,a,s);quad(T[1],T[2],m2,m1,s);quad(T[2],T[3],b,m2,s)
    # her own foot below that ring
    ed=edges(FL);cut={tuple(sorted((E12[i],E12[(i+1)%12]))) for i in range(12)};adj=collections.defaultdict(list)
    for e,l in ed.items():
        if len(l)==2 and e not in cut:adj[l[0]].append(l[1]);adj[l[1]].append(l[0])
    c=V0[np.where(FL>=0,FL,FL[:,:1])].mean(1);st=[int(np.argmin(c[:,2]+1e3*(c[:,0]*s<0)))];sn=set(st)
    while st:
        x=st.pop()
        for y in adj[x]:
            if y not in sn:sn.add(y);st.append(y)
    m=dict(foot0)
    for i in sorted(sn):
        f=[]
        for v in FL[i]:
            if v>=0:
                if v not in m:m[v]=add(V0[v])
                f.append(m[v])
        F.append(f+[-1]*(4-len(f)))
    print(q,'foot faces',len(sn),'turn left',round(best[0],2))
P=np.array(P);F=np.array(F)
# even out: only the rows between shin and ankle, and the groin
nb=collections.defaultdict(set)
for a,b in edges(F):nb[a].add(b);nb[b].add(a)
w=np.zeros(len(P))
for q in'lr':
    w[idx[q][-1]]=.5;w[idx[q][-2]]=.25;w[ring0[q]]=.45;w[idx[q][0]]=.4;w[idx[q][1]]=.15
w[cr]=.3
from qk import *
new=[i for i in range(len(P)) if w[i]==0 and len(nb[i])==5 and 13.9<P[i][2]<17.5]
for _ in range(4):
    Q=P.copy()
    for i in np.where(w>0)[0]:Q[i]=P[i]+w[i]*(P[list(nb[i])].mean(0)-P[i])
    P=Q
np.savez('legs.npz',V=P,F=F)
if __name__=='__main__':
    from wire import *
    print('points',len(P),'faces',len(F),'triangles left',(F[:,3]<0).sum(),'all tris',len(F)+(F[:,3]>=0).sum(),'closed',closed_faces(F).mean().round(3),'open',[(len(l),P[l].mean(0).round(1).tolist()) for l in open_loops(F)],'edges with 3',sum(len(l)>2 for l in edges(F).values()))
    sheet([view(P,F,a,[0,-1,42],90,el=e) for a,e in((0,0),(45,0),(90,0),(180,0))]+[view(P,F,0,[12,0,40],24),view(P,F,90,[12,0,40],24),view(P,F,0,[13,0,16],20),view(P,F,180,[13,0,16],20)],4,'w_a.png')
