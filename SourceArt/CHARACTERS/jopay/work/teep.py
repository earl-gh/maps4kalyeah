"""the T-shirt of Jopay as one clean net of quads on the ORIGINAL shirt: a tube of 30 columns, two sleeves, the collar hangs off the left shoulder"""
import sys,collections,importlib.util as iu
from fit import *
from stick import stick
from like import gate
from pv import tri
sp_=iu.spec_from_file_location('tee43','../n43/tee.py');T43=iu.module_from_spec(sp_);sp_.loader.exec_module(T43)
ST=OT[COMP==3];N=30;C0,C1=5,10;HR=5;NB=8
def curve(p,n,start=0,k=9):
    """closed smooth curve through points, n points evenly spaced"""
    from scipy.interpolate import splprep,splev
    p=np.array(p,float);t,_=splprep(np.r_[p,p[:1]].T,per=True,s=k);q=np.array(splev(np.linspace(0,1,600,False),t)).T;l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[q,q[:1]],axis=0),axis=1))];u=np.linspace(0,l[-1],n,False);Q=np.r_[q,q[:1]];return np.stack([np.interp(u,l,Q[:,i]) for i in range(3)],1)
# the four edges, read from the original. x to the left hand
COLL=[(0,-4.7,115.9),(4.2,-3.9,115.1),(8.1,-3.1,114.7),(11.5,-2.1,115.),(14.6,-.9,115.7),(16.6,.9,116.7),(17.6,3.4,118.2),(17.2,6.1,118.9),(15.1,8.,119.8),(12,8.9,120.7),(8.5,9.6,121.6),(5,9.8,121.6),(1.5,9.7,121.4),(-2.5,9.6,121.6),(-5.6,9.2,122.2),(-7.8,7.4,122.9),(-8.4,4.7,123.2),(-7.7,2.4,122.3),(-6.6,.3,121.2),(-5.,-1.8,119.9),(-3.,-3.6,117.9)]
HEM=[(.6,-14.2,70.2),(5.8,-13.2,70.3),(10.1,-11.4,70.6),(13.6,-8.4,71.3),(15.8,-5.,72.),(17,1.8,73.),(16,7.7,73.8),(12.5,12.3,74.1),(7.8,14.6,74.3),(-.4,15.7,74.6),(-7.8,15,74.5),(-13.2,12.2,74.2),(-16.6,8.2,73.9),(-18.2,2.5,73.4),(-18.2,-3.4,72.6),(-15.9,-8,71.8),(-10,-12.9,70.7),(-4.8,-14.1,70.3)]
def start(q,cond):
    k=int(np.argmin(cond(q)));q=np.roll(q,-k,0);return q
def cage():
    co=start(curve(COLL,360),lambda q:np.abs(q[:,0]-1)+1e3*(q[:,1]>2));he=start(curve(HEM,360),lambda q:np.abs(q[:,0])+1e3*(q[:,1]>0))
    for q in(co,he):
        if q[20,0]<q[0,0]:q[:]=np.roll(q[::-1],1,0)
    # columns: 0 front middle, 5..10 left arm hole, 15 back, 20..25 right arm hole
    aHem=np.arange(N)/N
    # collar: the columns of the arm holes end on the shoulder part of the collar
    lc=np.array([0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30])
    kk=lambda x,y:np.argmin(np.linalg.norm(co[:,:2]-[x,y],axis=1))/360
    key=[(0,0.),(5,kk(15.6,0.)),(7.5,kk(17.6,4)),(10,kk(15.6,7.6)),(15,kk(1.5,9.7)),(20,kk(-6.6,8.6)),(22.5,kk(-8.4,4.7)),(25,kk(-7.4,1.8)),(30,1.)];cp=np.interp(lc[:-1],[a for a,_ in key],[b for _,b in key])
    at=lambda q,f:np.stack([np.interp(np.mod(f,1)*360,np.arange(361),np.r_[q[:,i],q[:1,i]]) for i in range(3)],1)
    top=at(co,cp);bot=at(he,aHem)
    # arm holes: front to back over the bottom, 6 points; left higher and further out because the collar hangs there
    HO={}
    for q,s in(('l',1),('r',-1)):
        xb,zb,xt,zt=(14.4,102.8,18.9,115.6) if s==1 else (15.0,102.8,15.6,120.2)
        HO[q]=lambda u,v,s=s,xb=xb,zb=zb,xt=xt,zt=zt:np.array([s*(xb+(xt-xb)*v),2.2+2.6*v+(-1+2*u)*(6.2-1.2*v),zb+(zt-zb)*v])
    side=lambda c:min(c%N,N-c%N);V=[];lab=[]
    def add(p,l):V.append(np.asarray(p,float));lab.append(l);return len(V)-1
    TOP=2;RN=NB+HR+TOP;P=np.full((RN+1,N),-1);a=np.arange(N)*2*np.pi/N
    for c in range(N):
        L=c<=N//2;s=side(c);inh=C0<=s<=C1
        for r in range(RN+1):
            if C0<s<C1 and NB<r<NB+HR:continue
            if r==0:P[r,c]=add(bot[c],'hem');continue
            if r==RN:P[r,c]=add(top[c],'collar');continue
            u=(s-C0)/(C1-C0);q='l' if L else 'r';h=HO[q]
            if inh:
                b=h(u,0.);t=h(u,1.)
                if r<=NB:f=r/NB;p=bot[c]*(1-f)+b*f
                elif r>=NB+HR:f=(r-NB-HR)/TOP;p=t*(1-f)+top[c]*f
                else:p=h(u,(r-NB)/HR)
            else:f=r/RN;p=bot[c]*(1-f)+top[c]*f;p=p+np.array([0,(-1 if np.cos(a[c])>0 else 1)*np.sin(np.pi*f)*3*np.abs(np.cos(a[c])),0])
            P[r,c]=add(p,'grid')
    F=[]
    for r in range(RN):
        for c in range(N):
            d=(c+1)%N;s,e=sorted((side(c),side(d)))
            if C0<=s and e<=C1 and NB<=r<NB+HR:continue
            F.append([P[r,c],P[r,d],P[r+1,d],P[r+1,c]])
    for q,s in(('l',1),('r',-1)):
        cl=[(c if s==1 else (N-c)%N) for c in range(N)];ring=[P[NB,cl[c]] for c in range(C0,C1)]+[P[r,cl[C1]] for r in range(NB,NB+HR)]+[P[NB+HR,cl[c]] for c in range(C1,C0,-1)]+[P[r,cl[C0]] for r in range(NB+HR,NB,-1)]
        A,E=H['upperarm_'+q],H['lowerarm_'+q];d=nz(E-A);x=nz(np.cross(d,[0,1,0])*s);y=nz(np.cross(d,x));pts=OV[np.unique(ST)];m=(pts[:,0]*s>19)&(pts[:,2]>95);rr=pts[m]-A;t=rr@d;w=rr[t>8.5]
        cu,cv=np.median(w@x),np.median(w@y);hp=np.array([V[i] for i in ring])
        an=np.arctan2((hp-A)@y-cv,(hp-A)@x-cu);sg=np.sign(np.sum(np.sin(np.diff(np.unwrap(an)))));an0=an[0];best=None
        for k in np.arange(0,360,3):
            aa=np.radians(k)+sg*np.arange(20)*2*np.pi/20;e=np.cos(aa-an).sum();best=max(best,(e,k)) if best else (e,k)
        aa=np.radians(best[1])+sg*np.arange(20)*2*np.pi/20;R0=6.0;tc=11.1
        cuff=[A+d*tc+x*(cu+R0*np.cos(b))+y*(cv+R0*np.sin(b)) for b in aa];pr=ring
        for j in range(1,6):
            f=j/5;row=[add(hp[i]*(1-f)+cuff[i]*f,'cuff'+q if j==5 else 'grid') for i in range(20)];F+=[[pr[i],pr[(i+1)%20],row[(i+1)%20],row[i]] for i in range(20)];pr=row
    V=np.array(V);F=T43_dir(np.array(F),V);return V,F,np.array(lab)
