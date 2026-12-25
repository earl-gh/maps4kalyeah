rm -f _v*.json;for g in 0,5,9 1,6,8 2,4,7 3,10;do ONLY=$g node wind.js ${1:-6} & done;wait
python3 - <<'P'
import json,glob,numpy as np,collections
P=np.load('../n43/base.npz')['V'];o=[];p={}
for f in glob.glob('_v*.json'):d=json.load(open(f));o+=d['out'];p.update(d['per'])
print('outside the skirt, % of pictures, most points, at:',p);c=collections.Counter(x[0] for x in o)
print(len(o),collections.Counter(int(P[x[0]][2]//5*5) for x in o),[(P[k].round(0).tolist(),v) for k,v in c.most_common(10)])
P
