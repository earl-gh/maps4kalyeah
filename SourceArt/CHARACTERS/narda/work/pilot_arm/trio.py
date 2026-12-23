import sys,pickle
from blind import *
from pic import sheet,paint
qs=sys.argv[1].split(',');out=sys.argv[2]
for i,f in enumerate(qs):M[f]=(pickle.load(open(f,'rb')),tris(FN),tris(SF))
def job(a):
    k,n,az,wire,sp=a
    if not wire:return shot((k,n,None,az,10,sp,'e',330))
    w=M[k][0];p=pose(n);X=skin(V,w,p);F=[tuple(t) for t in (FO if k=='old' else FN)];return paint(X,F,np.tile([.88,.64,.5],(len(F),1)),p.pos('lowerarm_r'),az,10,sp,px=330)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    vw=[('elbow 60',-90,0),('elbow 100',-90,0),('elbow 100',-90,1),('elbow 100',-140,0),('elbow 130',-90,0),('elbow 130',-130,1)]
    J=[(k,n,az,w,.2) for k in ['old']+qs for n,az,w in vw]
    with X(4) as e:I=list(e.map(job,J))
    n=len(vw);sheet([I[i:i+n] for i in range(0,len(I),n)],out,[[f'{k} {v[0]}' for v in vw] for k in ['old']+qs])
