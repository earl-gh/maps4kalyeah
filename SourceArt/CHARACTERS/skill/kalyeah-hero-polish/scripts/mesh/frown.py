# the frown of aiming: brows go in and down, the skin between them folds. A face shape and one crease layer (blue of w2.png, which was empty)
import numpy as np,json
from PIL import Image
B=np.load('base.npz');nm=[str(x) for x in B['parts']];V=B['V'];hd=B['VP']==nm.index('head');x,y,z=V.T;g=lambda q,c,s:np.exp(-((q-c)/s)**2)
fr=hd&(y<-6)&(z>125)&(z<143);D=np.zeros_like(V)
for s in(1,-1):
    X=x*s;q=g(X,2.3,1.9)*g(z,136.7,1.7)*(X>0);o=g(X,5.6,1.5)*g(z,137.2,1.6);D[:,0]-=s*.62*q;D[:,2]-=.80*q+.30*o;D[:,1]-=.12*q
    b=g(X,1.0,.65)*g(z,136.2,1.9);D[:,1]-=.20*b      # two small swells beside the fold
D[:,1]+=.16*g(x,0,.55)*g(z,136.3,1.6);D[:,2]-=.22*g(x,0,1.4)*g(z,136.4,1.8)
ck=g(x,4.2,2.3)*g(z,130.0,1.0)*(z<131.4);D[:,2]+=.32*ck;D[:,1]-=.10*ck      # the cheek under the closed eye comes up
tg=np.zeros(len(V),bool);tg[np.where(hd)[0]]=np.array([str(t).startswith("('ball") for t in B['htag']]);D[~fr|tg]=0;i=np.where(np.abs(D).max(1)>.015)[0];json.dump(dict(i=i.tolist(),d=np.round(D[i],3).ravel().tolist()),open('frown.json','w'));print('frown points',len(i),'most cm',np.abs(D).max(0).round(2))
R=np.load('ras.npz');h=np.where((R['part']==nm.index('head')) if R['part'].max()<len(nm) else np.ones(len(R['part']),bool))[0];p=R['pos'][h];k=(p[:,1]<-9)&(p[:,2]>131.5)&(p[:,2]<140);h=h[k];p=p[k];px,py,pz=p.T
c=0*px
for s in(1,-1):      # the two upright folds, a little apart at the top
    cx=s*(.62+.10*(pz-136)+.05*(pz-136)**2);c-=.85*np.exp(-((px-cx)/.25)**2)*np.exp(-((pz-136.0)/1.35)**4);c+=.35*np.exp(-((px-cx-s*.42)/.30)**2)*np.exp(-((pz-136.0)/1.5)**4)
for zz,a in((133.75,.62),(133.05,.42)):      # short folds across the root of the nose
    c-=a*np.exp(-((pz-zz-.10*px*px)/.15)**2)*np.exp(-(px/1.15)**4)
W=np.array(Image.open('w2.png').convert('RGB')).astype(float);S=W.shape[0];I=R['I'][h].astype(int);n=int(R['I'].max())+1;n=2048 if n<=2048 else 4096
a=np.zeros((S,S));m=np.zeros((S,S));u=(I*S//n);np.add.at(a,(u[:,0],u[:,1]),c);np.add.at(m,(u[:,0],u[:,1]),1);v=np.where(m>0,a/np.maximum(m,1),0);print('crease pixels',(np.abs(v)>.1).sum(),'atlas',n,'map',S)
W[...,2]=127+np.clip(v,-1,1)*110;Image.fromarray(W.astype(np.uint8)).save('w2.png')
