# takes stray stitch marks off the body of the shirt: thin dark lines between armpit and rope. Seams of sleeve, collar and hem stay. python3 clean.py folder_of_textures narda.json
import sys,json,base64,numpy as np
from PIL import Image,ImageDraw,ImageFilter
D,J=sys.argv[1:3];N=json.load(open(J));d=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t);V=d('v','f4').reshape(-1,3);uv=d('uv','f4').reshape(-1,2);T=d('T','u2').reshape(-1,3);p=np.array(N['part'])
a=Image.open(D+'/a.png').convert('RGB');W=a.size[0];m=Image.new('L',a.size,0);g=ImageDraw.Draw(m);n=0
for t in T[:N['grp'][0][1]//3]:
    if (p[t]!='shirt').any():continue
    z=V[t,2];x=np.abs(V[t,0])
    if z.min()<85 or z.max()>101 or x.max()>18.5:continue
    g.polygon([(u*W,(1-v)*W) for u,v in uv[t]],fill=255,outline=255);n+=1
M=np.array(m)>0;A=np.array(a).astype(float);med=np.array(a.filter(ImageFilter.MedianFilter(31))).astype(float);bri=med.mean(2)>175
dark=(med.mean(2)-A.mean(2)>4)&M&bri;dk=np.array(Image.fromarray((dark*255).astype('u1')).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.5))).astype(float)[...,None]/255*M[...,None]*bri[...,None]
Image.fromarray((A*(1-dk)+med*dk).round().astype('u1')).save(D+'/a.png')
b=Image.open(D+'/n.png').convert('RGB');w=b.size[0];k=np.array(Image.fromarray((dk[...,0]*255).astype('u1')).resize((w,w))).astype(float)[...,None]/255;B=np.array(b).astype(float);Image.fromarray((B*(1-k)+np.array([128,128,255.])*k).round().astype('u1')).save(D+'/n.png');print('triangles',n,'texels cleaned',int((dk>.5).sum()))
