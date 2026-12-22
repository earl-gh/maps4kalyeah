import build,ck,skpy,loco
from build import *
import numpy as np
ck.LG=np.where(np.isin(ck.lab,[2,1,3,13,14]))[0]
def t(a):
    kick,g=a;loco.CY['Run']['kick']=kick;P=skirt(cyc('Run'),True,windv=windof(CY['Run']),**g);r=[]
    for p in P:V=lbs(p);n,v=ck.through(V);r.append(n)
    return round(np.mean(r),1),max(r),kick,str(g)
if __name__=='__main__':
    J=[(k,g) for k in(.10,.125,.15,.175) for g in(dict(gap=.014),dict(gap=.02),dict(gap=.028),dict(gap=.036),dict(gap=.028,sub=8,it=12))]
    with X(9) as x:
        for r in sorted(x.map(t,J))[:10]:print(*r)
