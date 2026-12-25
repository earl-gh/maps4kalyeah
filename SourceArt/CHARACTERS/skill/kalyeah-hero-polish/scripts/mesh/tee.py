# the tee as cotton: a straight cut, wider than the body, dropped on it by a small cloth simulation. The old fitted shirt stands for the body
import numpy as np,collections
from scipy.spatial import cKDTree
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
sm=lambda t:(lambda c:c*c*(3-2*c))(np.clip(t,0,1))
def subdiv(V,F,att):
    # one Catmull-Clark step; border stays a round line. att: per point arrays that go along
    F=[list(f) for f in F];E=collections.defaultdict(list)
    for i,f in enumerate(F):
        for a in range(len(f)):E[tuple(sorted((f[a-1],f[a])))].append(i)
    n=len(V);fp=np.array([V[f].mean(0) for f in F]);ids={e:n+len(F)+k for k,e in enumerate(E)};N=n+len(F)+len(E);O=np.zeros((N,3));O[n:n+len(F)]=fp
    bd=collections.defaultdict(list);vf=collections.defaultdict(list);ve=collections.defaultdict(list)
    for e,l in E.items():
        a,b=e;m=(V[a]+V[b])/2;O[ids[e]]=m if len(l)!=2 else (V[a]+V[b]+fp[l[0]]+fp[l[1]])/4;ve[a].append(m);ve[b].append(m)
        if len(l)!=2:bd[a].append(b);bd[b].append(a)
    for i,f in enumerate(F):
        for x in f:vf[x].append(i)
    for v in range(n):
        if v in bd:O[v]=V[v]*.75+V[bd[v]].mean(0)*.25
        else:k=len(vf[v]);O[v]=(fp[vf[v]].mean(0)+2*np.mean(ve[v],0)+(k-3)*V[v])/k
    G=[]
    for i,f in enumerate(F):
        for a in range(len(f)):G.append([f[a],ids[tuple(sorted((f[a],f[(a+1)%len(f)])))],n+i,ids[tuple(sorted((f[a-1],f[a])))]])
    lin=lambda A:np.concatenate([A,np.array([A[f].mean(0) for f in F]),np.array([(A[a]+A[b])/2 for a,b in E])])
    return O,G,[lin(np.asarray(a,float)) for a in att],lin(V)
def color(E):
    # groups of constraints that share no point, so each group is solved at once
    use=collections.defaultdict(set);C=collections.defaultdict(list)
    for i,(a,b) in enumerate(E):
        c=0
        while c in use[a] or c in use[b]:c+=1
        use[a].add(c);use[b].add(c);C[c].append(i)
    return [np.array(x) for x in C.values()]
