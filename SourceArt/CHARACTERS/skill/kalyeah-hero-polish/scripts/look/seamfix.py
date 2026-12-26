"""no doll joints: python3 seamfix.py HERO.json SITE REACH  blends the paint over REACH cm on both sides of every ring where body parts meet. a side that has no own paint (all its points on one dot) stays, the other side comes to it"""
import json,base64,sys,numpy as np
from PIL import Image
from scipy.spatial import cKDTree
J=json.load(open(sys.argv[1]));s=sys.argv[2];RE=float(sys.argv[3]);d=lambda k,t:np.frombuffer(base64.b64decode(J[k]),t);v=d('v',np.float32).reshape(-1,3).astype(float);uv=d('uv',np.float32).reshape(-1,2).astype(float);T=d('T',np.uint16).reshape(-1,3).astype(int);p=np.array(J['part']);A=np.asarray(Image.open(s+'/a.png').convert('RGB')).astype(float);S=len(A)
SK=['chest','head','neck','arm_l','arm_r','hips','leg','side','hand_l','hand_r'];at=lambda q:A[int((1-q[1])%1*S),int(q[0]%1*S)];key=[tuple(x) for x in np.round(v*50).astype(int)];E={}
for t in T:
    if not all(p[x] in SK for x in t):continue
    for a in range(3):
        i,j,k=t[a],t[(a+1)%3],t[(a+2)%3];E.setdefault(tuple(sorted((key[i],key[j]))),[]).append((i,j,k))
pts={}
for l in E.values():
    if len(l)!=2:continue
    dg=[np.ptp(uv[list(x)],0).max()<1e-5 for x in l]
    if p[l[0][0]]==p[l[1][0]] and dg[0]==dg[1]:continue   # inside one part only the rim between drawn and clean skin counts
    c=[np.mean([at((uv[i]*(1-w)+uv[j]*w)*.88+uv[k]*.12) for w in(.15,.3,.5,.7,.85)],0) for i,j,k in l];fl=[np.ptp(uv[list(x)],0).max()<1e-5 for x in l]
    w=[0 if f else 1 for f in fl];w=[.5,.5] if w[0]==w[1] else w;m=(v[l[0][0]]+v[l[0][1]])/2
    for e in(0,1):pts.setdefault(p[l[e][0]],[]).append((m,(c[1-e]-c[e])*w[e],RE if p[l[0][0]]!=p[l[1][0]] else RE*.6))
D=np.zeros_like(v);use=np.zeros(len(v),bool)
for q,L in pts.items():
    P=np.array([x[0] for x in L]);C=np.array([x[1] for x in L]);k=np.where(p==q)[0];ds,i=cKDTree(P).query(v[k],min(5,len(P)));w=1/(ds+.3)**2;w/=w.sum(1,keepdims=True);rr=np.array([x[2] for x in L]);x=np.clip(1-ds[:,0]/rr[i[:,0]],0,1);D[k]=(C[i]*w[...,None]).sum(1)*(x*x*(3-2*x))[:,None];use[k]=x>0
O=np.zeros_like(A);W=np.zeros((S,S))
for ps in(1,0):                      # first the faces, then a rim of 4 dots around them
    for t in T:
        if not use[t].any() or p[t[0]] not in pts or np.ptp(uv[t],0).max()<1e-5:continue
        q=np.c_[uv[t][:,0]*S,(1-uv[t][:,1])*S]-.5;g=0 if ps else 4;x0,y0=np.maximum(np.floor(q.min(0)).astype(int)-g,0);x1,y1=np.minimum(np.ceil(q.max(0)).astype(int)+g,S-1);X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));M=np.array([q[0]-q[2],q[1]-q[2]]).T;dt=np.linalg.det(M)
        if abs(dt)<1e-6:continue
        b=np.einsum('ij,jyx->iyx',np.linalg.inv(M),np.stack([X-q[2,0],Y-q[2,1]]));b=np.stack([b[0],b[1],1-b[0]-b[1]])
        if ps:k=(b>=-1e-6).all(0)
        else:
            z=np.clip(b,0,None);z/=z.sum(0);h=np.einsum('iyx,ic->yxc',z,q);k=(np.hypot(h[...,0]-X,h[...,1]-Y)<4)&(W[y0:y1+1,x0:x1+1]==0);b=z
        c=np.einsum('iyx,ic->yxc',b,D[t]);O[y0:y1+1,x0:x1+1][k]=c[k];W[y0:y1+1,x0:x1+1][k]=1 if ps else 2
Image.fromarray(np.clip(np.round(A+O),0,255).astype(np.uint8)).save(s+'/a.png');print('blended',{k:len(x) for k,x in pts.items()},'largest change',round(np.abs(O).max(),1))
