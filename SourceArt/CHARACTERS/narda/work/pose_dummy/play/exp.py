# the gray kid as small files for the browser: shape, colours, bone weights, and the arm axes that kin.py works out
import sys;sys.path.insert(0,'../kid');import os;os.chdir('../kid')
from kin import *;import json,base64
b=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
F=[[int(i) for i in f if i>=0] for f in list(K['F'])+list(K['caps'])];T=np.array([[f[0],f[i],f[i+1]] for f in F for i in range(1,len(f)-1)])
o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w/=w.sum(1,keepdims=True)
sg=np.zeros(len(V));bc=np.zeros((len(V),3))
for q in 'lr':
    for i,p in((ix['upperarm_'+q],'upperarm_'+q),(ix['lowerarm_'+q],'lowerarm_'+q)):m=o[:,0]==i;sg[m]=SEG[p][m]
    bc+=BIC[q]
segs={p:b(np.round(SEG[p]*255).astype('u1')) for p in SEG}
R=dict(names=BN,pa=[int(x) for x in PA],H=H.tolist(),n=len(V),V=b(np.round(V*100).astype('i2')),T=b(T.astype('u2')),C=b(np.round(np.clip(K['C'],0,1)*255).astype('u1')),bi=b(o.astype('u1')),bw=b(np.round(w*255).astype('u1')),seg=segs,bic=b(np.round(bc*1000).astype('i2')),A={q:{k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in A[q].items() if v is not None} for q in 'lr'})
assert len(V)<65536;json.dump(R,open('../play/kid.json','w'));print(len(V),len(T),os.path.getsize('../play/kid.json')//1024,'KB',V.min(0),V.max(0))
print({k:h(k).round(1).tolist() for k in('pelvis','thigh_l','calf_l','foot_l','ball_l','spine_03','upperarm_l','lowerarm_l','hand_l','head')});print(BN)