def drape(B,F,arms,rope,steps=700,ease=1.03,seed=5,log=print,form=None):
    """B body points (fitted shirt), F quads, arms [(A,E,r0,r1)], rope function angle -> (z, radius)"""
    # the body is smooth: old folds of the fitted shirt go
    F=np.array(F);B=B.copy();q_=np.array(sorted({tuple(sorted((f[a],f[(a+1)%4]))) for f in F for a in range(4)}));w_=(sm((112-B[:,2])/8)*sm((14.5-np.abs(B[:,0]))/3)*sm((B[:,2]-77.5)/2))[:,None]
    for _ in range(40):
        M_=np.zeros_like(B);c_=np.zeros(len(B))
        for a,b in((0,1),(1,0)):np.add.at(M_,q_[:,a],B[q_[:,b]]);np.add.at(c_,q_[:,a],1)
        k_=.5 if _%2==0 else -.52;B+=(M_/c_[:,None]-B)*w_*k_*[1,1,0]
    ref0=B.copy()      # width of the pattern comes from the chest as it was
    if form is not None:B=form(B)
    T=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]);c0=np.array([0,-1.6]);rel=B[:,:2]-c0;an=np.arctan2(rel[:,0],-rel[:,1]);r=np.linalg.norm(rel,axis=1);z=B[:,2]
    fn=np.cross(B[T[:,1]]-B[T[:,0]],B[T[:,2]]-B[T[:,0]]);vn=np.zeros_like(B)
    for i in range(3):np.add.at(vn,T[:,i],fn)
    vn=nz(vn);vn*=np.sign((vn[:,:2]*rel).sum(1).mean())
    slv=sm((np.abs(B[:,0])-13.2-3.2*sm((101-z)/6))/3)*(z>88)
    # pattern: under the armpit the tube keeps the width of the widest place above it
    G=B.copy();to=slv<.5;ref=(z>90)&(z<106)&to;bins=np.linspace(-np.pi,np.pi,73);r0_=np.linalg.norm(ref0[:,:2]-c0,axis=1);mx=np.array([np.max(np.where(ref&(np.abs((an-a+np.pi)%(2*np.pi)-np.pi)<.16),r0_,0)) for a in bins]);mx=np.where(mx==0,np.max(mx),mx)
    for _ in range(6):mx=np.convolve(np.r_[mx[-4:-1],mx,mx[1:4]],[.25,.5,.25],'same')[3:-3]
    tube=np.maximum(np.interp(an,bins,mx),r)*ease+.35;rw=rope(an)[1];kw=sm((101-z)/17);tube=tube+(np.minimum(np.maximum(rw*1.07,r+.45),tube)-tube)*kw;w=sm((104-z)/14)*(1-slv);G[:,:2]=c0+rel/r[:,None]*(r+(tube-r)*w+.3*(1-w)*(1-slv))[:,None]
    ax=np.zeros_like(B);
    for A,E_,r0,r1 in arms:
        d=nz(E_-A);u=(B-A)@d;q=B-A-np.outer(u,d);on=((B[:,0]*np.sign(A[0]))>0)*slv;G+=(nz(q)*np.interp(u,[0,4,12],[.3,1.1,2.1])[:,None]+np.outer(np.interp(u,[3,12],[0,1.6]),d))*on[:,None]
    ed=sorted({tuple(sorted((f[a],f[b]))) for f in F for a,b in((0,1),(1,2),(2,3),(3,0),(0,2),(1,3))});ed=np.array(ed);L=np.linalg.norm(G[ed[:,0]]-G[ed[:,1]],axis=1);qd={tuple(sorted((f[a],f[(a+1)%4]))) for f in F for a in range(4)};isq=np.array([tuple(e) in qd for e in ed])
    dz=np.abs(G[ed[:,0],2]-G[ed[:,1],2])/L;L*=np.where(isq&(dz>.8),1.0,1.)
    # bending: every point and its opposite over one point
    nb=collections.defaultdict(set)
    for a,b in ed[isq]:nb[a].add(b);nb[b].add(a)
    be=set()
    for v in nb:
        l=list(nb[v])
        for i in range(len(l)):
            for j in range(i):
                if nz(G[l[i]]-G[v])@nz(G[l[j]]-G[v])<-.8:be.add(tuple(sorted((l[i],l[j]))))
    be=np.array(sorted(be));Lb=np.linalg.norm(G[be[:,0]]-G[be[:,1]],axis=1);C1=color(ed);C2=color(be)
    rng=np.random.default_rng(seed);X=G+vn*(.5+.5*(np.sin(an*5+.4)*.6+np.sin(an*8+2.3)*.5+np.sin(an*3+4)*.5)*sm((100-z)/8))[:,None]*(1-slv)[:,None]*.6;P=X.copy();pin=sm((z-111.5)/3)*(np.abs(B[:,0])<13);pin=np.maximum(pin,(z>116));S=B+vn*.3
    tr=cKDTree(B);g=-.035;ZR=82.3      # the belt catches the cloth a little lower, so the shirt falls softly over it
    for it in range(steps):
        dmp=.97 if it<steps*.7 else .90;v=(X-P)*dmp;v=np.clip(v,-.5,.5);P=X.copy();X=X+v;X[:,2]+=g
        for k in range(9):
            for c in C1:
                a,b=ed[c,0],ed[c,1];d=X[b]-X[a];l=np.linalg.norm(d,axis=1);e=l-L[c];s=np.where(e>0,.5,.12)*np.where(isq[c],1,.5);q=d*(s*e/np.maximum(l,1e-6))[:,None];X[a]+=q;X[b]-=q
            for c in C2:
                a,b=be[c,0],be[c,1];d=X[b]-X[a];l=np.linalg.norm(d,axis=1);e=np.minimum(l-Lb[c],0);q=d*(.22*e/np.maximum(l,1e-6))[:,None];X[a]+=q;X[b]-=q
            if k%2==0:
                # body below the cloth
                dd,ii=tr.query(X,k=4);w_=1/(dd+.05)**2;w_/=w_.sum(1,keepdims=True);bp=(B[ii]*w_[...,None]).sum(1);bn=nz((vn[ii]*w_[...,None]).sum(1));h=((X-bp)*bn).sum(1);m=h<.3;X[m]+=bn[m]*(.3-h[m])[:,None];t=X-P;t-=bn*(t*bn).sum(1)[:,None];X[m]-=t[m]*.25
                for A,E_,r0,r1 in arms:
                    d=nz(E_-A);u=np.clip((X-A)@d,0,30);q=X-A-np.outer(u,d);l=np.linalg.norm(q,axis=1);R=np.interp(u,[0,14],[r0,r1])+.35;m=(l<R)&(u>3)&(slv>.3);X[m]+=(q/np.maximum(l,1e-6)[:,None])[m]*(R-l)[m][:,None]
                # the rope holds the cloth: nothing goes outside its ring
                a_=np.arctan2(X[:,0]-c0[0],-(X[:,1]-c0[1]));rz,rr=rope(a_);rl=np.linalg.norm(X[:,:2]-c0,axis=1);clo=1-min(it/(steps*.55),1);hold=np.exp(-((z-ZR)/1.15)**2)*(z<90);ov=np.maximum(rl-rr-4.5*clo,0)*hold;X[:,:2]-=(X[:,:2]-c0)/rl[:,None]*ov[:,None];X[:,2]+=(rz+(z-ZR)*.8-X[:,2])*hold*.5      # tied slowly, on one line of the cloth
            X=X*(1-pin[:,None])+S*pin[:,None]
    # collar and hems are clean round lines
    cn_=collections.Counter(tuple(sorted((f[a],f[(a+1)%4]))) for f in F for a in range(4));nx=collections.defaultdict(list)
    for (a,b),c in cn_.items():
        if c==1:nx[a].append(b);nx[b].append(a)
    lp=[v for v in nx if len(nx[v])==2];la=np.array([nx[v] for v in lp]);lp=np.array(lp)
    for q in range(24):X[lp]=X[lp]+(X[la].mean(1)-X[lp])*(.5 if q%2==0 else -.47)
    rn1=np.array(sorted({x for v in lp for f in F if v in f for x in f}-set(lp.tolist())));al=collections.defaultdict(set)
    for a,b in cn_:al[a].add(b);al[b].add(a)
    for q in range(4):X[rn1]=.5*X[rn1]+.5*np.array([X[list(al[v])].mean(0) for v in rn1])
    # hard steps between narrow columns become round folds
    for _ in range(4):
        M_=np.zeros_like(X);c_=np.zeros(len(X));q_=ed[isq]
        for a,b in((0,1),(1,0)):np.add.at(M_,q_[:,a],X[q_[:,b]]);np.add.at(c_,q_[:,a],1)
        bdr=np.zeros(len(X),bool);cn_=collections.Counter(tuple(sorted((f[a],f[(a+1)%4]))) for f in F for a in range(4));bdr[[x for e,c in cn_.items() if c==1 for x in e]]=1
        X=np.where((bdr|(pin>.5))[:,None],X,X*.5+.5*M_/np.maximum(c_,1)[:,None])
    st=np.linalg.norm(X[ed[:,0]]-X[ed[:,1]],axis=1)/L;bad=ed[isq][st[isq]>1.25];log('stretched places',X[bad[:,0]].round(0)[:12].tolist() if len(bad) else 0,len(bad));log('tee: points',len(X),'cloth stretch most',st[isq].max().round(3),'rest move',np.abs(X-P).max().round(4))
    dd,ii=tr.query(X,k=4);w_=1/(dd+.05)**2;w_/=w_.sum(1,keepdims=True);bp=(B[ii]*w_[...,None]).sum(1);bn=nz((vn[ii]*w_[...,None]).sum(1));return X,np.maximum(((X-bp)*bn).sum(1),.0)
