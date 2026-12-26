"""skin of a hero in one step: face, neck, arms, legs. python3 otone.py jum|ing R G B"""
import json,base64,sys,types,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
n=sys.argv[1];k=np.array([float(x) for x in sys.argv[2:5]]);S_,J_=dict(jum=('../new_jum/site/','jumong.json'),ing=('../new_ing/site/','inggo.json'))[n]
fs=open('../face/facepaint.py').read();ns=dict(np=np,Image=Image,ImageDraw=ImageDraw,nd=nd);exec(fs[fs.index("def raster("):fs.index("def field(")],ns)
J=json.load(open(S_+J_));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);h=types.SimpleNamespace(uv=dec(J['uv'],np.float32).reshape(-1,2),T=dec(J['T'],np.uint16).reshape(-1,3).astype(int),part=np.array(J['part']));sr=dec(J['src'],np.int32);sm=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1))
im=np.asarray(Image.open(f'map/{n}_a1.png').convert('RGB')).astype(float);R=len(im);out=im.copy();P=[p for p in('head','arm_l','arm_r','leg','chest','hips','leg_cap','scalp') if (h.part==p).any()]
I,TV,w=ns['raster'](h,P,R);q=im[I[:,0],I[:,1]];ball=np.isin(sr,J['eyes']['l']['i']+J['eyes']['r']['i'])[TV].all(1)&(h.part[TV[:,0]]=='head')
s=sm((q[:,0]-q[:,2]-22)/24)*sm((q@[.3,.6,.1]-62)/46)*sm((q[:,0]-q[:,1]-8)/14)*~ball;out[I[:,0],I[:,1]]=q*(1+(k-1)*s[:,None])
m=np.zeros((R,R),bool);m[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~m,return_indices=True);A_,_,_=ns['raster'](h,sorted(set(h.part.tolist())-set(P)-{'prop','hair','band','rope','towel'}),R);u=np.zeros((R,R),bool);u[A_[:,0],A_[:,1]]=1;g=(d>0)&(d<5)&~u;out[g]=out[iy[g],ix[g]];Image.fromarray(out.clip(0,255).astype(np.uint8)).save(S_+'a.png');print(n,P,'skin',round(s.mean(),2),'mean',np.median(q[s>.9],0),'->',np.median(out[I[:,0],I[:,1]][s>.9],0))
