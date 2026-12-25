import numpy as np,sys
from PIL import Image,ImageDraw
d=np.load('tee.npz');X=d['X'];F=d['F'];ims=[]
L=np.array([.4,-.5,.75]);L/=np.linalg.norm(L)
for a in(0,55,90,180):
    t=np.radians(a);r=np.array([np.cos(t),np.sin(t),0]);f=np.array([np.sin(t),-np.cos(t),0]) ;P=np.c_[X@r,X[:,2]];D=X@f;im=Image.new('RGB',(560,560),(120,125,130));dr=ImageDraw.Draw(im);n=np.cross(X[F[:,2]]-X[F[:,0]],X[F[:,3]]-X[F[:,1]]);n/=np.linalg.norm(n,axis=1)[:,None]
    vn=np.zeros_like(X);[np.add.at(vn,F[:,i],n) for i in range(4)];s=np.sign((n@f))
    for i in np.argsort(D[F].mean(1)):
        l=abs(n[i]@(r*.55+f*.35+np.array([0,0,.6])));q=[(280+P[j,0]*10.5,(120-P[j,1])*12) for j in F[i]];c=int(50+200*l);dr.polygon(q,fill=(c,c,c))
    ims.append(im)
o=Image.new('RGB',(2240,560));[o.paste(m,(560*i,0)) for i,m in enumerate(ims)];o.save('wt.png')
