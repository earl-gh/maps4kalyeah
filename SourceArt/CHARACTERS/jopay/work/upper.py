"""upper body of Jopay as ONE clean net of quads: 30 columns round the chest, a hole of 5 x 5 for each arm, rows over the shoulder to the neck.
Skin shows only at the neck and the left shoulder: there the points lie on it. The rest is a plain body with room inside the ORIGINAL shirt. Neck ring and arm rings are the last rings of head and arms, so nothing is open"""
from fit import *
from lp import loops
import collections
def upper(HV,HF,arms):
    """HV,HF head; arms: q -> (V,F). returns V,F, neck: (ids here, ids head), arm: q -> (ids here, ids arm)"""
    TS=OT[(COMP==0)&(OV[OT].mean(1)[:,2]<128)&(OV[OT].mean(1)[:,2]>108)];SHT=OT[COMP==3];tr=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
    nl=[l for l in loops(HF) if HV[l][:,2].max()<130 and len(l)==14][0];k=np.argmin(HV[nl][:,1]);nl=np.roll(nl,-k)
    if HV[nl[1],0]<0:nl=np.r_[nl[:1],nl[1:][::-1]]      # front middle first, then to his left side
    n=len(nl);assert n==14;ty=[3,1,3,1,3,1,3];ty=ty+ty[::-1];N=sum(ty);NV=HV[nl]
    V=[];F=[];lab=[]
    def add(p,l):V.append(np.asarray(p,float));lab.append(l);return len(V)-1
    ne=[add(p,'neck') for p in NV]
    # columns: j=0 front middle, 15 back middle
    j=np.arange(N);a=j*2*np.pi/N;h=N//2;side=lambda j:min(j%N,N-j%N)
    C0,C1=5,10;R0=2;HR=5;TOP=2      # hole from column 5 to 10 and row 2 to 7, then 2 rows over the shoulder
    Rn=R0+HR+TOP
    fz=np.array([93.6,96.6,99.6,102.4,105.2,108,110.8,113.4,115.6,117.2]);bz=np.array([93.6,96.8,100.2,103.6,107,110.4,113.6,116.6,119.2,121.0])
    sx=np.array([13.2,13.2,13.4,13.9,14.6,15.2,15.6,15.2,11.9,8.9]);sz=np.array([93.6,96.8,100.2,103.4,107,110.8,114.6,118.3,121.0,122.4])
    fy=np.array([-10.6,-10.4,-10.1,-9.7,-9.1,-8.4,-7.5,-6.2,-4.8,-3.6]);by=np.array([9.3,9.5,9.8,10.1,10.3,10.3,10.1,9.8,9.4,9.0])
    P=np.full((Rn+1,N),-1);
    for r in range(Rn+1):
        for c in range(N):
            s=side(c);sg=1 if c<=h else -1;
            if C0<s<C1 and R0<r<R0+HR:continue
            t=s*np.pi/h;S_,C_=np.sin(t),np.cos(t);w=S_**1.6;mz=fz[r] if C_>0 else bz[r];my=fy[r] if C_>0 else by[r];y0=1.0+3.4*r/Rn
            x=sx[r]*np.abs(S_)**.75;y=y0+(my-y0)*np.abs(C_)**.75;z=mz*(1-w)+sz[r]*w
            P[r,c]=add([x*sg,y,z],'grid')
    for r in range(Rn):
        for c in range(N):
            d=(c+1)%N;s,e=sorted((side(c),side(d)))
            if C0<=s and e<=C1 and R0<=r<R0+HR:continue
            F.append([P[r,c],P[r,d],P[r+1,d],P[r+1,c]])
    # from 30 columns to the 14 points of the neck, only quads
    c=0
    for i,t in enumerate(ty):
        b0,b1=ne[i],ne[(i+1)%n];T=[P[Rn,(c+x)%N] for x in range(t+1)]
        if t==1:F.append([T[0],T[1],b1,b0])
        else:
            m1,m2=(add((V[T[x]]*.45+(V[b0]*(1-f)+V[b1]*f)*.55),'mid') for x,f in((1,.3),(2,.7)));F+=[[m1,m2,b1,b0],[T[0],T[1],m1,b0],[T[1],T[2],m2,m1],[T[2],T[3],b1,m2]]
        c+=t
    arm={}
    for q,s in(('l',1),('r',-1)):
        AV,AF=arms[q];al=loops(AF)[0];cl=[(c if s==1 else (N-c)%N) for c in range(N)];
        hl=[P[R0,cl[c]] for c in range(C0,C1)]+[P[r,cl[C1]] for r in range(R0,R0+HR)]+[P[R0+HR,cl[c]] for c in range(C1,C0,-1)]+[P[r,cl[C0]] for r in range(R0+HR,R0,-1)];hp=np.array([V[i] for i in hl]);A=AV[al]
        nz_=lambda p:(p-p.mean(0))/np.linalg.norm(p-p.mean(0),axis=1).mean();best=min(((np.linalg.norm(nz_(hp)-nz_(np.roll(A[::d],k,0)),axis=1).sum(),k,d) for k in range(20) for d in(1,-1)));al=np.roll(al[::best[2]],best[1]);A=AV[al];print('arm',q,'turn error',round(best[0]/20,2))
        ro=[hl]
        up_=np.clip((A[:,2]-A[:,2].mean())/3,0,1)[:,None]*np.array([s*.68,0,.73])
        for f in(.27,.52,.76):ro.append([add(hp[i]*(1-f)+A[i]*f+up_[i]*1.5*np.sin(np.pi*f**.8),'bridge') for i in range(20)])
        ro.append([add(p,'arm'+q) for p in A]);arm[q]=(np.array(ro[-1]),al)
        for u,v in zip(ro,ro[1:]):F+=[[u[i],u[(i+1)%20],v[(i+1)%20],v[i]] for i in range(20)]
    V=np.array(V);F=np.array(F);lab=np.array(lab)
    # one direction for all faces, by neighbours
    E=collections.defaultdict(list)
    for i,f in enumerate(F):
        for x,y in zip(f,np.roll(f,-1)):E[tuple(sorted((x,y)))].append((i,x,y))
    fl=np.zeros(len(F),int);st=[0];fl[0]=1
    while st:
        i=st.pop();f=F[i][::fl[i]]
        for x,y in zip(f,np.roll(f,-1)):
            for k,u,v in E[tuple(sorted((x,y)))]:
                if k!=i and fl[k]==0:fl[k]=-1 if (u,v)==(x,y) else 1;st.append(k)
    assert (fl!=0).all();F=np.array([f[::s] for f,s in zip(F,fl)]);i=np.where((np.abs(V[F].mean(1)[:,0])<3.2)&(V[F].mean(1)[:,1]<-5))[0][0];n_=np.cross(V[F[i,2]]-V[F[i,0]],V[F[i,3]]-V[F[i,1]])
    if n_[1]>0:F=F[:,::-1]
    G=nbr(F,len(V));fx=np.isin(lab,['neck','arml','armr']);low=np.zeros(len(V),bool);low[P[0]]=True;tt=tr(F);m_=np.array([-1,1,1]);pr=cKDTree(V*m_).query(V)[1]
    def norm(V):
        o=np.zeros_like(V);k=np.cross(V[tt[:,1]]-V[tt[:,0]],V[tt[:,2]]-V[tt[:,0]]);[np.add.at(o,tt[:,i],k) for i in range(3)];return nz(o)
    TN=nz(np.cross(OV[TS[:,1]]-OV[TS[:,0]],OV[TS[:,2]]-OV[TS[:,0]]));tree=cKDTree(OV[TS].mean(1));IT=60;V0_=V.copy()
    for it in range(IT):
        L=G@V-V;V=V+np.where(fx[:,None],0,np.where(low[:,None],L*[1,1,0],L))*.5
        n_=norm(V);q=closest(OV,TS,V,40);q2=closest(OV,TS,V*m_,40)*m_;ok=lambda q,mm:((TN[tree.query(q*mm)[1]]*mm*n_).sum(1)>.2)
        o1,o2=ok(q,np.ones(3)),ok(q2,m_);o1=o1&(np.linalg.norm(q-V,axis=1)<2.2);o2=o2&(np.linalg.norm(q2-V,axis=1)<2.2);D=((q-V)*o1[:,None]+(q2-V)*o2[:,None])/np.maximum(o1*1.+o2,1)[:,None];w_=np.clip(o1*1.+o2,0,1)[:,None];w0_=w_.copy()
        for _ in range(3):w_=.4*w_+.6*(G@w_)
        D=(D*w0_)*w_+(V0_-V)*.30*(1-w_)
        for _ in range(3):D=.4*D+.6*(G@D);V=V+np.where(fx[:,None],0,D)*(.9 if it<IT-1 else 1);V=np.where(fx[:,None],V,(V+V[pr]*m_)/2)
        V[low,2]=93.6
    for _ in range(3):V=V+np.where((fx|low)[:,None],0,(G@V-V)*.4)
    return V,F,lab,(np.array(ne),nl),arm
