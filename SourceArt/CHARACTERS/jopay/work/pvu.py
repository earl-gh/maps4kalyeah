import pickle,numpy as np
from multiprocessing import Pool
from pv import *
V,F,ar=pickle.load(open('up.pkl','rb'));Z=np.load('head.npz')
VV=[V,Z['V'],ar['l'][0],ar['r'][0]];FF=[F,Z['F'],ar['l'][1],ar['r'][1]];o=np.cumsum([0]+[len(v) for v in VV]);A=np.concatenate(VV);B=np.concatenate([np.where(f>=0,f+k,-1) for f,k in zip(FF,o)]);C=np.repeat([[205,205,215],[225.,165,125],[190,170,160],[190,170,160]],[len(v) for v in VV],0);E=edges(B)
def go(a):return raster(A,tri(B),C,a,(0,0,111),12,560,500,edge=E)
if __name__=='__main__':
    with Pool(4) as p:sheet(p.map(go,(0,45,90,180)),'t/up.png')
