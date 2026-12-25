# face data of Inggo for crunch.py
import json,base64,numpy as np
d=json.load(open('site/inggo.json'));a=lambda k,t:np.frombuffer(base64.b64decode(d[k]),t);B=np.load('body.npz');nm=[str(x) for x in B['parts']];h0=int(B['of'][nm.index('head')]);H=np.load('head.npz',allow_pickle=True);tag=[str(t) for t in H['tag']]
src=a('src','i4') if 'src' in d and isinstance(d['src'],str) else np.array(d['src'])
V=a('v','f4').reshape(-1,3);g=d['grp'][0];T=a('T','u2')[g[0]:g[0]+g[1]]
W=H['V'][[i for i,t in enumerate(tag) if t.startswith('ball')]];from scipy.spatial import cKDTree
dd,_=cKDTree(W).query(V);ball=np.where((dd<2e-3)&np.array([p=='head' for p in d['part']]))[0]
json.dump(dict(V=V.ravel().tolist(),uv=a('uv','f4').tolist(),T=T.tolist(),grp=[[0,int(g[1])]],eyes=dict(l=H['CJ'].tolist()),ball=ball.tolist()),open('facedump.json','w'));print('ball points',len(ball),'eyes in the page',d['eyes'])
