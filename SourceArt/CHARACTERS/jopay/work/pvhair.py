import sys;from pva import *
Z=np.load('hairq.npz');hv,hq=Z['V'],Z['Q'];P['hair']=(hv,hq);A,B,C=pack(P);rg=np.random.default_rng(1);o=len(A)-len(hv);C=C.copy();C[o:o+int(Z['cv'])]=(60,40,40);k=o+int(Z['cv'])
for n in Z['nv']:C[k:k+n]=np.array([92,84,84])*rg.uniform(.75,1.25);k+=n
def go(j):a,cen,K,w,h=j;return raster(A,tri(B),C,a,cen,K,w,h)
if __name__=='__main__':
    J=[(a,(0,0,140),12.5,560,640) for a in(0,45,90,180,-90,-45)]
    with Pool(4) as p:sheet(p.map(go,J),'t/hair1.png',3)
