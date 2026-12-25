import json,numpy as np,sys
from PIL import Image
for h,f in(('nrd','nrd/site/narda.json'),('jum','jum/site/jumong.json')):
    N=json.load(open(f));v=np.array(N['v']).reshape(-1,3);uv=np.array(N['uv']).reshape(-1,2);e=np.array(N['eyes']['l']['c']);src=N['src'];im=np.asarray(Image.open(h+'/site/w2.png').convert('RGB')).astype(int)[...,2]
    n=min(len(v),len(uv));k=np.where((abs(v[:n,0])<2.2)&(v[:n,2]>e[2]-1.5)&(v[:n,2]<e[2]+4)&(v[:n,1]<-10))[0]
    H=im.shape[0];p=uv[k];print(h,len(k),'uv box',p.min(0).round(3),p.max(0).round(3))
    for flip in(0,1):
        x=(p[:,0]*H).astype(int).clip(0,H-1);y=((1-p[:,1] if flip else p[:,1])*H).astype(int).clip(0,H-1);print('  flip',flip,'blue at the place',np.unique(im[y,x])[:12],im[y,x].max())
    ys,xs=np.where(abs(im-128)>4);print('  painted box u',xs.min()/H,xs.max()/H,'v',ys.min()/H,ys.max()/H)
