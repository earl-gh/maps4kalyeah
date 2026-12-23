# picks moments: sh3.py cams(0 dead,1 front,2 hand) count clips...
import numpy as np,json,sys
P=np.load('a3.npz');v=[int(x) for x in sys.argv[1]];n_=int(sys.argv[2]);want=sys.argv[3:];o=0;S=[]
for k,n,_ in json.load(open('a3.json')):
    if not want or k in want:
        for c in v:S+=[3*(o+f)+c for f in np.linspace(0,n-1,n_).astype(int)]
    o+=n
np.savez('s3.npz',**{k:(P[k][S] if k in('pose','cam') else P[k]) for k in P.files});print(len(S))
