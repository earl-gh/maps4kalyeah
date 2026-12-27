"""soft form shades of a finished face from its sheet. python3 formshade.py nar|ing start|more"""
import json,base64,sys,types,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
n,mode=sys.argv[1:3];sys.argv=['x',n];src=open('map.py').read();exec(src[:src.index("def mesh():")]);fs=open('../face/facepaint.py').read();ns=dict(np=np,Image=Image,ImageDraw=ImageDraw,nd=nd);exec(fs[fs.index("def raster("):fs.index("def field(")],ns)
G=nd.gaussian_filter;sm=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1));site='../new_%s/site/'%dict(nar='nrd',ing='ing')[n];now=dict(nar='map/nar_b.png',ing='map/ib.png')[n]
jw=poly(np.r_[c_(L['JAW'],300),[[L['JAW'][-1][0],150],[L['JAW'][0][0],150]]]);di=nd.distance_transform_edt(jw)
ex=grow(MO,5);low=np.zeros(1440)
for q in'lr':ex|=grow(EY[q],5)|grow(BR[q],9)
bx=np.zeros((1080,1440),bool)
for q in'lr':
    b=c_(L['BROW'][q][1],300);o_=np.argsort(b[:,0]);yy=np.interp(np.arange(1440),b[o_,0],b[o_,1],left=1e4,right=1e4);bx|=(Y>yy[None]+8)&(np.abs(X-b[:,0].mean())<np.ptp(b[:,0])/2)
top=dict(ing=430,nar=520)[n];zone=jw&~ex&((Y>top)|(bx if n=='ing' else False)|((Y>300)&(np.abs(X-720)<115) if n=='ing' else False));S=dict(ing=6,nar=7)[n];bs=(slice(870,930),slice(680,760))
def soft(f):
    a=np.asarray(Image.open(f).convert('RGB')).astype(float)@[.3,.6,.1];k=zone*1.;return G(a/np.median(a[bs])*k,S)/np.maximum(G(k,S),1e-3)
a,b=soft(ref),soft(now);cor=np.load(f'map/{n}_form.npy') if mode=='more' else np.ones((1080,1440))
q_=np.where(zone,a/np.maximum(b,.05),1.)
if n=='ing':m=q_[:,::-1];m=nd.shift(m,(0,-5),order=1,cval=1.);w=sm((440-Y)/40.)*(X<717);q_=q_*(1-w)+m*w
STR=.8;lo=np.where(di<90,.90,.70);lo=G(lo*1.,12);cor=(cor*(1+(q_.clip(.72,1.03)-1)*STR*G(zone*1.,4))).clip(lo,1.04)
# past the outline the shade runs on and fades, so the face never looks pasted on
_,(iy,ix)=nd.distance_transform_edt(di<14,return_indices=True) if 0 else nd.distance_transform_edt(~(di>=14),return_indices=True);ext=np.where((di<14)&(Y>top),cor[iy,ix],cor);cor=ext;np.save(f'map/{n}_form.npy',cor)
# every border fades: upward into the forehead, outward past the outline, no straight edge anywhere
if n=='nar':W=sm((Y-505)/120.)
else:
    B_=G(grow(bx,-10)*1.,11);mid=sm((Y-285)/130.)*np.exp(-(np.abs(X-720)/135)**4);W=np.maximum(np.maximum(sm((Y-400)/90.),mid),B_)
W=W*np.exp(-(nd.distance_transform_edt(~jw)/np.where(Y>880,95,45))**2);cor=1+(G(cor,2)-1)*W
J=json.load(open(site+dict(nar='narda',ing='inggo')[n]+'.json'));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);h=types.SimpleNamespace(uv=dec(J['uv'],np.float32).reshape(-1,2),T=dec(J['T'],np.uint16).reshape(-1,3).astype(int),part=np.array(J['part']));v=dec(J['v'],np.float32).reshape(-1,3).astype(float);sr=dec(J['src'],np.int32)
C0=np.asarray(Image.open(f'map/{n}_a2.png').convert('RGB')).astype(float);R=len(C0);I,TV,w=ns['raster'](h,['head'],R);V=(v[TV]*w[...,None]).sum(1);p=Cam(L).pj(V);ball=np.isin(sr,J['eyes']['l']['i']+J['eyes']['r']['i'])[TV].all(1)
fr=np.full((1080,1440),1e3);xi,yi=p[:,0].round().astype(int),p[:,1].round().astype(int);ok=(xi>=0)&(xi<1440)&(yi>=0)&(yi<1080)&~ball;np.minimum.at(fr,(yi[ok],xi[ok]),V[ok,1]);fr=nd.minimum_filter(fr,5);vis=np.zeros(len(V));vis[ok]=sm((fr[yi[ok],xi[ok]]+8.-V[ok,1])/3.)
c=nd.map_coordinates(cor,[p[:,1],p[:,0]],order=1,mode='nearest');c=1+(c-1)*vis*(~ball)*sm((-.5-V[:,1])/6.5);im=C0.copy();im[I[:,0],I[:,1]]=(C0[I[:,0],I[:,1]]*np.stack([c**.75,c**1.08,c**1.17],1)).clip(0,255)
m=np.zeros((R,R),bool);m[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~m,return_indices=True);A_,_,_=ns['raster'](h,sorted(set(h.part.tolist())-{'head','prop','hair','band','rope','glasses','lens','cord','stone','strap','frame','gasket','strap_g','bridge'}),R);u=np.zeros((R,R),bool);u[A_[:,0],A_[:,1]]=1;g=(d>0)&(d<5)&~u;im[g]=im[iy[g],ix[g]];Image.fromarray(im.astype(np.uint8)).save(site+'a.png');print(n,'shade',c.min().round(2),c.max().round(2))
