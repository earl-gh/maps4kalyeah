import numpy as np
from PIL import Image
Z=np.load('ras.npz');B=np.load('base.npz');nm=[str(x) for x in B['parts']];I=Z['I'].astype(int);P=Z['part'];V=Z['pos'];nr=Z['nr'];A=np.asarray(Image.open('alb0.png')).astype(float)[I[:,0],I[:,1]]
m=(P==nm.index('head'))&(np.abs(V[:,0])<4.5)&(V[:,2]>125)&(V[:,2]<131)&(V[:,1]<-8);l=A.mean(1)
for z in np.arange(125.2,130.4,.4):
    r=[]
    for x in np.arange(-3.6,3.7,.6):
        k=m&(np.abs(V[:,2]-z)<.2)&(np.abs(V[:,0]-x)<.3);r.append(f"{l[k].mean():4.0f}/{V[k,1].min():5.1f}/{nr[k,2].mean():4.1f}" if k.any() else '  -  ')
    print(z.round(1),' '.join(r))
