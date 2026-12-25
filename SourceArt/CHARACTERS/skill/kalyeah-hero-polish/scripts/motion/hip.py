# the lap: a shape per hip that grows with the bend. python3 hip.py add = adds what the last measuring (_d*.json) still needs; without add = only puts hip.json into narda.json
import json,glob,sys,os,numpy as np,base64
N=json.load(open('narda.json'));b=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t);V=b('v',np.float32).reshape(-1,3);src=b('src',np.int32);H=np.array(N['H']);ix={x:i for i,x in enumerate(N['names'])};L=json.load(open('lab.json'))['legs'];B=np.load('../n43/base.npz');P=B['V'];F=B['F']
wt=lambda t:min((1-np.cos(np.radians(t)))/(1-np.cos(np.radians(100))),1.3)
D={int(k):v for k,v in json.load(open('hip.json')).items()} if os.path.exists('hip.json') and '0' not in sys.argv else {}
ax={}
for i in L:
    q='l' if P[i,0]>.3 else 'r';A,C=H[ix['thigh_'+q]],H[ix['calf_'+q]];d=C-A;t=np.clip((P[i]-A)@d/(d@d),0,1);ax[i]=(A+d*t-P[i])
if 'add' in sys.argv:
    need={}
    for f in glob.glob('_d[0-9]*.json'):
        for i,dp,fx,_,_ in json.load(open(f))['out']:
            s=int(src[i])
            if P[s,2]>38 and fx>35:need.setdefault(s,[]).append((dp+.7)/max(wt(fx),.3))
    n={i:float(np.quantile(v,.93)) for i,v in need.items()};nb={i:set() for i in L}
    for f in F:
        f=[x for x in f if x>=0]
        if f[0] in nb:
            for a in f:nb[a]|=set(f)-{a}
    x=np.zeros(len(P))
    for i,v in n.items():x[i]=v
    y=x.copy()
    for _ in range(3):
        z=y.copy()
        for i in L:z[i]=max(x[i],.5*y[i]+.5*np.mean([y[j] for j in nb[i]]))
        y=z
    for i in L:
        if y[i]>.05:D[i]=min(D.get(i,0)+y[i],float(np.interp(P[i,2],[43,50,57],[.22,.6,.82]))*np.linalg.norm(ax[i]))
    json.dump({str(k):round(float(v),3) for k,v in D.items()},open('hip.json','w'))
for q in'lr':
    I=[i for i in D if (P[i,0]>.3)==(q=='l')];N['shape']['hip_'+q]=dict(i=I,d=np.round(np.concatenate([ax[i]/np.linalg.norm(ax[i])*D[i] for i in I]),3).tolist() if I else [])
json.dump(N,open('narda.json','w'));print('hip shape points',len(D),'most cm',round(max(D.values(),default=0),2))
