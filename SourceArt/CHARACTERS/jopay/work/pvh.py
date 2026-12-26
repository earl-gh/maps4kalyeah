import sys,numpy as np
from multiprocessing import Pool
from pv import *
f=sys.argv[1];H=np.load(f,allow_pickle=True);V,F=H['V'],H['F'];tg=np.array([str(t) for t in H['tag']]);C=np.tile([225.,165,125],(len(V),1));C[np.char.startswith(tg,'ball')]=(245,245,245);E=edges(F)
from comp import OV,OT,COMP
SK=OT[np.isin(COMP,[0,10])&(OV[OT].mean(1)[:,2]>113)]
J=[('n',a,None) for a in(0,35,65,90)]+[('n',a,E) for a in(0,35)]+[('o',a,None) for a in(35,90)]
def go(j):k,a,e=j;return raster(V,tri(F),C,a,(0,-2,140),19,560,620,edge=e) if k=='n' else raster(OV,SK,(215,215,225),a,(0,-2,140),19,560,620)
if __name__=='__main__':
    with Pool(4) as p:sheet(p.map(go,J),sys.argv[2])
