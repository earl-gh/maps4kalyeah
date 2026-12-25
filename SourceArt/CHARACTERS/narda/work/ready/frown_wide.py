# the pull of the brows for a hero with thick brows: one wide smooth pull over the whole brow, so the painted brow does not break
import json,sys,numpy as np      # python frown_wide.py IN.json facedump.json OUT.json
N=json.load(open(sys.argv[1]));d=json.load(open(sys.argv[2]));V=np.array(d['V']).reshape(-1,3);src=np.array(d['src']);ex,ey,ez=d['eyes']['l'];sm=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1))
b={}
for i,s in enumerate(src):
    if s>=0 and s not in b:b[int(s)]=i
ids=np.array(sorted(b));P=V[[b[i] for i in ids]];part=np.array(d['part'])[[b[i] for i in ids]] if len(d['part'])==len(V) else None
x,y,z=P.T;X=abs(x);S=np.sign(x);h=z-ez;lo=-1.6+2.3*sm((X-1.2)/1.6);Z=sm((h-lo)/(3.3-lo))*(1-sm((h-4.4)/2.6));front=(y<ey-.3)&(h>-4)&(h<8)
old={i for i in N['frown']['i']};own=np.array([i in old for i in ids]);ball=np.isin([b[i] for i in ids],d['ball']);band=np.array([str(p) in('band','prop','hair','rope','towel','fringe') for p in part])
# only skin of the face: what hangs on the old list, or lies beside it and is not band, hair or eye
ok=front&~ball&~band
inn=np.exp(-(np.maximum(X-2.6,0)/3.0)**2);D=np.zeros_like(P)
D[:,2]-=1.35*inn*Z*(.55+.45*sm(X/1.6));D[:,0]-=S*.60*Z*np.exp(-(np.maximum(X-2.4,0)/2.6)**2)*sm(X/2.0);D[:,1]-=.22*Z*np.exp(-((X-1.7)/1.3)**2)
ck=np.exp(-((x-5.4)/3)**2)*np.exp(-((h+4.0)/1.5)**2)*(h<-2.2);D[:,2]+=.38*ck;D[:,1]-=.12*ck
D[~ok]=0;m=np.abs(D).max(1)>.01;N['frown']=dict(i=ids[m].tolist(),d=np.round(D[m],3).ravel().tolist());json.dump(N,open(sys.argv[3],'w'),separators=(',',':'));print('points',int(m.sum()),'were',len(old),'parts',{str(p):int(c) for p,c in zip(*np.unique(part[m],return_counts=True))},'most',np.abs(D).max(0).round(2))
