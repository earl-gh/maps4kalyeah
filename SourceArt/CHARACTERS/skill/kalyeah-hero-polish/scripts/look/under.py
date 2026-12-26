"""soft paint where jaw meets neck, and drawn chest relief that ends softly: python3 under.py HERO.json SITE ZTOP [RELIEF]   ZTOP: height in cm below the mouth. RELIEF 0..1: how much of the drawn collar bones stays"""
import json,base64,sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G,distance_transform_edt as DT
J=json.load(open(sys.argv[1]));s=sys.argv[2];zt=float(sys.argv[3]);d=lambda k,t:np.frombuffer(base64.b64decode(J[k]),t);v=d('v',np.float32).reshape(-1,3);uv=d('uv',np.float32).reshape(-1,2);T=d('T',np.uint16).reshape(-1,3).astype(int);p=np.array(J['part'])
def mask(S,tr,val):
    M=np.full((S,S),np.nan)
    for t in tr:
        q=np.c_[uv[t][:,0]*S,(1-uv[t][:,1])*S]-.5
        if np.ptp(q,0).max()<.01:continue
        x0,y0=np.maximum(np.floor(q.min(0)).astype(int)-1,0);x1,y1=np.minimum(np.ceil(q.max(0)).astype(int)+1,S-1);X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));K=np.array([q[0]-q[2],q[1]-q[2]]).T
        if abs(np.linalg.det(K))<1e-6:continue
        b=np.einsum('ij,jyx->iyx',np.linalg.inv(K),np.stack([X-q[2,0],Y-q[2,1]]));b=np.stack([b[0],b[1],1-b[0]-b[1]]);k=(b>=-.02).all(0);M[y0:y1+1,x0:x1+1][k]=np.einsum('iyx,i->yx',b,val[t])[k]
    return M
A=np.asarray(Image.open(s+'/a.png').convert('RGB')).astype(float);S=len(A);hd=T[p[T[:,0]]=='head'];M=mask(S,hd,v[:,2]);on=~np.isnan(M);z=np.nan_to_num(M,nan=999);w=np.clip((zt-z)/2.5,0,1);w=w*w*(3-2*w)*on
B=np.stack([G(A[...,c]*on,16*S/2048)/np.maximum(G(on.astype(float),16*S/2048),1e-3) for c in range(3)],2);A=A+(B-A)*w[...,None]
i=DT(~on,return_distances=False,return_indices=True);rim=(~on)&(DT(~on)<5)&(w[i[0],i[1]]>0);A[rim]=A[i[0][rim],i[1][rim]]
Image.fromarray(np.clip(np.round(A),0,255).astype(np.uint8)).save(s+'/a.png');print('jaw softened, dots',int((w>.02).sum()))
if len(sys.argv)>4:
    r=float(sys.argv[4]);N=np.asarray(Image.open(s+'/n.png').convert('RGB')).astype(float);S=len(N);M=mask(S,T[p[T[:,0]]=='chest'],v[:,2]);on=~np.isnan(M);w=r*np.clip(DT(on)/(26*S/2048),0,1)
    F=np.array([128,128,255.]);N[on]=F+(np.stack([G(N[...,c],2) for c in range(3)],2)[on]-F)*w[on][:,None];Image.fromarray(np.clip(np.round(N),0,255).astype(np.uint8)).save(s+'/n.png');print('chest relief dots',int(on.sum()))