if __name__=='__main__':
    from stick import stick
    from mj import out
    from like import gate
    D=body();ar={q:D['arm_'+q][:2] for q in 'lr'}
    Z=np.load('head.npz');V,F,lab,ne,arm=upper(Z['V'],Z['F'],ar);tr=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
    gate('upper',V,tr(F),OV,OT[COMP==0],lambda p:(p[:,2]>118));import pickle;pickle.dump((V,F,ar),open('up.pkl','wb'));T_=OT[COMP==3];k=lab=='grid' if hasattr(lab,'dtype') else 0;c=np.array([0,1.5,0]);o=np.c_[0*V[:,0],0*V[:,0]+1.5,V[:,2]];dd=(V-o)*[1,1,0];ln=np.linalg.norm(dd,axis=1);h=ray(OV,T_,o,dd,'near');g=(h-ln)[k];print('room to the shirt, smallest and median',np.nanmin(g).round(2),np.nanmedian(g).round(2));print(len(V),len(F))
    VV=[V,Z['V'],ar['l'][0],ar['r'][0]];FF=[F,Z['F'],ar['l'][1],ar['r'][1]];o=np.cumsum([0]+[len(v) for v in VV]);out('up.json',np.concatenate(VV),np.concatenate([np.where(f>=0,f+k,-1) for f,k in zip(FF,o)]),np.repeat([[.9,.66,.5],[.8,.58,.45],[.75,.6,.5],[.75,.6,.5]],[len(v) for v in VV],0))
