from jt import *
# "does the bent arm still have a body": thickness of the flesh round the bones, first way out from the bone
def first_out(o,d,A,N):
    e1=A[:,1]-A[:,0];e2=A[:,2]-A[:,0];p=np.cross(d,e2);det=(e1*p).sum(1);det=np.where(abs(det)<1e-15,1e-15,det);t=o-A[:,0];u=(t*p).sum(1)/det;q=np.cross(t,e1);v=(q@d)/det;h=(e2*q).sum(1)/det;m=(u>=0)&(v>=0)&(u+v<=1)&(h>0)&(N@d>0);return h[m].min() if m.any() else 0.
HH=(1.5,3.,4.5,6.)
def body(V,F,W,deg,q='r'):
    T=tris(F);p0=rest_();p1=bent(deg,q);X0,X1=skin(V,W,p0),skin(V,W,p1);P=p0.pos('lowerarm_'+q)
    k=np.linalg.norm(X0[T].mean(1)-P,axis=1)<14*cm;T=T[k];out={}
    def fr(p):
        a=P-p.pos('upperarm_'+q);a/=np.linalg.norm(a);b=p.pos('hand_'+q)-P;b/=np.linalg.norm(b)
        s=np.cross(p1.pos('hand_'+q)-P,P-p1.pos('upperarm_'+q));s/=np.linalg.norm(s);g=lambda d:(lambda x:x*np.sign(x@BK))(np.cross(s,d)/np.linalg.norm(np.cross(s,d)));return a,b,s,g
    BK=np.array([0,1.,0]);a0,b0,s,g=fr(p0);a1,b1,_,_=fr(p1);Bu=g(a0);Bl0=g(b0);ang=np.degrees(np.arccos(np.clip(b0@b1,-1,1)));R=min((rot(s,x) for x in(ang,-ang)),key=lambda R:np.linalg.norm(R@b0-b1));Bl1=R@Bl0
    N=lambda X:np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]);A0,A1,N0,N1=X0[T],X1[T],N(X0),N(X1)
    for nm,d0,d1,B0,B1 in(('upper',-a0,-a1,Bu,Bu),('fore',b0,b1,Bl0,Bl1)):
        L=[]
        for h in HH:
            o0=P+d0*h*cm;o1=P+d1*h*cm;bk=first_out(o1,B1,A1,N1)/first_out(o0,B0,A0,N0);fr0=first_out(o0,-B0,A0,N0);fr1=first_out(o1,-B1,A1,N1);wd=(first_out(o1,s,A1,N1)+first_out(o1,-s,A1,N1))/(first_out(o0,s,A0,N0)+first_out(o0,-s,A0,N0));L.append((bk,fr1/fr0,wd))
        out[nm]=np.array(L)*100
    m0=Bu+Bl0;m0/=np.linalg.norm(m0);o=a1-b1;o/=np.linalg.norm(o);r0=first_out(P,m0,A0,N0);out['point']=first_out(P,o,A1,N1)/r0*100;out['inside']=first_out(P,-o,A1,N1)/first_out(P,-m0,A0,N0)*100;out['side']=(first_out(P,s,A1,N1)+first_out(P,-s,A1,N1))/(first_out(P,s,A0,N0)+first_out(P,-s,A0,N0))*100;return out
def loss(V,F,W,degs=(60,100,130),full=False):
    """round 3: upper arm and forearm count the same, front and back, down to 1.5 cm from the joint"""
    t=0
    for d in degs:
        b=body(V,F,W,d);r=joint(V,F,W,d);want={60:110,100:122,130:122}[d];u,f=b['upper'],b['fore']
        thin=np.maximum(0,99-u[:,[0,2]]).sum()+np.maximum(0,98-f[:,[0,2]]).sum()*.6+(np.maximum(0,np.array([90,98,99,99])-u[:,1])*np.array([1.2,1.5,1,1])).sum()+(np.maximum(0,np.array([65,88,97,98])-f[:,1])*np.array([.6,1,1,1])).sum()+max(0,98-b['side'])*2
        t+=thin/18+max(0,want-b['point'])/6+max(0,b['point']-want-5)/6+max(0,25-r['crush'])/15+r['cuts']/40+max(0,r['top']-55)/8
    return t
def tell(n,V,F,W):
    for d in(60,100,130):
        b=body(V,F,W,d);print(f'{n:20s}{d:4d}: elbow point {b["point"]:4.0f}% side {b["side"]:4.0f}% | back of upper arm {b["upper"][:,0].round()} forearm {b["fore"][:,0].round()} | front of upper {b["upper"][:,1].round()} forearm {b["fore"][:,1].round()}')
