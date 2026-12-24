import numpy as np,json
P=np.load('an.npz');o=0;S=[]
for k,n in json.load(open('an.json')):
    for v in(1,0):S+=[2*(o+f)+v for f in np.linspace(0,n-1,12).astype(int)]
    o+=n
np.savez('pk.npz',X=P['X'],pose=P['pose'][S],cam=P['cam'][S],trail=P['trail'])
