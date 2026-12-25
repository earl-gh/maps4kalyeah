import numpy as np
m=np.load('../nrd/m.npz',allow_pickle=True);b=np.load('../n43/base.npz',allow_pickle=True)
O=m['b_v']*149.68;lv=m['b_lv'];ps,pt=m['b_ps'],m['b_pt'];print('orig box',O.min(0),O.max(0));V=b['V'];print('new box',V.min(0),V.max(0));print('parts',b['parts'],'names',[ (n,np.round(h,1).tolist()) for n,h in zip(b['names'],b['H']) if str(n) in('neck_01','head','clavicle_l','upperarm_l','spine_05')])
T=np.array([lv[p:p+t] for p,t in zip(ps,pt)if t==3]);F=b['F'];Tn=np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];FP=np.r_[b['FP'],b['FP'][F[:,3]>=0]]
def top(V,T,x,y):
    A,B,C=V[T[:,0],:2],V[T[:,1],:2],V[T[:,2],:2];p=np.array([x,y]);d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(B[:,1]-A[:,1])*(C[:,0]-A[:,0]);d=np.where(abs(d)<1e-9,1e-9,d);u=((p[0]-A[:,0])*(C[:,1]-A[:,1])-(p[1]-A[:,1])*(C[:,0]-A[:,0]))/d;v=((B[:,0]-A[:,0])*(p[1]-A[:,1])-(B[:,1]-A[:,1])*(p[0]-A[:,0]))/d;k=(u>=0)&(v>=0)&(u+v<=1);z=V[T[:,0],2]*(1-u-v)+V[T[:,1],2]*u+V[T[:,2],2]*v;z=z[k];return z
hair=[i for i,p in enumerate(b['parts']) if 'hair' in str(p)];Tk=Tn[~np.isin(FP,hair)]
for nm,V_,T_ in(('orig',O,T),('new',V,Tk)):
    for s in(1,-1):
        r=[]
        for x in range(4,24):
            z=[q for y in np.arange(-6,9,1.) for q in top(V_,T_,s*x,y) if q<(126 if x<9 else 124)];r.append(f'{max(z):.1f}' if z else '-')
        print(nm,s,' '.join(r))
print('--- all surfaces over 104 cm, left side, hair of the original included')
for x in(8,10,11,12,13,14,15,16):
    for y in(-3,0,3):print(x,y,'orig',sorted({round(float(q),1) for s in(1,-1) for q in top(O,T,s*x,y) if 104<q<119}),'new',sorted({round(float(q),1) for q in top(V,Tk,x,y) if 104<q<119}))
