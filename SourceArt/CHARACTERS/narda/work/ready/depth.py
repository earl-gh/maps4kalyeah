import json,glob,numpy as np,base64
N=json.load(open('narda.json'));V=np.frombuffer(base64.b64decode(N['v']),np.float32).reshape(-1,3);o=[];pr={}
for f in sorted(glob.glob('_d[0-9]*.json')):d=json.load(open(f));o+=d['out'];pr.update(d['per'])
print('pictures with a cut deeper than 1 cm, deepest:',pr);o=np.array(o);z=V[o[:,0].astype(int)];d=o[:,1];fx=o[:,2]
print('points out',len(o),'depth 50,90,99,100 %',np.quantile(d,[.5,.9,.99,1]).round(1))
for a,b in((0,20),(20,40),(40,60),(60,80),(80,100),(100,130)):
    m=(fx>=a)&(fx<b);print('hip bend',a,b,'points',m.sum(),'| by height z0 depth 90%:',{f'{h}':(int((m&(np.abs(z[:,2]-h)<4)).sum()),round(float(np.quantile(d[m&(np.abs(z[:,2]-h)<4)],.9)),1)) for h in(28,36,44,52,60,68,76) if (m&(np.abs(z[:,2]-h)<4)).sum()>5})
