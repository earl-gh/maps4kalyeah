# packs the pieces of the sheet tight: true outlines, small pieces go into the gaps of big ones, quarter turns only, the face stays upright
import numpy as np,sys
from PIL import Image,ImageDraw
from scipy import ndimage as nd, fft as sf
from multiprocessing import Pool
l=dict(np.load('lod0.npz'));b=np.load('base.npz');nm=[str(x) for x in b['parts']];F,UV,FP,PC=l['F'],l['UV'].copy(),l['FP'],l['PC'];FX={'glasses':'glasses','cord':'cord','wrap':'cord','stone':'stone'};G=512;MG=3.2/2048*G   # half of the free rim in cells
P={}
for i in range(len(F)):
    k=FX.get(nm[FP[i]],int(PC[i]));P.setdefault(k,[]).append(i)
out=[]
for k,f in P.items():
    if isinstance(k,str):q=l['box_'+k];poly=[np.array([[q[0],q[1]],[q[2],q[1]],[q[2],q[3]],[q[0],q[3]]])]
    else:poly=[UV[i][:3+(F[i][3]>=0)] for i in f]
    p=np.concatenate(poly);c=(p.min(0)+p.max(0))/2;fc=isinstance(k,str) or (nm[FP[f[0]]]=='head' and len(f)>600);ar=sum(abs(np.dot(q[:,0],np.roll(q[:,1],-1))-np.dot(q[:,1],np.roll(q[:,0],-1)))/2 for q in poly);out.append((k,[q-c for q in poly],c,fc,ar))
RT=lambda q,r:[q,np.c_[-q[:,1],q[:,0]],-q,np.c_[q[:,1],-q[:,0]]][r]
def mask(poly,s,r):
    SS=3;q=[RT(x,r)*s*G for x in poly];a=np.concatenate(q);lo=a.min(0)-MG-1;hi=a.max(0)+MG+1;w,h=np.ceil(hi-lo).astype(int)+1;im=Image.new('1',(int(w*SS),int(h*SS)));d=ImageDraw.Draw(im)
    for x in q:d.polygon([tuple(t) for t in (x-lo)*SS],fill=1,outline=1)
    m=np.asarray(im);m=nd.distance_transform_edt(~m)<=MG*SS;m=m[:h*SS,:w*SS].reshape(h,SS,w,SS).any((1,3));return m,lo
def tryit(a):
    s,seed=a;rng=np.random.default_rng(seed);key=np.array([o[4]**.5 for o in out])
    bb=np.array([max(np.ptp(np.concatenate(o[1]),axis=0)) for o in out]);key=(.5*key+.5*bb*.7)*np.exp(rng.normal(0,.10 if seed else 0,len(out)));occ=np.zeros((G,G),np.float32);pl={};S=sf.next_fast_len(G*2)
    for i in np.argsort(-key):
        k,poly,c,fc,ar=out[i];Fo=sf.rfft2(occ,(S,S));best=None
        for r in((0,) if fc else (0,1,2,3)):
            m,lo=mask(poly,s,r);h,w=m.shape
            if h>G or w>G:continue
            cv=sf.irfft2(Fo*np.conj(sf.rfft2(m.astype(np.float32),(S,S))),(S,S))[:G-h+1,:G-w+1];ok=cv<.5
            if not ok.any():continue
            Y,X=np.where(ok);co=np.maximum(Y+h,X+w)*1.0+.35*(Y+h/2+X+w/2) if seed%2==0 else (Y+h)+.12*(X+w/2);j=co.argmin()
            if best is None or co[j]<best[0]:best=(co[j],Y[j],X[j],r,m,lo)
        if best is None:return s,seed,None
        _,y,x,r,m,lo=best;h,w=m.shape;occ[y:y+h,x:x+w]=np.maximum(occ[y:y+h,x:x+w],m);pl[k]=(x-lo[0],y-lo[1],r)
    return s,seed,pl
if __name__=='__main__':
    lo,hi=1.0,None;best=None;s=1.04
    with Pool(4) as po:
        for rd in range(9):
            R=po.map(tryit,[(s,4*rd+j) if rd else (s,j) for j in range(8)],1);g=[r for r in R if r[2]]
            if g:best=g[0];lo=s
            else:hi=s
            s=s*1.05 if hi is None else (lo+hi)/2
            if hi and hi/lo<1.004:break
    print('pieces',len(out),'size against before',round(best[0],3))
    s=best[0];U=np.zeros_like(UV)
    for k,poly,c,fc,ar in out:
        x,y,r=best[2][k]
        f=P[k];U[f]=(np.stack([RT(UV[i]-c,r) for i in f])*s*G+[x,y])/G
        if isinstance(k,str):q=l['box_'+k];p=np.array([q[:2]-c,q[2:]-c])*s+np.array([x,y])/G;l['box_'+k]=np.r_[p.min(0),p.max(0)]
    U[F<0]=0;l['UV']=U;np.savez('lod0.npz',**l)
