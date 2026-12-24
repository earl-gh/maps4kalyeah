from pvt import *
import sys
z=np.load('base.npz');V=z['V'];F=z['F'];FP=z['FP'];nm=[str(x) for x in z['parts']]
CO=dict(skirt=(80,100,60),leg=(215,160,130),head=(215,160,130),band=(240,240,240),hair=(80,60,45),shirt=(235,235,235),strap=(70,90,50),arm_l=(215,160,130),arm_r=(215,160,130),sole_l=(60,75,45),sole_r=(60,75,45),glasses=(190,195,205),cord=(170,130,80),stone=(120,125,130),wrap=(150,110,65))
q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];P=np.r_[FP,FP[q]];col=np.array([CO[nm[i]] for i in P],float)
def g(a,c,s,ex=(),**k):
    m=~np.isin(P,[nm.index(e) for e in ex]);return view(V,T[m],None,None,a,c,s,flat=col[m],**k)
if __name__=='__main__':
    sheet([g(0,[0,0,131],26),g(90,[0,-4,131],30),g(-35,[0,-3,130],28),g(0,[0,0,112],22),g(40,[0,0,112],24),g(0,[0,0,75],160),g(180,[0,0,75],160),g(90,[0,0,108],50),g(180,[0,0,108],50),g(0,[29,0,86],50),g(90,[13,0,5],28),g(20,[13,-3,5],28)],6,'a.png')
