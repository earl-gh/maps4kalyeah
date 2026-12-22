# For every effect picture: compare with the median of its background (same camera, other effects) to get size on screen and color difference.
import glob,re,json
import numpy as np
from PIL import Image
F={}
for f in glob.glob('../out/fx/*.png'):
    h,n,b=f.replace('\\','/').split('/')[-1][:-4].split('__')
    if b!='xnear':F.setdefault((h,b),{})[n]=np.asarray(Image.open(f).convert('RGB'),float)/255
out={}
for (h,b),D in F.items():
    M=np.median(np.stack(list(D.values())),0) if len(D)>2 else None
    for n,a in D.items():
        d=np.sqrt(((a-M)**2).sum(2));m=d>.05
        out.setdefault((h,n),{})[b]=(round(float(m.mean()*100),1),round(float(np.percentile(d[m],75)),2) if m.sum()>20 else 0)
B=['Branch1896','Branch2026','Blend','Fiesta','Vacation']
print('effect: % of screen / strength of color difference on',B)
for (h,n),r in sorted(out.items()):print(h[:3],n[:34].ljust(34),*[f'{r[b][0]:5.1f}/{r[b][1]:.2f}' for b in B],'  weakest',min(B,key=lambda b:r[b][1]))
