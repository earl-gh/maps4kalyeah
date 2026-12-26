"""root color under the hair goes over from the old skin to the new one, never on the ears"""
import sys,numpy as np
sys.argv=['x','jum'];import facefit,facepaint,json
from PIL import Image
S='__WORK__/';o=lambda f:np.asarray(Image.open(f).convert('RGB')).astype(float)
import os
if not os.path.exists(S+'hs/jum_skin_old.png'):Image.open(S+'hs/jum_skin.png').save(S+'hs/jum_skin_old.png')
old,sk,new=o('../jum/accepted_face/a.png'),o(S+'hs/jum_skin_old.png'),o('sjum/a.png');d=np.abs(old-sk).sum(-1);ink=np.median(sk[d>200],0);v=old-ink;a=((old-sk)*v).sum(-1)/np.maximum((v**2).sum(-1),900);a=np.where(d>6,a.clip(0,1),0);print('ink',ink,'share',(a>.05).mean())
h=facefit.Hero('jum');I,TV,w=facepaint.raster(h,['head'],2048);V=(h.v[TV]*w[...,None]).sum(1);e=facefit.sm((np.abs(V[:,0])-10.5)/.5)*facefit.sm((V[:,1]+6)/1)*facefit.sm((6-V[:,1])/1)*(V[:,2]<144.5)*(V[:,2]>130);a[I[:,0],I[:,1]]*=1-e
r=new*(1-a[...,None])+ink*a[...,None];Image.fromarray(r.clip(0,255).astype(np.uint8)).save(S+'hs/jum_skin.png')
