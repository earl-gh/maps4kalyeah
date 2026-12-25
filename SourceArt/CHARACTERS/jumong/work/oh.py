import numpy as np
from hair import *
z=np.load('old_parts.npz');V=z['V'];
def hits(T,o,d):
    a,b,c=V[T].transpose(1,0,2);e1,e2=b-a,c-a;p=np.cross(d,e2);D=(e1*p).sum(1);D=np.where(abs(D)<1e-12,1e-12,D);s=o-a;u=(s*p).sum(1)/D;q=np.cross(s,e1);v=(q@d)/D;t=(e2*q).sum(1)/D;m=(u>=0)&(v>=0)&(u+v<=1)&(t>5);return np.sort(t[m]).round(1)
if __name__=='__main__':
    for a in range(0,360,20):
        A=np.radians(a);d=np.array([np.sin(A),-np.cos(A),0]);zc=148.5*(.5+.5*np.cos(A))+143*(.5-.5*np.cos(A));hh=ray(HV,HT,np.array([[0,.8,zc]]),d[None],'near').round(1)
        print(a,hh,[ (dz,list(map(float,hits(z['hair'],np.array([0,.8,zc+dz]),d)))) for dz in(-3,-1.5,0,1.5,3)])
