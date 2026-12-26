"""names every triangle of the ORIGINAL Jopay and leaves out the second bag, which is melted into the back of the shirt.
python3 split.py hero.npz albedo.png out.npz picture.png   Needs comp.npz from comp.py in the same folder as hero.npz"""
import numpy as np,sys,os
from PIL import Image
hz,al,out,pic=sys.argv[1:];Z=np.load(hz);C=np.load(os.path.join(os.path.dirname(hz),'comp.npz'))['COMP'];N=[str(x) for x in Z['names']]
v=Z['v0'];S=185.4617633;V=(v-[0,0,v[:,2].min()])*S;T=Z['lv0'][Z['T0']];c=V[T].mean(1);UV=Z['uv0'][Z['T0']].mean(1)
im=np.asarray(Image.open(al).convert('RGB')).astype(int);n=im.shape[0];px=im[np.clip(((1-UV[:,1])*n).astype(int),0,n-1),np.clip((UV[:,0]*n).astype(int),0,n-1)]
bag=[N.index(b) for b in N if b.startswith('bag')];w=np.where(np.isin(Z['wi0'],bag),Z['ww0'],0).sum(1)[T].mean(1)
r,g,b=px.T;purple=(r>g+25)&(b>g+35)&(r<200)&(g<120);denim=(b>r+15)&(r<100);
front=C==1;box=(c[:,0]>8)&(c[:,1]>-3)&(c[:,2]>66)&(c[:,2]<104)
wide=(c[:,0]>3)&(c[:,1]>-6)&(c[:,2]>66)&(c[:,2]<106);fur=(b>g+6)&(b>150)&(g>120);horn=(r>150)&(g<120)&(b<120)&(c[:,1]>0)
rear=~front&(C==0)&((box&(w>.3))|(wide&(fur|horn)));small=box&(C>=28)|((C>=28)&(c[:,2]>66)&(c[:,2]<104)&(c[:,0]>5))
print('front bag',front.sum(),'rear bag',rear.sum(),'of it purple',(rear&purple).sum(),'denim',(rear&denim).sum(),'small scraps',small.sum())
left=(C==0)&wide&~rear;print('fur or horn left in the shirt near the bag',(left&(fur|horn)).sum(),'of',left.sum())
np.savez(out,front=front,rear=rear,small=small)
im2=Image.new('RGB',(1500,700),(150,150,150));from PIL import ImageDraw;d=ImageDraw.Draw(im2);fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
for k,(keep,ox) in enumerate(((np.ones(len(T),bool),0),(~rear&~small,500),(rear|small,1000))):      # seen from the back, waist to shoulder
    m=np.where(keep&(c[:,2]>58)&(c[:,2]<135)&(fn[:,1]>0))[0]
    for t in m[np.argsort(c[m,1])]:d.polygon([(ox+250-p[0]*7,680-(p[2]-50)*7) for p in V[T[t]]],fill=tuple(int(x) for x in px[t]))
im2.save(pic)
