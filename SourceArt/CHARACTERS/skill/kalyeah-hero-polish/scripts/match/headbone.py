"""the face hangs on the head bone only, the neck keeps its mix. python3 headbone.py SITE/hero.json
A chin or mouth that still hangs partly on the neck bone moves away from the traced lines as soon as he breathes"""
import sys,json,base64,numpy as np
P=sys.argv[1];N=json.load(open(P));d=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t);v=d('v',np.float32).reshape(-1,3);ww=d('ww',np.float32).reshape(-1,4).copy();ish=d('wi',np.uint8).reshape(-1,4)==N['names'].index('head')
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));t=sm((-3-v[:,1])/4)*sm((v[:,2]-123.8)/2)*(np.array(N['part'],object)=='head')*ish.any(1)      # heights of Jumong: 123.8 is under his chin
ww=ww*(1-t[:,None])+ish*t[:,None]*(ish.cumsum(1)==1);ww/=ww.sum(1,keepdims=True);N['ww']=base64.b64encode(ww.astype(np.float32).tobytes()).decode();json.dump(N,open(P,'w'));print('points on the head bone',int((t>.99).sum()))
