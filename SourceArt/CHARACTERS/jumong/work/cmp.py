# both boys in the same light and camera: original on top, new below. python3 cmp.py out.png view...
import json,base64,numpy as np,subprocess,sys,os
from PIL import Image
d=json.load(open('site/jumong.json'));ar=lambda k,t:np.frombuffer(base64.b64decode(d[k]),t)
uv=ar('uv','f4').reshape(-1,2).copy().astype(float);T=ar('T','u2').reshape(-1,3);S=1024;tx=['a.png','t.png','h.png'];im=Image.new('RGB',(2*S,2*S),(150,120,80))
for i,t in enumerate(tx):im.paste(Image.open('site/'+t).convert('RGB').resize((S,S),3),((i%2)*S,(i//2)*S))
im.save('__WORK__/jum/cmp_t.png')
cell={'body':0,'towel':1,'hair':2};o=np.full(len(uv),3)
for a,n,g in d['grp']:o[np.unique(T.ravel()[a:a+n])]=cell.get(g,3)
uv[:,1]%=1.0000001;uv[:,0]=np.clip(uv[:,0],0,1);U=np.c_[(uv[:,0]+o%2)/2,(uv[:,1]+1-o//2)/2]
json.dump(dict(v=d['v'],uv=base64.b64encode(U.astype('f4').tobytes()).decode(),nn=d['nn'],T=d['T']),open('new.json','w'))
A='../h12/characters/C02_Jumong/textures/T_C02_Jumong_Albedo.png';V=sys.argv[2:];E=dict(os.environ,PX=os.environ.get('PX','400'),COL='5');P=[subprocess.Popen(['node','still.js',m,t,o]+V,env=E) for m,t,o in(('old.json',A,'cA.png'),('new.json','cmp_t.png','cB.png'))];[p.wait() for p in P]
a,b=Image.open('cA.png'),Image.open('cB.png');c=Image.new('RGB',(a.width,a.height*2));c.paste(a,(0,0));c.paste(b,(0,a.height));c.save(sys.argv[1])
