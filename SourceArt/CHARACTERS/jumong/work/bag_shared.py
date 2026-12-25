# hangs the finished berry pouch on the waist rope of a hero. rope: points of the rope at rest, ang: degrees from the front, minus is the right side
import os,numpy as np
Z=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'pouch3d.npz'));sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def hang(rope,cy,ang):
    a=np.radians(ang);o=np.array([np.sin(a),-np.cos(a),0]);t=np.array([-o[1],o[0],0]);c=np.array([0,cy,0]);q=rope-c;k=(np.abs(q@t)<.9)&(q@o>5);d,z=(q@o)[k],q[k][:,2];H=c+o*(d.min()+d.max())/2+[0,0,(z.min()+z.max())/2];ry,rz=np.ptp(d)/2,np.ptp(z)/2
    v,n=Z['v0'].copy(),Z['n0'].copy();r=np.hypot(v[:,1],v[:,2]);s=(np.abs(v[:,0])<.75)&(v[:,1]>-.8)&(v[:,2]>-2.2);i=.485;u=v[:,1:]/np.maximum(r,1e-6)[:,None];g=np.maximum(np.array([ry,rz])+.05-i,0);w=1-sm((-v[:,2]-.5)/1.5)   # the leather loop opens to the thickness of this rope
    v[s,1:]+=(u*g*w[:,None])[s];M=np.stack([t,-o,[0,0,1]],1)   # pouch space: x along the rope, -y out, z up
    if np.linalg.det(M)<0:M[:,0]*=-1
    W=lambda p:np.asarray(p,float)@M.T;print('hang point',H.round(2),'rope half size',ry.round(2),rz.round(2))
    return dict(v=W(v)+H,n=W(n),uv=Z['uv0'],T=Z['T0'].astype(int),H=H,o=o,pou=np.r_[W([0,-2.75,-8.0])+H,W([0,-2.6,-3.4])+H,3.7],mouth=W([0,-2.66,-1.09])+H)
