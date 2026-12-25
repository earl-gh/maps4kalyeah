# shoulders, collar and chest: ORIGINAL against new, numbers in cm
from fit import *
import pickle
O=np.load('old_parts.npz');OV=O['V'];ALL=np.concatenate([O['shirt'],O['skin']]);P=pickle.load(open('parts.pkl','rb'))['P'];tr_=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]] if F.shape[1]==4 else F
def top(V,T,x,y,z=128.):h=ray(V,T,[[x,y,z]],[[0,0,-1.]],'near')[0];return z-h
def fr(V,T,x,z):h=ray(V,T,[[x,-40.,z]],[[0,1.,0]],'near')[0];return -40+h
tk=(P['tank'][0],tr_(P['tank'][1]));ch=(P['chest'][0],tr_(P['chest'][1]));
print('top of the shirt, x across, y=1: original | new | chest new | original skin')
for x in np.arange(6,24,1.):print(x,*[np.round([np.mean([top(V,T,s*x,y) for s in(1,-1)]) for y in(-2,1,4)],1) for V,T in((OV,O['shirt']),tk,ch,(OV,O['skin']))])
print('front depth y: z, x=0,3,6,9  original all | new tank | new chest')
for z in(122,120,118,116,114,112,110,106,102):print(z,*[np.round([np.nanmean([fr(V,T,s*x+.01,z) for s in(1,-1)]) for x in(0,3,6,9,12)],1) for V,T in((OV,ALL),tk,ch)])
