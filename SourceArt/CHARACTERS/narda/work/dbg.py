import numpy as np,json,sys
from solve import *
np.set_printoptions(precision=2,suppress=True)
s=S(np.load('jobs/geo.npz'));c,k=sys.argv[1],int(sys.argv[2])
z=np.load(f'jobs/{c}.npz',allow_pickle=True);m={b:z[b][k] for b in z.files if b!='kw'};o=np.load(f'jobs/{c}_out.npy')[k]
pm=m['pelvis']@s.pinv;print('pelvis R\n',pm[:3,:3],pm[:3,3]);
for b in('thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r'):print(b,m[b][:3,3])
print('lim',s.lim(m,pm,26));T=s.target(m,pm)
for i,n in enumerate(['f','fl','l','bl','b','br','r','fr']):print(n,'out',*o[i],'| tgt',*T[i,[1,4]])
