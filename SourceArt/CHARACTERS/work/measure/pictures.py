import sys
from PIL import Image; import numpy as np,glob,json
from collections import Counter
import colorsys
def L(rgb):
    c=rgb/255; c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); Y=(c*[.2126,.7152,.0722]).sum(-1); return np.where(Y>.008856,116*np.cbrt(Y)-16,903.3*Y)
R=[]
for f in sorted(glob.glob(sys.argv[1]+'/*.png')):
    try: i=Image.open(f).convert('RGBA')
    except: continue
    a=np.asarray(i.resize((i.width//3,i.height//3))).astype(float); m=a[...,3]>200
    ys=np.where(m.any(1))[0]; y0,y1=ys[0],ys[-1]; h=y1-y0
    l=L(a[...,:3]); hs=a[...,:3].max(-1); sat=(hs-a[...,:3].min(-1))/np.maximum(hs,1)
    b=[]
    for p,q in((0,.17),(.17,.5),(.5,.78),(.78,1)):
        mm=m.copy(); mm[:int(y0+p*h)]=0; mm[int(y0+q*h):]=0
        b.append((l[mm].mean(),sat[mm].mean(),l[mm].std()))
    px=a[...,:3][m]; q=(px[::7]//1).astype(np.uint8); im=Image.fromarray(q.reshape(1,-1,3)).quantize(8,kmeans=3); cnt=np.bincount(np.asarray(im).ravel(),minlength=8)/im.width
    R.append((f.split('/')[-1][:-4],b,(l[m]<10).mean(),(l[m]>95).mean(),(sat[m]>.6).mean(),l[m].mean(),i.size))
for n,b,d,w,s,me,sz in R: print(f'{n:10s} L head/chest/legs/feet',*[f'{x[0]:4.0f}' for x in b],' sat',*[f'{x[1]:.2f}' for x in b],' sd',*[f'{x[2]:3.0f}' for x in b],f' <10 {d:.2f} >95 {w:.2f} satur {s:.2f}',sz)
A=np.array([[x[0] for x in r[1]]+[x[1] for x in r[1]]+[x[2] for x in r[1]]+[r[2],r[3],r[4],r[5]] for r in R]); print('median',np.median(A,0).round(2)); print('p10',np.percentile(A,10,0).round(2)); print('p90',np.percentile(A,90,0).round(2)); print('head lighter than feet',(A[:,0]>A[:,3]).mean(),'chest>legs',(A[:,1]>A[:,2]).mean(),'legs>feet',(A[:,2]>A[:,3]).mean())
