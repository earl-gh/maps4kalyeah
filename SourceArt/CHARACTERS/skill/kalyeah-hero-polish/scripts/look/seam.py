"""paint across every ring where two parts of the body meet: python3 seam.py HERO.json SITE  -> colour and roughness step just beside the ring, in the paint. over 6 of 255 the eye sees a doll joint"""
import json,base64,sys,numpy as np
from PIL import Image
J=json.load(open(sys.argv[1]));s=sys.argv[2];d=lambda k,t:np.frombuffer(base64.b64decode(J[k]),t);v=d('v',np.float32).reshape(-1,3);uv=d('uv',np.float32).reshape(-1,2);T=d('T',np.uint16).reshape(-1,3).astype(int);p=np.array(J['part']);A,N,R=(np.asarray(Image.open(f'{s}/{k}.png').convert('RGB')).astype(int) for k in'anr')
at=lambda I,q:I[int((1-q[1])%1*len(I)),int(q[0]%1*len(I))]
key=[tuple(x) for x in np.round(v*50).astype(int)];E={};SK={'chest','head','neck','arm_l','arm_r','hips','leg','side','hand_l','hand_r'}
for t in T:
    for a in range(3):
        i,j,k=t[a],t[(a+1)%3],t[(a+2)%3];E.setdefault(tuple(sorted((key[i],key[j]))),[]).append((i,j,k))
O={}
for l in E.values():
    q=[p[x[0]] for x in l]
    if len(l)==2 and q[0]!=q[1] and set(q)<=SK:
        c=[np.mean([[at(I,(uv[i]*(1-w)+uv[j]*w)*.9+uv[k]*.1) for I in(A,N,R)] for w in(.3,.5,.7)],0) for i,j,k in l];O.setdefault('+'.join(sorted(q)),[]).append(np.abs(c[0]-c[1]).max(1).tolist()+[v[l[0][0]].round(1).tolist(),c[0][0].round().tolist(),c[1][0].round().tolist()])
bad=0
for k,L in O.items():
    m=np.array([x[:3] for x in L]);w=max(L,key=lambda x:x[0]);bad+=m[:,0].max()>6;print(f'{k:12s} {len(L):3d} edges, step colour mean {m[:,0].mean():.1f} max {m[:,0].max():.0f}, relief {m[:,1].max():.0f}, roughness {m[:,2].max():.0f}  worst at {w[3]} {w[4]} {w[5]}')
print('MARK SEEN' if bad else 'no mark')
