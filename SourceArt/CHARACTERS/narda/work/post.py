# The knocked-out loop holds the skirt exactly as it settled at the end of the fall.
from rig import *
import sys;ON=sys.argv[1:]
z=dict(np.load('new.npz'));K=[i for i,n in enumerate(BN) if n.startswith('skirt_')]
z['Q_KnockoutLoop'][:,K]=z['Q_Knockout'][-1][K];z['L_KnockoutLoop'][:,K]=z['L_Knockout'][-1][K];np.savez('new.npz',**z)
def smooth(n,s,loop):
    Q=z['Q_'+n][:,K].astype(float)
    for f in range(1,len(Q)):Q[f][(Q[f]*Q[f-1]).sum(1)<0]*=-1
    m=len(Q)-1 if loop else len(Q);r=np.arange(-4,5);w=np.exp(-r**2/(2*s*s));w/=w.sum();O=0
    if loop:
        U=Q[:m]
        for k,a in zip(r,w):
            V=np.roll(U,-k,0);V=np.where((V*U).sum(2,keepdims=True)<0,-V,V);O=O+a*V
        O=np.concatenate([O,O[:1]])
    else:
        for k,a in zip(r,w):O=O+a*Q[np.clip(np.arange(m)+k,0,m-1)]
        O[0],O[-1]=Q[0],Q[-1]
    z['Q_'+n][:,K]=O/np.linalg.norm(O,axis=2,keepdims=True)
for n in [k[2:] for k in z if k[:2]=='Q_' and (not ON or k[2:] in ON)]:
    if n.startswith('CrouchWalk') or n.startswith('CrouchStrafe'):smooth(n,1.15,bool(z['loop_'+n]))
    elif n in('Splitter_Pull','Splitter_Plant','Piko_BlinkArrive','RunBoost') or n.startswith('Slide'):smooth(n,.8,bool(z['loop_'+n]))
def meet(a,b,n,end=True):
    A,B=z['Q_'+a],z['Q_'+b]
    for i in range(n):
        u=ease((n-i)/n);f=-1-i if end else i;t=B[0] if end else B[-1];A[f][K]=slerp(A[f][K],t[K],float(u))
if not ON:meet('CrouchStart','CrouchIdle',5);meet('Splitter_Rise','Splitter_Plant',5,False)
np.savez('new.npz',**z)
