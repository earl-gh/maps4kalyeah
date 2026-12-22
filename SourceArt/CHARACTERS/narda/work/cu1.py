from cu import *
import sys
z=np.load('mesh.npz');k=np.ones(len(D['tri']),bool);k[z['drop']]=0;n=len(D['co']);co=np.r_[D['co'],z['v0']];T=np.r_[D['tri'][k],z['f0']+n];U=np.r_[D['triuv'][k],np.tile(z['uv'],(len(z['f0']),3,1))]
t=load(S+'tex/T_C01_Narda_Albedo.png');v=[close(co,T,U,t,*x,px=520,dens=2.2) for x in VIEW]
save([v[:3],v[3:]],'cu1.jpg')
