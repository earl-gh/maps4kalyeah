# rehang.py hero.json out.json ang : hangs the bag at another place of the rope in finished hero data
import sys,json,base64,numpy as np,bag
f,o,a=sys.argv[1:4];N=json.load(open(f));d=lambda k,t,c:np.frombuffer(base64.b64decode(N[k]),t).reshape(-1,c).copy();e=lambda x:base64.b64encode(x.tobytes()).decode()
v,n,T=d('v','f4',3),d('nn','f4',3),d('T','u2',3);r=[g for g in N['grp'] if g[2]=='rope'][0];R=v[np.unique(T[r[0]//3:(r[0]+r[1])//3])]
cy=-1.5 if 'C01' in str(N.get('id','')) or len(N['names'])>100 else float((R[:,1].min()+R[:,1].max())/2);B=bag.hang(R,cy,float(a));p=slice(*N['pg']);v[p]=B['v'];n[p]=B['n'];N['v'],N['nn']=e(v),e(n)
N['H'][N['names'].index('pouch_swing')]=B['H'].tolist();N['pou']=B['pou'].tolist();N['bag']=dict(o=B['o'].tolist());N['K']['sl']['pou']=B['mouth'].tolist();json.dump(N,open(o,'w'))
