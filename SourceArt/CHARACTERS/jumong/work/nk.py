from fit import *
import pickle
O=np.load('old_parts.npz');OV=O['V'];P=pickle.load(open('parts.pkl','rb'))['P'];C=P['chest'][0];m=len(C)//10;AL=np.concatenate([O['skin'],O['shirt']]);c=np.array([0,.4,112.])
print('columns',m)
for j in range(0,m//2+1,max(1,m//14)):
    o=[]
    for r in range(10):v=C[r*m+j];d=v-c;L=np.linalg.norm(d);h=ray(OV,AL,[c],[d/L],'near')[0];o.append(f"{v[0]:.1f},{v[1]:.1f},{v[2]:.1f}({h-L:+.1f})")
    print(j,' '.join(o))
H_=np.load('head.npz')['V'];
for z in(118,120,121,122,123,124,125,126):
    k=np.abs(H_[:,2]-z)<.6;q=H_[k&(H_[:,1]<20)]
    if len(q):a=np.arctan2(q[:,0],-q[:,1]);r=np.hypot(q[:,0],q[:,1]);d=np.c_[q[:,:2]/r[:,None],0*r];h=ray(OV,O['skin'],np.c_[0*q[:,:2],q[:,2]],d,'near');print(z,len(q),'new minus original radius',np.round((r-h)[np.argsort(a)],1).tolist()[:16])
