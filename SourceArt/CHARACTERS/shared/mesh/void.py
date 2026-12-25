# the empty tunnel inside a closed hand: slices across every finger, cells that lie in no flesh and have no way out. Square cm for each finger
import json,sys
import numpy as np
from scipy import ndimage as nd
import gaps as Q,hpose as H,hsdf as S
from hsdf import FN,nz
T=Q.T
def wind(V,X):
    o=np.zeros(len(X));A,B,C=V[T[:,0]],V[T[:,1]],V[T[:,2]]
    for i in range(0,len(X),400):
        p=X[i:i+400,None];a,b,c=A-p,B-p,C-p;la,lb,lc=[np.linalg.norm(x,axis=2) for x in(a,b,c)];det=(a*np.cross(b,c)).sum(2);o[i:i+400]=2*np.arctan2(det,la*lb*lc+(a*b).sum(2)*lc+(b*c).sum(2)*la+(c*a).sum(2)*lb).sum(1)/(4*np.pi)
    return np.abs(o)
def void(V,p,st=.11,pic=None):
    T_=H.fk(p);o=[];ims=[]
    for f in FN:
        # slice plane: through the knuckle, middle joint and end joint of the finger
        a,b,c=[T_[f'{f}_{i}'][1] for i in(1,2,3)];m=(a+b+c)/3;u=nz(np.array([1.,0,0])-0);n=nz(np.cross(b-a,c-b));u=nz(u-n*(u@n));w=np.cross(n,u);r=np.arange(-4.2,4.2,st);X=m+r[:,None,None]*u+r[None,:,None]*w;ins=(wind(V,X.reshape(-1,3))>.5).reshape(len(r),-1)
        fat=nd.binary_dilation(ins,iterations=1);out=nd.label(~fat)[0];edge=set(out[0])|set(out[-1])|set(out[:,0])|set(out[:,-1]);hole=(~fat)&~np.isin(out,list(edge));hole=nd.binary_dilation(hole,iterations=1)&~ins;o.append(round(float(hole.sum()*st*st),2));ims.append(np.where(hole,120,np.where(ins,220,20)).astype(np.uint8))
    if pic:
        from PIL import Image;Image.fromarray(np.concatenate(ims,1)).resize((len(ims)*len(r)*4,len(r)*4),0).save(pic)
    return o
if __name__=='__main__':
    for n in sys.argv[1].split(','):p=json.load(open('poses.json'))[n];V=H.skin(Q.P,Q.W,H.fk(p),G=Q.G);print(n,'empty space inside, sq cm, index to little:',void(V,p,pic=f'void_{n}.png'))
