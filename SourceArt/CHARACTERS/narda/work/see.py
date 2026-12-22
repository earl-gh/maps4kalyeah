from pv import *
import sys
from concurrent.futures import ProcessPoolExecutor as X
# see.py out.jpg w clip:az,az:f,f,f ...
def row(a):
    c,az,fr,w=a;P=nclip(c);fr=[int(f) for f in fr] if fr else np.linspace(0,len(P)-1,8).round().astype(int);return [draw(P[f],float(az),w=w,h=int(w*1.1),dist=2.5) for f in fr]
if __name__=='__main__':
    J=[];L=[]
    for a in sys.argv[3:]:
        c,az,*fr=a.split(':')
        for z in az.split(','):J.append((c,z,fr[0].split(',') if fr else None,int(sys.argv[2])));L.append(c)
    with X(8) as x:sheet(list(x.map(row,J)),sys.argv[1],L)
