# new arm weights with the old shirt weights, written to qh.pkl for blind.py and clip_check.py
from weights1 import *
Q=pickle.load(open('qr4.pkl','rb'));a=np.unique(tris(FN));Z=W.copy();Z[a]=Q[a]
assert (Z[a]>1e-4).sum(1).max()<=4 and abs(Z[a].sum(1)-1).max()<1e-6 and not set(a)&set(np.unique(tris(B1['sh'])))
pickle.dump(Z,open('qh.pkl','wb'));print('ok')
