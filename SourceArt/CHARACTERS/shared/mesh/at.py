import numpy as np,colorsys
from PIL import Image,ImageDraw
W='/opt/kalyeah-hero-study/narda/work/';C=np.load(W+'clips0.npz');T=C['tri'];uv=C['triuv'];X=np.load('../nrd/fix.npz');lab=X['lab'];hair=np.zeros(len(lab),bool);hair[X['hair']]=1
L=lab[T[:,0]].copy();h=hair[T].all(1);L[h]=18
im=Image.open('../nrd/site/a_old.png').convert('RGB').resize((1000,1000));m=Image.new('RGB',(1000,1000));d=ImageDraw.Draw(m)
for t,l in zip(uv,L):
    c=tuple(int(255*x) for x in colorsys.hsv_to_rgb((l*.381)%1,.8,1-.35*(l%2)));d.polygon([(x*1000,(1-y)*1000) for x,y in t],fill=c)
for l in range(19):
    k=L==l
    if k.any():
        c=uv[k].reshape(-1,2);print(l,k.sum(),c.min(0).round(3),c.max(0).round(3));q=np.median(c,0);d.text((q[0]*1000,(1-q[1])*1000),str(l),fill='white')
o=Image.new('RGB',(2000,1000));o.paste(im,(0,0));o.paste(m,(1000,0));o.save('a.png')
