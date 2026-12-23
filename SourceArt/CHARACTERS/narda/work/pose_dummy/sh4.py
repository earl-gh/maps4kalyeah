import numpy as np,json,sys
P=np.load('a4.npz');v=[int(x) for x in sys.argv[1]];n_=int(sys.argv[2]);want=sys.argv[3:];o=0;S=[]
for k,n,_ in json.load(open('a4.json')):
    if not want or k in want:
        for c in v:S+=[2*(o+f)+c for f in np.linspace(2,n-4,n_).astype(int)]
    o+=n
np.savez('s4.npz',**{k:(P[k][S] if k in('pose','cam') else P[k]) for k in P.files})
