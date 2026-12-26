import pickle,sys,numpy as np
from multiprocessing import Pool
from pv import *
V,F,lab=pickle.load(open('tee.pkl','rb'));E=edges(F);U,UF,ar=pickle.load(open('up.pkl','rb'))
VV=[V,U,ar['l'][0],ar['r'][0]];FF=[F,UF,ar['l'][1],ar['r'][1]];o=np.cumsum([0]+[len(v) for v in VV]);A=np.concatenate(VV);B=np.concatenate([np.where(f>=0,f+k,-1) for f,k in zip(FF,o)]);C=np.repeat([[215,215,225],[225.,165,125],[225,165,125],[225,165,125]],[len(v) for v in VV],0)
def go(j):a,e=j;return raster(A,tri(B),C,a,(0,0,97),9,560,560,edge=E if e else None)
if __name__=='__main__':
    with Pool(4) as p:sheet(p.map(go,[(a,1) for a in(0,90,180,-90)]+[(a,0) for a in(0,45,180,-45)]),'t/tee.png')
