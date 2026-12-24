# builds the slingshot points and sheet without Blender
import sys,numpy as np
sys.path.insert(0,'../SourceArt/CHARACTERS/slingshot')
from PIL import Image
from rig import *;from sheet import layout,bake
o_='../tirout';d=data();uv,info=layout(d['m']);P,N,W,Q=d['P'],d['N'],d['W'],d['Q']
key,first,inv=np.unique(np.c_[P,P+d['D'],W].round(4),axis=0,return_index=True,return_inverse=True);q=inv.ravel()[Q]
nm_=[('wood' if g['part'] in('handle','right','left','stub','cut','bevel') else 'patch' if g['part'].startswith('patch') else 'rubber') for g in d['m'].g]
np.savez(o_+'/slingshot.npz',co=P[first],quad=q,uv=uv[Q],normal=N[Q],pull=d['D'][first],pull_normal=d['N1'][Q],pouch=W[first],part=np.array(nm_)[d['I']],rest_pouch=REST_POUCH,pulled_pouch=pulled())
im,nm,_,_=bake(1024);[Image.fromarray(a[::-1].round().astype('uint8')).save(f'{o_}/T_Tirador{e}.png') for a,e in((im,''),(nm,'_n'))];print('triangles',2*len(q),'points',len(first))
