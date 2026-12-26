# back pockets as their own piece of cloth: outer side, thick edge, folded hem and a real opening with an inner side.
# Every point is given on the seat (along the round of the cloth, down) plus a height over the cloth. inggo.js ties them to the pants again in every frame
import numpy as np,scipy.ndimage as nd
CU,CZ,TILT=8.0,71.7,np.radians(5.)      # middle of the opening along the round, its height, the outer corner is higher
def seat(V,SHN):      # way along the round of the seat for every distance from the middle
    n2=2*((len(V)-SHN['first'])//2);v=V[SHN['first']:SHN['first']+n2];v=v[(v[:,2]>62)&(v[:,2]<71)&(v[:,1]>-1)];g=np.linspace(0,17,69);y=np.full(len(g),np.nan)
    for i,q in enumerate(g):
        m=np.abs(np.abs(v[:,0])-q)<1.6
        if m.any():y[i]=np.percentile(v[m,1],85)
    ok=~np.isnan(y);y=nd.gaussian_filter1d(np.interp(g,g[ok],y[ok]),5);return g,np.r_[0,np.cumsum(np.hypot(np.diff(g),np.diff(y)))]
def width(w):return np.interp(w,[0,7.6],[4.55,4.10])
def pockets(P,SHN):
    V,F=P['shorts'][:2];g,s=seat(V,SHN);NC=11;us=np.linspace(-1,1,NC);W=[0,.13,1.18,1.36,2.6,3.9,5.2,6.4,7.6]      # rows: the hem of the opening is two layers thick
    pts=[];                                                                     # u, w along the pocket, height, u and w on the texture
    def row(w,hf,k=1.,sh=0.):      # one row from side to side; the lowest rows bend into the point
        o=[]
        for u in us:
            t=w/7.6;ww=t*(7.6+1.9*(1-abs(u))*sm(t));o.append((u*width(min(ww,7.6))*k,ww+sh,hf(u,t)))
        return o
    sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    bulge=lambda u,t:.32+.42*(1-u*u)*(1-t)**1.2+.10*(1-u**4)*np.sin(np.pi*min(1,t*1.02))      # it stands off at the opening and lies flat at the seam
    R=[row(W[0],lambda u,t:bulge(u,t)-.02)]+[row(w,lambda u,t,w=w:bulge(u,t)+(.075 if w<1.3 else 0)) for w in W[1:]]
    n=len(R);A=np.array(R);k0=n*NC;F2=[[i*NC+j,(i+1)*NC+j,(i+1)*NC+j+1,i*NC+j+1] for i in range(n-1) for j in range(NC-1)];out=[tuple(p) for r in R for p in r];tex=[(p[0],p[1]) for p in out]
    # edge: from the top corner down the side, round the point and up the other side. Two more rings: over the round of the edge and down into the pants
    rim=[i*NC for i in range(n)]+[(n-1)*NC+j for j in range(1,NC-1)]+[i*NC+NC-1 for i in range(n-1,-1,-1)];c=np.array([0,4.2]);prev=rim
    for e,h,te in((.07,.17,.20),(.09,-.12,.50)):
        ring=[]
        for r in rim:
            p=np.array(out[r][:2]);i,j=divmod(r,NC);d=np.array([-1. if j==0 else 1. if j==NC-1 else 0.,0.])
            if i==n-1:d=d*.7+np.array([.42*np.sign(us[j]),.9]) if abs(us[j])>1e-6 else np.array([0,1.])
            d=d/np.linalg.norm(d);ring.append(len(out));out.append((*(p+d*e),h if i else h*1.));tex.append(tuple(p+d*te))
        F2+=[[prev[a],ring[a],ring[a+1],prev[a+1]] for a in range(len(rim)-1)];prev=ring
    # inner side: from the lip back down behind the hem
    pr=list(range(NC));outer=len(out)
    for w,dh,tw in((.03,-.16,-.3),(1.5,-.24,-1.7),(3.2,-.34,-3.4)):
        rw=[]
        for j,u in enumerate(us):rw.append(len(out));out.append((u*width(w)*.985,w,max(.03,bulge(u,w/9.5)+dh)));tex.append((u*width(0),tw))
        F2+=[[rw[a],pr[a],pr[a+1],rw[a+1]] for a in range(NC-1)];pr=rw
    out=np.array(out);tex=np.array(tex);F2=np.array(F2);tr=np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];tr=tr[(tr<SHN['first']+2*((len(V)-SHN['first'])//2)).all(1)];c_=V[tr].mean(1);tr=tr[(c_[:,1]>1)&(c_[:,2]>58.2)&(c_[:,2]<80)]
    a,b,c=V[tr[:,0]],V[tr[:,1]],V[tr[:,2]];fn=np.cross(b-a,c-a);VN=np.zeros_like(V)
    for k in range(3):np.add.at(VN,tr[:,k],fn)
    if VN[:,1].sum()<0:VN=-VN
    VN/=np.maximum(np.linalg.norm(VN,axis=1),1e-9)[:,None];VA,FA,UA=[],[],[];nm=0
    for si in(1,-1):
        du=out[:,0]*np.cos(TILT)+out[:,1]*np.sin(TILT);dz=out[:,0]*np.sin(TILT)-out[:,1]*np.cos(TILT);x=np.interp(CU+du,s,g)*si;z=CZ+dz;v=np.zeros((len(out),3))
        for i in range(len(out)):      # straight from behind onto the pants
            d=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);d=np.where(abs(d)<1e-9,1e-9,d);l0=((b[:,2]-c[:,2])*(x[i]-c[:,0])+(c[:,0]-b[:,0])*(z[i]-c[:,2]))/d;l1=((c[:,2]-a[:,2])*(x[i]-c[:,0])+(a[:,0]-c[:,0])*(z[i]-c[:,2]))/d;l2=1-l0-l1
            ok=np.where((l0>-1e-3)&(l1>-1e-3)&(l2>-1e-3))[0];assert len(ok),(si,out[i],x[i],z[i]);q=np.c_[l0,l1,l2][ok];y=(q*np.c_[a[ok,1],b[ok,1],c[ok,1]]).sum(1);h=y.argmax();t=ok[h];n_=(q[h][:,None]*VN[tr[t]]).sum(0);n_/=np.linalg.norm(n_);v[i]=np.array([x[i],y[h],z[i]])+n_*out[i,2]
        f=F2 if si<0 else F2[:,::-1];VA.append(v);FA.append(f+nm);UA.append((tex*[si,-1.]+[si*30+60,0])[f]);nm+=len(v)
    V2=np.concatenate(VA);F3=np.concatenate(FA);q=V2[F3];nn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);face=(nn[:len(F2)][:(n-1)*(NC-1)][:,1]).mean();
    if face<0:F3=F3[:,::-1];UA=[u[:,::-1] for u in UA]
    np.savez('pocket.npz',g=g,s=s,loc=np.r_[out,out],tex=np.r_[tex,tex],outer=outer,one=len(out),side=np.r_[np.ones(len(out)),-np.ones(len(out))])
    print('pockets: points',len(V2),'quads',len(F3));return V2,F3,np.concatenate(UA)
