# real skin against real skin: space between neighbour fingers along their length, fingertip to palm, see-through hole of the fist
import json,sys
import numpy as np
from scipy.spatial import cKDTree
import hpose as H,hsdf as S
from hsdf import FN
z=np.load('hand.npz');P,F,G=z['Ll'],z['Fl'],z['Gl'];W=H.weights(P,G,F);PO=json.load(open('poses.json'))
f0=F;T=np.r_[F[:,[0,1,2]],F[:,[0,2,3]]]
def dense(V,m,k=4):
    # many points on the faces whose corners all belong to m
    t=T[m[T].all(1)];o=[];n=[]
    a,b,c=V[t[:,0]],V[t[:,1]],V[t[:,2]];nn=np.cross(b-a,c-a);nn/=np.maximum(np.linalg.norm(nn,axis=1),1e-9)[:,None]
    for i in range(k+1):
        for j in range(k+1-i):o.append(a+(b-a)*i/k+(c-a)*j/k);n.append(nn)
    return np.concatenate(o),np.concatenate(n)
sg=1 if (lambda V:np.einsum('ij,ij->i',V[T[:,0]],np.cross(V[T[:,1]],V[T[:,2]])).sum())(P)>0 else -1
def near(A,B):
    # signed distance of the points of A to the skin of B: minus means inside
    t=cKDTree(B[0]);d,j=t.query(A[0],k=3);v=A[0]-B[0][j[:,0]];s=(v*B[1][j[:,0]]).sum(1)*sg;return np.where(s<0,-d[:,0],d[:,0])
def report(n,p=None,say=True):
    V=H.skin(P,W,H.fk(p or PO[n]),G=G);o={};D={f:[dense(V,(G[:,0]==i)&np.isin(G[:,1],r)) for r in((0,1,2),(3,4,5,6),(7,8,9,10,11,99))] for i,f in enumerate(FN+['thumb'])}
    for a,b in zip(FN,FN[1:]):
        o[a+'-'+b]=[round(float(np.percentile(near(D[a][k],(np.concatenate([D[b][x][0] for x in range(3)]),np.concatenate([D[b][x][1] for x in range(3)]))),1)),2) for k in range(3)]
    pm=dense(V,(G[:,0]<0)&(P[:,0]>.5));o['tip to palm']=[round(float(near(D[f][2],pm).min()),2) for f in FN]
    o['thumb to index, middle']=[round(float(near(D['thumb'][2],(np.concatenate([d[0] for d in D[f]]),np.concatenate([d[1] for d in D[f]]))).min()),2) for f in('index','middle')]
    if say:print(n,o)
    return V,o
if __name__=='__main__':
    for n in sys.argv[1].split(','):report(n)
