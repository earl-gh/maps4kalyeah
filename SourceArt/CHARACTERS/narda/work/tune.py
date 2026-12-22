import build,ck,solve
from build import *
from concurrent.futures import ProcessPoolExecutor as X
import skpy
def t(a):
    n,kw=a;o=skpy.SV.solve;skpy.SV.solve=lambda F,**k:o(F,**{**k,**kw});P,l=make(n);skpy.SV.solve=o
    r=[ck.through(lbs(p))[0] for p in P];return n,str(kw),round(np.mean(r),1),max(r)
if __name__=='__main__':
    J=[(n,k) for k in({},dict(sub=8,it=12),dict(gap=.016),dict(sub=8,it=12,gap=.016),dict(gap=.024)) for n in('CrouchStrafeR','CrouchWalk','CrouchWalkBack','Run','Walk')]
    with X(8) as x:
        for r in x.map(t,J):print(*r)
