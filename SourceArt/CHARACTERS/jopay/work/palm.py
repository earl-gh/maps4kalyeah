# back of the palm: how much of a finger bone (01) pulls on points between wrist and knuckle. python3 palm.py site/x.json
import json,base64,numpy as np,sys
for f in sys.argv[1:]:
    D=json.load(open(f));n=D['n'];I=np.frombuffer(base64.b64decode(D['wi']),np.uint8).reshape(-1,4);W=np.frombuffer(base64.b64decode(D['ww']),np.float32).reshape(-1,4);V=np.frombuffer(base64.b64decode(D['v']),np.float32).reshape(-1,3)[:n] if isinstance(D['v'],str) else np.array(D['v'],float).reshape(-1,3)[:n]
    N=D['names'];H=np.array(D['H'],float);ix={b:i for i,b in enumerate(N)};P=np.array(D['part'])
    print(f)
    for q in'lr':
        o=H[ix['hand_'+q]];K=np.array([H[ix[a+'_01_'+q]] for a in('index','middle','ring','pinky')]);u=K.mean(0)-o;L=np.linalg.norm(u);u/=L;w_=np.nan_to_num(K[3]-K[0]);nn=np.cross(u,w_);nn/=np.linalg.norm(nn);nn*=1 if nn[2]>0 else -1
        m=np.isin(P,['arm_'+q,'arm']);X=V[m]-o;t=X@u/L;h=X@nn;fi=np.array([('_0' in b and b.split('_')[0] in('index','middle','ring','pinky')) for b in N]);mc=np.array(['metacarpal' in b for b in N]);la=np.array([b.startswith('lowerarm') for b in N]);g=(W[m]*fi[I[m]]).sum(1);c=(W[m]*mc[I[m]]).sum(1);a=(W[m]*la[I[m]]).sum(1);th=(W[m]*np.array(['thumb' in b for b in N])[I[m]]).sum(1);bk=(h>.3)&(th<.2)
        print(q,'length wrist to knuckle %.1f'%L,'| t: finger / palm bone / forearm share on the back');print('  '.join('%.1f: %.2f %.2f %.2f (%d)'%(s,g[k].mean(),c[k].mean(),a[k].mean(),k.sum()) for s in np.arange(-.2,1.3,.1) if (k:=bk&(np.abs(t-s)<.05)).any()))
