import json,base64,numpy as np,collections
N=json.load(open('bp/bk/narda_lid.json'));D=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t)
V=D('v',np.float32).reshape(-1,3);T=D('T',np.uint16).reshape(-1,3);part=np.array(N['part']);_,wd=np.unique(np.round(V,2),axis=0,return_inverse=True);wd=wd.ravel();first={};[first.setdefault(w,i) for i,w in enumerate(wd)]
def rows(pn,cond,k=9):
    t=T[part[T[:,0]]==pn];ec=collections.Counter();nb=collections.defaultdict(set)
    for f in t:
        for i in range(3):a,b=wd[f[i]],wd[f[(i+1)%3]];ec[tuple(sorted((a,b)))]+=1;nb[a].add(b);nb[b].add(a)
    R={w for e,c in ec.items() if c==1 for w in e if cond(V[first[w]])};seen=set(R)
    for r in range(k):
        p=V[[first[w] for w in R]];an=np.degrees(np.arctan2(p[:,0],-p[:,1]));o=np.argsort(an);rad=np.hypot(p[:,0],p[:,1]);print(pn,'row',r,'n',len(R),'r %.1f-%.1f z %.1f-%.1f'%(rad.min(),rad.max(),p[:,2].min(),p[:,2].max()),'front y,z',p[np.argmin(np.abs(an))][1:].round(1),'side',p[np.argmin(np.abs(an-90))].round(1),'back',p[np.argmax(np.abs(an))][1:].round(1));R={j for i in R for j in nb[i]}-seen;seen|=R
rows('shirt',lambda p:p[2]>105);rows('head',lambda p:p[2]<125)
H=dict(zip(N['names'],N['H']));print({k:np.round(H[k],1).tolist() for k in('spine_05','neck_01','neck_02','head','clavicle_l','upperarm_l') if k in H})
# original skin and shirt fronts
import os;print(os.listdir('jum')[:0]);print([k for k in np.load('n43/base.npz',allow_pickle=True).files][:20])
