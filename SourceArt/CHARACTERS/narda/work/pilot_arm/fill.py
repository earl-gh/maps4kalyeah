# a little more flesh above the elbow, on the new points only; also saved: the mesh without it
import sys
from weights1 import *
amt=float(sys.argv[1]);B=pickle.load(open('b1_round2.pkl','rb'));V2=B['V'].copy()
for r in B['armrows'][1:-1]:
    x=V2[r];h=((x-E_)@du)/cm;c=x.mean(0);d=x-c;d-=np.outer(d@du,du);d/=np.linalg.norm(d,axis=1,keepdims=True);f=amt*np.exp(-((h+3.4)/2.3)**2)*np.where(h<1,1,0)*(.6+.4*np.abs(d@bk));V2[r]=x+d*f[:,None]*cm
print('most moved cm',(np.linalg.norm(V2-B['V'],axis=1).max()/cm).round(2));B['V']=V2;pickle.dump(B,open('b1.pkl','wb'))
