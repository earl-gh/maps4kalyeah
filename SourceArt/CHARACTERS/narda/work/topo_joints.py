import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from rig import *
import collections,heapq
z=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz');lab=z['lab'];co=D['co'];tri=D['tri'];uv=D['triuv']
print('labels',{int(l):(int((lab==l).sum()),int((lab[tri]==l).all(1).sum()),co[lab==l].min(0).round(2).tolist(),co[lab==l].max(0).round(2).tolist()) for l in np.unique(lab)})
E=np.unique(np.sort(np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]],1),axis=0)
NBR=collections.defaultdict(list)
for a,b in E:NBR[a].append(b);NBR[b].append(a)
def ring(name,bone,par,rad,labs,off=0.):
    """Flattest closed line of mesh edges around a joint: 0 % means a clean ring, large means it zigzags."""
    P=REST[IX[bone]][:3,3];ax=P-REST[IX[par]][:3,3];L=np.linalg.norm(ax);ax=ax/L
    q=co-P;h=q@ax;r=q-h[:,None]*ax;d=np.linalg.norm(r,axis=1);m=(np.abs(h)<rad*1.0)&(d<rad*1.6)&np.isin(lab,labs);I=np.where(m)[0]
    if len(I)<8:print(name,'few points',len(I));return
    c=r[I].mean(0);u=np.cross(ax,[0.3,1,0.2]);u/=np.linalg.norm(u);v=np.cross(ax,u);th=np.arctan2((r-c)@v,(r-c)@u);R=float(np.median(np.linalg.norm(r[I]-c,axis=1)));S=set(I.tolist())
    best=[]
    for s in [i for i in I if abs(h[i])<rad*.5 and abs(th[i])>2.6][:40]:
        D_={(s,0):0.};H=[(0.,s,0)];prev={}
        while H:
            k,i,w=heapq.heappop(H)
            if k>D_.get((i,w),1e9):continue
            if i==s and abs(w)==1:break
            for j in NBR[i]:
                if j not in S:continue
                dt=th[j]-th[i];w2=w+(1 if dt<-np.pi else -1 if dt>np.pi else 0)
                if abs(w2)>1:continue
                n=k+np.linalg.norm(co[i]-co[j])*.15+abs(h[i]-h[j])
                if n<D_.get((j,w2),1e9):D_[(j,w2)]=n;prev[(j,w2)]=(i,w);heapq.heappush(H,(n,j,w2))
        e=(s,1) if (s,1) in D_ else (s,-1)
        if e not in D_ or e==(s,0):continue
        p=[e]
        while p[-1]!=(s,0):p.append(prev[p[-1]])
        hh=h[[a for a,_ in p]];best.append((hh.max()-hh.min(),len(p)-1,hh.mean()))
    e=E[np.isin(E,I).all(1)];d_=co[e[:,0]]-co[e[:,1]];ang=np.degrees(np.arcsin(np.abs(d_@ax)/np.linalg.norm(d_,axis=1)))
    b=min(best) if best else (np.nan,0,0)
    print(f'{name:12s} radius {R*130:4.1f} cm  points {len(I):4d}  flattest closed line wobbles {b[0]*130:4.1f} cm = {b[0]/(2*R)*100:4.0f}% of the width, {b[1]} edges; edges lying within 15 deg of a ring {np.mean(ang<15)*100:3.0f}%, along the limb {np.mean(ang>75)*100:3.0f}%')
A=[int(x) for x in np.unique(lab)]
for q in'lr':
    for n,b,p,r in(('elbow','lowerarm','upperarm',.022),('wrist','hand','lowerarm',.016),('shoulder','upperarm','clavicle',.035),('knee','calf','thigh',.032),('ankle','foot','calf',.03),('index knuckle','index_02','index_01',.007),('middle kn.','middle_02','middle_01',.007)):ring(n+'_'+q,b+'_'+q,p+'_'+q,r,A)
