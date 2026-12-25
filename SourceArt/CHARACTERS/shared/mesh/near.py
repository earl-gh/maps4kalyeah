import numpy as np,sys
from scipy.spatial import cKDTree
from geo import ptri
k=int(sys.argv[1]);Z=np.load('ras.npz');nm=[str(x) for x in np.load('base.npz')['parts']];C=np.load('/opt/kalyeah-hero-study/narda/work/clips0.npz');T=C['tri'].astype(int);co=C['co']*149.68;X=np.load('../nrd/fix.npz');lab=X['lab'];h=np.zeros(len(co),bool);h[X['hair']]=1;fl=lab[T[:,0]].copy();fl[h[T].sum(1)>=2]=18
LS=dict(skirt=[4],leg=[2],head=[8,9,10,16,17],band=[11],hair=[18],shirt=[5],strap=[3,14]);P=Z['part'];op=Z['op'].astype(float);uv=np.full((len(P),2),np.nan,np.float32);tt=np.full(len(P),-1,np.int32);idx=np.arange(len(P))%4==k
for n,ls in LS.items():
    m=np.where((P==nm.index(n))&idx)[0];tr=np.where(np.isin(fl,ls))[0];kd=cKDTree(co[T[tr]].mean(1))
    for ch in np.array_split(m,max(1,len(m)//60000)):
        _,j=kd.query(op[ch],k=10);best=np.full(len(ch),1e9)
        for a in range(10):
            f=tr[j[:,a]];A,B,D=co[T[f,0]],co[T[f,1]],co[T[f,2]];q=ptri(op[ch],A,B,D);d=np.linalg.norm(q-op[ch],axis=1);g=d<best-1e-5
            if g.any():
                nn=np.cross(B-A,D-A);n2=(nn*nn).sum(1)+1e-12;w=q-A;ga=(np.cross(B-A,w)*nn).sum(1)/n2;be=(np.cross(w,D-A)*nn).sum(1)/n2;u=np.clip(np.c_[1-ga-be,be,ga],0,1);u/=u.sum(1)[:,None];U=(C['triuv'][f]*u[...,None]).sum(1);uv[ch[g]]=U[g];tt[ch[g]]=f[g];best[g]=d[g]
np.savez(f'near{k}.npz',uv=uv[idx],tt=tt[idx])
