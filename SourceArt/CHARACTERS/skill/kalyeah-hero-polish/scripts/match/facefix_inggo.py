"""Inggo: nose, nostrils and lips to the lines of the sheet, eyes of the sheet, calm eyeball, teeth darker to the sides"""
import os,json,base64,sys,types,numpy as np
if os.path.exists('map/ing_mm.json'):os.remove('map/ing_mm.json')
from scipy.interpolate import RBFInterpolator
sys.argv=['x','ing'];src=open('map.py').read();exec(src[:src.index("def parts(f,S):")]);fs=open('../face/facepaint.py').read();ns=dict(np=np,Image=Image,ImageDraw=ImageDraw,nd=nd);exec(fs[fs.index("def raster("):fs.index("def field(")],ns)
J=json.load(open('map/inggo_before.json'));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);v=dec(J['v'],np.float32).reshape(-1,3).astype(float);nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);Tr=dec(J['T'],np.uint16).reshape(-1,3).astype(int);sr=dec(J['src'],np.int32)
part=np.array(J['part'],object);hd=part=='head';C=Cam(L);p=C.pj(v);o=v.copy();sm=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1));ball=np.isin(sr,J['eyes']['l']['i']+J['eyes']['r']['i'])&hd
def ring(e):t=np.linspace(0,2*np.pi,9)[:-1];a=np.radians(e[4]);x,y=e[2]*np.cos(t),e[3]*np.sin(t);return np.c_[e[0]+x*np.cos(a)-y*np.sin(a),e[1]+x*np.sin(a)+y*np.cos(a)]
A,B_=[],[]
a,b=c_(NO[1],200)[::12],c_(NO[0],200)[::12];k=a[:,1]>560;A.append(a[k]);B_.append(b[k])
for e,g in zip(HO[1],HO[0]):A.append(ring(e));B_.append(ring((g[0],g[1]+1,e[2]-.5,8.2,e[4])))      # move whole, press only a little: a hard press smears the paint
z=np.array([[720,y] for y in(500,530,560)]+[[x,y] for x in(560,880) for y in(520,580,640)]+[[x,668] for x in(640,720,800)],float);A.append(z);B_.append(z)
for k_,X_ in(('T',T),('U',U),('D',D),('B',B)):A.append(MM[k_][20:-20:26]);B_.append(X_[20:-20:26])
A=np.concatenate(A);d=(np.concatenate(B_)-A).clip(-14,14);ff=RBFInterpolator(A,d,smoothing=60,kernel='thin_plate_spline',degree=1)
def win(q):
    w1=1-sm(np.hypot(np.maximum(np.abs(q[:,0]-720)-115,0)/50,np.maximum(np.maximum(560-q[:,1],q[:,1]-660),0)/45));w2=1-sm(np.hypot(np.maximum(np.abs(q[:,0]-735)-225,0)/60,np.maximum(np.maximum(680-q[:,1],q[:,1]-790),0)/45));return np.maximum(w1,w2)
mv=lambda q:q+np.clip(ff(q)*win(q)[:,None],-13,13)
i=np.where(hd&~ball&(v[:,1]<-3)&(p[:,0]>440)&(p[:,0]<1030)&(p[:,1]>500)&(p[:,1]<850))[0];D_=mv(p[i])-p[i];kk=L['K']*700/(700+v[i,1]+10);o[i,0]+=D_[:,0]/kk;o[i,2]-=D_[:,1]/kk
_,wl=np.unique(v[hd].round(4),axis=0,return_inverse=True);wl=wl.ravel();ix=np.full(len(v),-1);ix[hd]=wl;TH=Tr[hd[Tr].all(1)];fl=lambda P:np.cross(P[TH[:,1]]-P[TH[:,0]],P[TH[:,2]]-P[TH[:,0]])
def nrm(P):
    n_=fl(P);a=np.zeros((wl.max()+1,3));[np.add.at(a,ix[TH[:,k]],n_) for k in range(3)];return a/np.maximum(np.linalg.norm(a,axis=1),1e-9)[:,None]
