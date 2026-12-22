import ck,skpy,loco
from build import *
ck.LG=np.where(np.isin(ck.lab,[2,1,3,13,14]))[0]
def t(a):
    c,kick,g=a;P=skirt(cyc(c,kick=kick),True,windv=windof(CY[c]),gap=g);r=[ck.through(lbs(p))[0] for p in P];return c,round(np.mean(r),1),max(r),kick,g
if __name__=='__main__':
    J=[(c,k,g) for c,ks in(('RunBoost',(.11,.14)),('RunStrafeL',(.08,.12)),('RunStrafeR',(.08,.12)),('RunBack',(.07,.1)),('Walk',(.06,.085)),('StrafeL',(.045,.06)),('CrouchStrafeL',(.035,.05))) for k in ks for g in(.02,.028,.036)]
    with X(9) as x:
        for r in sorted(x.map(t,J)):print(*r)
