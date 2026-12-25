# the skirt as a clean grid: her own 76 columns (all folds stay), fewer rows, a hem with thickness
from geo import *
from qk import *
z=np.load('base_v43.npz');V=z['V'];F0=np.load('q_skirt.npy');L=[l for l in point_loops(F0)];Lz=lambda l:V[l][:,2].mean();L.sort(key=Lz);full=[l for l in L if len(l)==76]
C=np.array([-.3,-2.2]);ang=lambda p:np.arctan2(p[...,1]-C[1],p[...,0]-C[0])
def order(l):
    p=V[l];a=np.unwrap(ang(p));return l if a[-1]>a[0] else l[::-1]
full=[order(l) for l in full];ref=V[full[0]];ref=ref[np.r_[np.arange(np.argmin(np.abs(ang(ref)+np.pi/2)),76),np.arange(np.argmin(np.abs(ang(ref)+np.pi/2)))]];R=[]
E=edges(F0)
prev=ref
for l in full:
    p=V[l];b=min(range(76),key=lambda k:np.linalg.norm((np.roll(p,-k,0)-prev)[:,:2],axis=1).sum());p=np.roll(p,-b,0);R.append(p);prev=p
print('column lines, side step between rows, most cm',[np.linalg.norm((b-a)[:,:2],axis=1).max().round(1) for a,b in zip(R,R[1:])])
def onto(p,loop):
    # nearest places in the same order on a closed line
    q=V[order(loop)];q=np.r_[q,q[:1]];n=len(q)-1;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];o=[]
    for x in p:
        d=q[1:]-q[:-1];t=np.clip(((x-q[:-1])*d).sum(1)/(d*d).sum(1),0,1);e=np.linalg.norm(q[:-1]+d*t[:,None]-x,axis=1);k=e.argmin();o.append(s[k]+t[k]*(s[k+1]-s[k]))
    o=np.unwrap(np.array(o)*2*np.pi/s[-1]);o=np.maximum.accumulate(o)
    for _ in range(6):o[1:-1]=.5*o[1:-1]+.25*(o[2:]+o[:-2])
    o=(o/(2*np.pi)*s[-1])%s[-1];return np.array([np.interp(o,s,q[:,i]) for i in range(3)]).T
hem=[l for l in open_loops(F0) if Lz(l)<30][0];top=[l for l in open_loops(F0) if Lz(l)>75][0]
lo=onto(R[0]+(R[0]-R[1])*2.2,hem);hi=onto(R[-1]+(R[-1]-R[-3])*1.5,top);R=[lo]+R+[hi];zs=[r[:,2].mean() for r in R];print('rows there',np.round(zs,1))
# rows that stay: even steps, a little closer above the hem and at the hips
want=[25.2,30.6,34.2,38.2,42.4,49.1,53.6,59.5,65.3];K=[R[int(np.argmin([abs(a-w) for a in zs]))] for w in want]
# above the last clean row: two more rows, placed on her old cloth
T=np.array([t[:3] for t in F0]+[[t[0],t[2],t[3]] for t in F0 if t[3]>=0]);a,b=K[-1],hi
for t in(.28,.55,.80):
    m=a+(b-a)*t;K.append(closest(V,T,m,30))
K.append(hi);K=np.array(K);n=76
# the lowest row: the outer lip of her old hem, not its inner edge
r=K[0];d=np.roll(r,-1,0)-np.roll(r,1,0);o=nz(np.c_[d[:,1],-d[:,0],0*d[:,0]]);sg=np.sign((o[:,:2]*(r[:,:2]-C)).sum(1).mean());ou=o*sg;q=np.array([0,0,0]);K[0]=closest(V,T,r+ou*2.3+[0,0,.1],60);K[0][:,2]=closest(V,T,r+ou*1.6-[0,0,3],60)[:,2]+.15
nr=[]
for r in(K[0],K[1]):
    d=np.roll(r,-1,0)-np.roll(r,1,0);o=nz(np.c_[d[:,1],-d[:,0],0*d[:,0]]);nr.append(o*np.sign((o[:,:2]*(r[:,:2]-C)).sum(1).mean()))
# hem: 3 mm thick, folded in and up 1.6 cm
i0=K[0]-nr[0]*.32-[0,0,.10];i1=K[0]*.72+K[1]*.28-nr[1]*.36;P=np.concatenate([i0[None],K]).reshape(-1,3);m=len(P)//n
F=[]
for r in range(m-1):
    for k in range(n):F.append([r*n+k,r*n+(k+1)%n,(r+1)*n+(k+1)%n,(r+1)*n+k])
F=np.array(F)
f=F[4*n+3];nn=np.cross(P[f[1]]-P[f[0]],P[f[2]]-P[f[0]]);c=P[f].mean(0)
if nn[:2]@(c[:2]-C)<0:F=F[:,::-1]
np.savez('skirt.npz',V=P,F=F,rows=m,cols=n)
if __name__=='__main__':
    from wire import *
    d=np.linalg.norm(closest(V,T,P[n:],40)-P[n:],axis=1);TN=np.r_[F[:,:3],F[:,[0,2,3]]];u=np.unique(T);d2=np.linalg.norm(closest(P,TN,V[u],60)-V[u],axis=1)
    print('faces',len(F),'triangles',2*len(F),'closed',closed_faces(F).mean(),'new to old cm 95% most',np.percentile(d,95).round(2),d.max().round(2),'old to new',np.percentile(d2,95).round(2),d2.max().round(2))
    sheet([view(P,F,a,[0,0,54],64,el=e) for a,e in((0,0),(90,0),(180,0),(0,-60))],4,'w_b.png')
    k=d2>.5;print('off points',k.sum(),'z',np.percentile(V[u][k][:,2],[0,20,50,80,100]).round(1));zz=V[u][:,2];r=np.hypot(V[u][:,0],V[u][:,1])
    from collections import Counter
    # walk up one column from the open hem edge of her old skirt
    nb=collections.defaultdict(set)
    for (a_,b_) in E:nb[a_].add(b_);nb[b_].add(a_)
    s=min(hem,key=lambda i:V[i][1]);w=[s];pr=None
    for _ in range(24):
        c=[x for x in nb[w[-1]] if x not in w and (x not in hem)]
        if not c:break
        w.append(min(c,key=lambda x:np.linalg.norm((V[x]-V[w[-1]])[[0]])));
    print(V[w].round(1).tolist())