def T43_dir(F,V):
    E=collections.defaultdict(list)
    for i,f in enumerate(F):
        for x,y in zip(f,np.roll(f,-1)):E[tuple(sorted((x,y)))].append((i,x,y))
    fl=np.zeros(len(F),int);st=[0];fl[0]=1
    while st:
        i=st.pop();f=F[i][::fl[i]]
        for x,y in zip(f,np.roll(f,-1)):
            for k,u,v in E[tuple(sorted((x,y)))]:
                if k!=i and fl[k]==0:fl[k]=-1 if (u,v)==(x,y) else 1;st.append(k)
    F=np.array([f[::s] for f,s in zip(F,fl)]);c=V[F].mean(1);k=np.argmin(c[:,1]);n=np.cross(V[F[k,2]]-V[F[k,0]],V[F[k,3]]-V[F[k,1]]);return F[:,::-1] if n[1]>0 else F
def snap(V,F,lab,it,mv=.8,reach=6.):
    """even net, then onto the original. Edges glide only along their own curve"""
    G=nbr(F,len(V));bd=lab!='grid';T=tri(F);TN=nz(np.cross(OV[ST[:,1]]-OV[ST[:,0]],OV[ST[:,2]]-OV[ST[:,0]]));tree=cKDTree(OV[ST].mean(1))
    for i in range(it):
        L=(G@V-V)*.5;V=V+np.where(bd[:,None],0,L)
        n=np.zeros_like(V);k=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);[np.add.at(n,T[:,j],k) for j in range(3)];n=nz(n)
        q=closest(OV,ST,V,40);d=q-V;l=np.linalg.norm(d,axis=1);ok=(l<reach)&((TN[tree.query(q)[1]]*n).sum(1)>.2)&~bd;D=d*ok[:,None]*mv;w=ok.astype(float)
        for _ in range(4):D=np.where((ok|bd)[:,None],D,G@D/np.maximum(G@w,.2)[:,None]);w=np.maximum(w,(G@w>0)*1.)
        V=V+D
    return V
def tee(verbose=1):
    V,F,lab=cage();V=snap(V,F,lab,40,.7,9.)
    li=lambda F,V:None
    O,G,(hm,cl,cul,cur),_=T43.subdiv(V,F,[(lab==k)[:,None].astype(float) for k in('hem','collar','cuffl','cuffr')]);G=np.array(G);l2=np.full(len(O),'grid',dtype='<U8')
    from lp import loops
    for l in loops(G):
        k=['hem','collar','cuffl','cuffr'][int(np.argmax([x[l].mean() for x in(hm,cl,cul,cur)]))];l2[l]=k
    O=snap(O,G,l2,14,.8,4.);G_=nbr(G,len(O));free=(l2=='grid')[:,None]
    # small dents where the strap was joined to the cloth: smooth without shrinking
    for i in range(12):O=O+free*(G_@O-O)*(.5 if i%2==0 else -.52)
    A_=np.exp(-((np.abs(O[:,0])-17)/3.5)**2-((O[:,2]-101)/4.5)**2)[:,None]
    for i in range(10):O=O+free*A_*(G_@O-O)*.5
    return O,G,l2
if __name__=='__main__':
    V,F,lab=tee();import pickle;pickle.dump((V,F,lab),open('tee.pkl','wb'));gate('shirt',V,tri(F),OV,ST);print(len(V),len(F),collections.Counter(lab.tolist()))
