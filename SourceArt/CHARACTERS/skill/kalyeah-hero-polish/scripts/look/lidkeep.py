"""the lid shuts, the brow stays: the step of the blink runs out below the brow. python3 lidkeep.py HERO.json LOW HIGH (cm above the eye)"""
import sys,json,base64,numpy as np
f,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);J=json.load(open(f));v=np.frombuffer(base64.b64decode(J['v']),np.float32).reshape(-1,3);s=np.frombuffer(base64.b64decode(J['src']),np.int32);z={}
for i,q in zip(s,v[:,2]):z.setdefault(int(i),q)
B=J['blink'];d=np.array(B['d'],float).reshape(len(B['i']),-1);ez=J['eyes']['l']['c'][2];h=np.array([z[int(i)] for i in B['i']])-ez;t=np.clip((h-a)/(b-a),0,1);k=1-t*t*(3-2*t);print('points of the blink',len(k),'held',int((k<.99).sum()),'step above the brow line before',np.abs(d[h>b]).max().round(2) if (h>b).any() else 0)
d*=k[:,None];B['d']=d.round(4).reshape(np.array(B['d'],dtype=object).shape if not isinstance(B['d'][0],list) else (len(k),-1)).tolist();json.dump(J,open(f,'w'))