# WARNING: this section number is not reliable, it changes with the reach and a hull hides dents. See topo_bendcheck.py
def sect(V,P,n,rad):
    s=(V-P)@n;T=tri[(np.linalg.norm(V[tri].mean(1)-P,axis=1)<rad)];a=[]
    pts=[]
    for i,j in((0,1),(1,2),(2,0)):
        A_,B=T[:,i],T[:,j];k=(s[A_]*s[B])<0;t=s[A_[k]]/(s[A_[k]]-s[B[k]]);pts.append(V[A_[k]]+(V[B[k]]-V[A_[k]])*t[:,None])
    X=np.concatenate(pts);
    from scipy.spatial import ConvexHull
    u=np.cross(n,[.3,.5,.8]);u/=np.linalg.norm(u);w=np.cross(n,u);return ConvexHull(np.c_[X@u,X@w]).volume
for nm,b,p,cd,axis,deg in(('elbow','lowerarm_l','upperarm_l','hand_l',None,100),('knee','calf_l','thigh_l','foot_l',None,100)):
    a=Pose();P0=a.pos(b);d1=P0-a.pos(p);d1/=np.linalg.norm(d1);d2=a.pos(cd)-P0;d2/=np.linalg.norm(d2);bend=np.cross(d1,POLE[p]);bend/=np.linalg.norm(bend)
    c=a.copy();c.turn(b,rot(bend,-deg));e2=c.pos(cd)-P0;e2/=np.linalg.norm(e2)
    n0=d1+d2;n0/=np.linalg.norm(n0);n1=d1+e2;n1/=np.linalg.norm(n1);V0=lbs(a);V1=lbs(c);R=.05 if nm=='knee' else .035
    ed=E[(np.linalg.norm(co[E].mean(1)-P0,axis=1)<R)];l0=np.linalg.norm(V0[ed[:,0]]-V0[ed[:,1]],axis=1);l1=np.linalg.norm(V1[ed[:,0]]-V1[ed[:,1]],axis=1);k=l1/l0
    print(nm,deg,'deg bend: angle check',round(float(np.degrees(np.arccos(d1@e2)))),'section kept',round(sect(V1,P0,n1,R)/sect(V0,P0,n0,R)*100),'% ; edges stretched over 1.5x',round((k>1.5).mean()*100),'%, squeezed under half',round((k<.5).mean()*100),'%')
# UV islands and layout
def isl():
    key=collections.defaultdict(list);par=list(range(len(tri)))
    def f(i):
        while par[i]!=i:par[i]=par[par[i]];i=par[i]
        return i
    K={}
    for t in range(len(tri)):
        for i,j in((0,1),(1,2),(2,0)):
            a=(tri[t,i],*uv[t,i].round(4)),(tri[t,j],*uv[t,j].round(4));k=tuple(sorted(a))
            if k in K:par[f(t)]=f(K[k])
            else:K[k]=t
    return np.array([f(i) for i in range(len(tri))])
g=isl();ids,cn=np.unique(g,return_counts=True);U=uv;a2=np.abs(np.cross(np.c_[U[:,1]-U[:,0],np.zeros(len(U))],np.c_[U[:,2]-U[:,0],np.zeros(len(U))])[:,2])/2;a3=np.linalg.norm(np.cross(co[tri[:,1]]-co[tri[:,0]],co[tri[:,2]]-co[tri[:,0]]),axis=1)/2
den=np.sqrt(a2/np.maximum(a3,1e-12))*2048/130
print('UV pieces',len(ids),'with one triangle',int((cn==1).sum()),'under 5',int((cn<5).sum()),'area used %',round(a2.sum()*100),'pixels per cm 5/50/95 pct',np.percentile(den,[5,50,95]).round(1))
for l in A:
    k=(lab[tri]==l).all(1)
    if k.any():print('  label',l,'tris',int(k.sum()),'uv pieces',len(np.unique(g[k])),'px per cm',round(float(np.median(den[k])),1))
np.savez('/opt/kalyeah-hero-study/narda/out/m.npz',g=g)
