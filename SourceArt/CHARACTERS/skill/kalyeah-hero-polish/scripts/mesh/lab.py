# point lists per part for the checks, made new from the mesh
import numpy as np,json
b=np.load('base.npz');nm=[str(x) for x in b['parts']];V=b['V'];P=b['VP'];i=lambda *n:np.where(np.isin(P,[nm.index(x) for x in n]))[0]
lg=i('leg');sk=i('skirt');json.dump(dict(cloth=sk.tolist(),border=sk[:152].tolist(),legs=lg.tolist(),hair=i('hair').tolist(),shirt=i('shirt').tolist()),open('../nrd/lab.json','w'))
json.dump(dict(ar=i('arm_r').tolist(),al=i('arm_l').tolist(),ll=lg[(V[lg][:,0]>.3)&(V[lg][:,2]<70)].tolist(),lr=lg[(V[lg][:,0]<.3)&(V[lg][:,2]<70)].tolist()),open('../nrd/lab2.json','w'));print('lists written')
