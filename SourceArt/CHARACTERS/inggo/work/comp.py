# pieces of the original and the color of every face
import json,numpy as np,scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
from PIL import Image
B=json.load(open('old/site/hero.json'));Z=np.load('old/hero.npz');S=B['S'];X0=0.
OV=(Z['v0']-[0,0,Z['v0'][:,2].min()])*S-[X0,0,0];OT=Z['lv0'][Z['T0']];UV=Z['uv0'][Z['T0']]
w=np.unique(np.round(OV,2),axis=0,return_inverse=True)[1].ravel();T=w[OT];e=np.r_[T[:,:2],T[:,1:]];L=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(w.max()+1,)*2))[1][T[:,0]]
n=np.bincount(L);o=np.argsort(-n);r=np.empty(len(n),int);r[o]=np.arange(len(n));COMP=r[L]
im=np.asarray(Image.open('../../src/T_C03_Inggo_Albedo.png').convert('RGB')).astype(float);u=UV.mean(1);px=im[np.clip(((1-u[:,1])*2048).astype(int),0,2047),np.clip((u[:,0]*2048).astype(int),0,2047)]
if __name__=='__main__':
  for k in range(COMP.max()+1):
    m=COMP==k;q=OV[OT[m]].reshape(-1,3);print(k,m.sum(),q.min(0).round(1),q.max(0).round(1),'color',np.median(px[m],0).astype(int))
  import colorsys
  from mj import out
  C=np.array([colorsys.hsv_to_rgb((k*.381966)%1,.75,.95 if k%2 else .7) for k in range(COMP.max()+1)])
  V=OV[OT].reshape(-1,3);F=np.c_[np.arange(len(V)).reshape(-1,3),-np.ones(len(OT),int)];out('comp.json',V,F,np.repeat(C[COMP],3,0));out('oldtex.json',V,F,np.repeat(px/255,3,0))
  np.savez('comp.npz',COMP=COMP,px=px)
