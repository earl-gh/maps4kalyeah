"""Narda: warmer, richer skin on face, neck, arms and legs in one step. python3 ntone.py R G B (what the skin is multiplied with)"""
import json,base64,sys,types,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
k=np.array([float(x) for x in sys.argv[1:4]]);sys.argv=['x','nar'];src=open('map.py').read();exec(src[:src.index("def mesh():")]);fs=open('../face/facepaint.py').read();ns=dict(np=np,Image=Image,ImageDraw=ImageDraw,nd=nd);exec(fs[fs.index("def raster("):fs.index("def field(")],ns)
J=json.load(open('../new_nrd/site/narda.json'));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);h=types.SimpleNamespace(uv=dec(J['uv'],np.float32).reshape(-1,2),T=dec(J['T'],np.uint16).reshape(-1,3).astype(int),part=np.array(J['part']));v=dec(J['v'],np.float32).reshape(-1,3).astype(float);sr=dec(J['src'],np.int32);R=2048;sm=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1))
im=np.asarray(Image.open('map/nar_a1.png').convert('RGB')).astype(float);out=im.copy()
def skin(q):return sm((q[:,0]-q[:,2]-22)/24)*sm((q@[.3,.6,.1]-88)/42)*sm((q[:,0]-q[:,1]-8)/14)
for parts in(['arm_l','arm_r','leg','chest'],['head']):
    I,TV,w=ns['raster'](h,parts,R);q=im[I[:,0],I[:,1]];s=skin(q)
    if parts==['head']:
        V=(v[TV]*w[...,None]).sum(1);p=Cam(L).pj(V);ball=np.isin(sr,J['eyes']['l']['i']+J['eyes']['r']['i'])[TV].all(1);f=(V[:,1]<-2);lp=nd.map_coordinates(nd.gaussian_filter(MO*1.,3),[p[:,1],p[:,0]],order=1)*f;s=s*~ball;t=1+(k-1)*(1-.45*lp)[:,None]
        # blood under the skin, from the sheet: cheeks, nose, ears
        for cx,cy,rx,ry,a in((455,560,130,95,-.55),(985,560,130,95,-.55),(722,560,80,60,.35)):
            g=np.exp(-((p[:,0]-cx)/rx)**2-((p[:,1]-cy)/ry)**2)*f*(1-lp)*a;t=t*(1-g[:,None]*np.array([.012,.034,.030]))
        g=sm((np.abs(V[:,0])-9.0)/1.4)*(V[:,2]>124)*(np.abs(V[:,1])<5);t=t*(1-g[:,None]*np.array([.015,.040,.040]))
    else:t=np.ones((len(q),3))*k
    out[I[:,0],I[:,1]]=q*(1+(t-1)*s[:,None])
    m=np.zeros((R,R),bool);m[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~m,return_indices=True)
    A_,_,_=ns['raster'](h,sorted(set(h.part.tolist())-set(parts)-{'prop','hair','band','glasses','lens','cord','stone','strap'}),R);u=np.zeros((R,R),bool);u[A_[:,0],A_[:,1]]=1;g=(d>0)&(d<5)&~u;out[g]=out[iy[g],ix[g]]
Image.fromarray(out.clip(0,255).astype(np.uint8)).save('../new_nrd/site/a.png')