dn=(nrm(o)-nrm(v))[ix[hd]];n2=nn.copy();n2[hd]+=dn;n2/=np.maximum(np.linalg.norm(n2,axis=1),1e-9)[:,None];print('moved',len(i),'largest',np.abs(D_).max(0).round(1),'turned faces',int(((fl(o)*fl(v)).sum(1)<0).sum()))
enc=lambda a:base64.b64encode(a.astype(np.float32).tobytes()).decode();J['v']=enc(o);J['nn']=enc(n2);json.dump(J,open('../new_ing/site/inggo.json','w'),separators=(',',':'))
json.dump(dict(MM={k:mv(q).tolist() for k,q in MM.items()},NO=mv(np.array(NO[1],float)).tolist(),HO=[mv(ring(e)).tolist() for e in HO[1]]),open('map/ing_mm.json','w'))
# paint
R=2048;h=types.SimpleNamespace(uv=dec(J['uv'],np.float32).reshape(-1,2),T=Tr,part=part.astype(str));im=np.asarray(Image.open('map/ing_a2_orig.png').convert('RGB')).astype(float);ro_=Image.open('map/ing_r0.png');md=ro_.mode;rr=np.asarray(ro_.convert('L').resize((R,R),1)).copy();I,TV,w=ns['raster'](h,['head'],R);V=(v[TV]*w[...,None]).sum(1);print('rough of the eye',end=' ')
PRM=dict(r=dict(i=(.05,.084,1.525),p=(.04,.02,.755),g=(-.84,.336,.25,.205)),l=dict(i=(-.10,.105,1.537),p=(-.063,.0,.73),g=(-.80,.21,.21,.185)))
for q in'lr':
    e=np.where(np.isin(sr,J['eyes'][q]['i'])[TV].all(1))[0];r=V[e]-np.array(J['eyes'][q]['c']);r/=np.linalg.norm(r,axis=1)[:,None];X_,Z_=r[:,0]*3.75,r[:,2]*3.75;f=r[:,1]<0;P=PRM[q];C_=im[I[e,0],I[e,1]].copy()
    x,z_,IR_=X_-P['i'][0],Z_-P['i'][1],P['i'][2];rad=np.where(f,np.hypot(x,z_),9);an=np.arctan2(z_,x);g=np.clip((z_+IR_)/(2*IR_),0,1)[:,None];ic=np.array([128,76,24.])*(1-g)+np.array([54,29,15.])*g;ic*=(.93+.12*(.5+.5*np.sin(an*29+2*np.sin(an*6)))*np.clip(rad/IR_,0,1))[:,None];ic*=1-.42*sm((rad-IR_*.84)/(IR_*.17))[:,None]
    pr=np.where(f,np.hypot(X_-P['p'][0],Z_-P['p'][1]),9);ic+=(np.array([50,26,15.])-ic)*(.95*sm((P['p'][2]+.06-pr)/.14))[:,None];k=sm((IR_+.03-rad)/.08)[:,None];C_=C_*(1-k)+ic*k
    gx,gz,ga,gb=P['g'];k=sm((1.12-np.where(f,np.hypot((X_-gx)/ga,(Z_-gz)/gb),9))/.26)[:,None]*.97;C_=C_*(1-k)+np.array([236,226,214.])*k;im[I[e,0],I[e,1]]=C_;print(q,np.median(rr[I[e,0],I[e,1]]),end=' ');rr[I[e,0],I[e,1]]=232
print();It,TVt,wt=ns['raster'](h,['teeth'],R);pt=C.pj((v[TVt]*wt[...,None]).sum(1));f=1-.34*sm((np.abs(pt[:,0]-742)-70)/120)-.10*sm((722-pt[:,1])/14);im[It[:,0],It[:,1]]*=f[:,None]*np.array([1,.97,.95])
# the skin right around the nostrils is evened out, the slit itself painted soft and thin
ps=C.pj((o[TV]*w[...,None]).sum(1));fr=(V[:,1]<-6);col=im[I[:,0],I[:,1]].copy();pic=np.zeros((1080,1440,3));cnt=np.zeros((1080,1440));k=fr&(ps[:,0]>560)&(ps[:,0]<880)&(ps[:,1]>520)&(ps[:,1]<680);xx,yy=ps[k,0].round().astype(int),ps[k,1].round().astype(int);np.add.at(pic,(yy,xx),col[k]);np.add.at(cnt,(yy,xx),1)
def E_(g,sx,sy):t=np.radians(g[4]);u=(ps[:,0]-g[0])*np.cos(t)+(ps[:,1]-g[1])*np.sin(t);q=-(ps[:,0]-g[0])*np.sin(t)+(ps[:,1]-g[1])*np.cos(t);return np.hypot(u/(g[2]*sx),q/(g[3]*sy))
hole=np.zeros((1080,1440),bool)
for g in HO[0]:hole|=ell(g[0],g[1]+3,g[2]*1.35,g[3]*2.6,g[4])
kk_=(~hole)*(cnt>0)*1.;base=nd.gaussian_filter(pic/np.maximum(cnt,1)[...,None]*kk_[...,None],(9,9,0))/np.maximum(nd.gaussian_filter(kk_,9),1e-3)[...,None];bs_=np.stack([nd.map_coordinates(base[...,j],[ps[:,1],ps[:,0]],order=1) for j in range(3)],1)
for g in HO[0]:
    a_=(sm((1.25-E_((g[0],g[1]+3,g[2]*1.35,g[3]*2.6,g[4]),1,1))/.45)*k)[:,None];col=col*(1-a_)+bs_*.93*a_
for g in HO[0]:
    a_=(sm((1.35-E_(g,1,1))/.8)*k*.80)[:,None];col=col*(1-a_)+np.array([92,40,24.])*a_
im[I[:,0],I[:,1]]=col
Image.fromarray(im.clip(0,255).astype(np.uint8)).save('map/ing_a2.png');Image.fromarray(rr).convert(md).resize(ro_.size if ro_.size[0]>=1024 else (1024,1024),1).save('../new_ing/site/r.png')
