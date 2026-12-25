from pair import *;import sys
z=np.load('base.npz');nm=[str(x) for x in z['parts']]
for p in sys.argv[1:]:
    F=z['F'][z['FP']==nm.index(p)][:,:3]
    for r in(2.2,3.5,6):
        k,Q,sc,m=recover(z['V'],F,r);P=z['V'];q=Q[Q[:,3]>=0];d=np.roll(P[q],-1,1)-P[q];d/=np.linalg.norm(d,axis=2)[...,None]+1e-9;an=np.degrees(np.arccos(np.clip(-(np.roll(d,1,1)*d).sum(2),-1,1)));print(p,r,'single',(Q[:,3]<0).sum(),'paired %.3f regular %.3f closed %.3f'%sc,'quads with a corner over 160 or under 20:',((an>160)|(an<20)).any(1).sum())
