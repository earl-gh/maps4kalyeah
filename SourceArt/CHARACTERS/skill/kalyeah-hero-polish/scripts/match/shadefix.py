"""Narda: the last paint of the face from the sheet. python3 npaint.py start|more
start: new eyes, shades from the difference of sheet and model. more: once again with what is still missing"""
import json,base64,sys,os,types,numpy as np
mode=sys.argv[1];sys.argv=['x','nar'];src=open('map.py').read();exec(src[:src.index("A,ra=parts(ref,1)")]);sys.path.insert(0,'../face')
import importlib.util as iu
fs=open('../face/facepaint.py').read();ns=dict(np=np,Image=Image,ImageDraw=ImageDraw,nd=nd);exec(fs[fs.index("def raster("):fs.index("def field(")],ns)
J=json.load(open('../new_nrd/site/narda.json'));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);h=types.SimpleNamespace(uv=dec(J['uv'],np.float32).reshape(-1,2),T=dec(J['T'],np.uint16).reshape(-1,3).astype(int),part=np.array(J['part']));v=dec(J['v'],np.float32).reshape(-1,3).astype(float);sr=dec(J['src'],np.int32);R=2048
I,TV,w=ns['raster'](h,['head'],R);at=lambda A:(A[TV]*(w[...,None] if A.ndim>1 else w)).sum(1);V=at(v);p=Cam(L).pj(V);sm=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1));C0=np.asarray(Image.open('map/nar_a0.png').convert('RGB')).astype(float);C=C0[I[:,0],I[:,1]].copy()
bl={q:np.isin(sr,J['eyes'][q]['i'])[TV].all(1) for q in'lr'};ball=bl['l']|bl['r']
# eyes: iris a little larger and lower, the shine where the sheet has it
for q,s in(('l',1),('r',-1)):
    e=np.where(bl[q])[0];c0=np.array(J['eyes'][q]['c']);r=V[e]-c0;r/=np.linalg.norm(r,axis=1)[:,None];X=r[:,0]*2.95-(.02 if s>0 else 0);Zb=r[:,2]*2.95;Z=Zb+.10;ro=np.where(r[:,1]<0,np.hypot(X,Z),9);an=np.arctan2(Z,X);IR=1.155
    ec=np.array([226,208,196.])*(1-.42*sm((Zb-.05)/.9)-.25*sm((ro-1.5)/1.1))[:,None]*np.array([1,.975,.965]);g=np.clip((Z+IR)/(2*IR),0,1)[:,None];fib=.5+.5*np.sin(an*23+2.1*np.sin(an*7));ic=np.array([116,80,56.])*(1-g)+np.array([56,38,32.])*g;ic*=(.94+.10*fib*np.clip(ro/IR,0,1))[:,None];ic*=1-.40*sm((ro-.91)/.22)[:,None];ic+=(np.array([38,25,22.])-ic)*(.92*sm((.62-ro)/.20))[:,None];k=sm((IR-ro)/.07)[:,None];ec=ec*(1-k)+ic*k
    for hx,hz,ax,az,a in(((.355,.155,.205,.165,.96) if s>0 else (.335,.045,.205,.150,.96)),(-.30,-.40,.09,.09,.18)):
        k=sm((1-np.hypot((X+(.02 if s>0 else 0)-hx)/ax,(Zb-hz)/az))/.38)[:,None]*a;ec=ec*(1-k)+np.array([250,244,238.])*k
    C[e]=ec
# shades: relative light of the sheet over that of the model, only in the zones of the red and blue marks
def rel(f,S):
    a=np.asarray(Image.open(f).convert('RGB')).astype(float);a=nd.gaussian_filter(a,(1.8,1.8,0));lum=a@[.3,.6,.1];jw=poly(np.r_[c_(L['JAW'],200),[[L['JAW'][-1][0],150],[L['JAW'][0][0],150]]]);sk=grow(jw,-45)&~((np.abs(X_-mx)<130)&(Y>NY[0])&(Y<NY[1]+25))&~grow(MO,22)
    for q in'lr':sk&=~grow(EY[q],22)&~grow(BR[q],12)
    sk&=lum>np.median(lum[sk])*.72;w_=nd.gaussian_filter(sk*1.,50);return lum/np.maximum(nd.gaussian_filter(lum*sk,50)/np.maximum(w_,1e-4),1)
X_=np.mgrid[0:1080,0:1440][1];Y=np.mgrid[0:1080,0:1440][0];G=nd.gaussian_filter
rs_,rm=rel(ref,1),rel('map/nar_b.png',0);cor=np.load('map/ncorr.npy') if mode=='more' else np.ones((1080,1440));lip=grow(MO,3)
def smooth(r,S):      # broad light without the lips, so no lip color runs into the skin
    k=(~lip)*1.;return G(r*k,S)/np.maximum(G(k,S),1e-3)
zn=np.zeros((1080,1440));zn=np.maximum(zn,(np.hypot((X_-718)/92,(Y-630)/40)<1)*1.);zn=np.maximum(zn,((np.hypot((X_-722)/135,(Y-826)/30)<1)&~lip)*1.);cor*=1+((smooth(rs_,5)/np.maximum(smooth(rm,5),.05)).clip(.7,1.03)**1.5-1)*G(zn,7)
zc=np.zeros((1080,1440))
for ex,ey in((553,709),(889,707)):zc=np.maximum(zc,(np.hypot(X_-ex,Y-ey)<24)*1.)
cor*=1+((G(rs_,2.5)/np.maximum(G(rm,2.5),.05)).clip(.7,1.06)**1.4-1)*G(zc,6);cor=G(cor,1.2).clip(.5,1.08);np.save('map/ncorr.npy',cor)
# brows: the same brow color to the edge of the sheet, round soft ends, the inner end thins out in single hairs
rng=np.random.default_rng(5)
for q,s in(('l',1),('r',-1)):
    m=nd.binary_opening(BR[q],nd.iterate_structure(nd.generate_binary_structure(2,1),3),iterations=4)|(BR[q]&((X_-722)*s>250));al=G(grow(m,1)*1.,1.8);ins=min((X_[BR[q]]-722)*s);u_=(X_-722)*s-ins;n_=G(rng.standard_normal((1080,1440)),(6,1.0));n_/=n_.std();ys=(Y+(.45*u_)).astype(int)%1080;hair_=n_[ys,X_];fade=sm((u_+2+11*hair_)/62);al=al*(.05+.95*fade)*(.90+.05*hair_).clip(.7,1);a_=nd.map_coordinates(al,[p[:,1],p[:,0]],order=1)*(~ball)*(V[:,1]<-4)
    lu=C@[.3,.6,.1];t=np.array([74,50,40.]);t=t*(1+.10*nd.map_coordinates(hair_,[p[:,1],p[:,0]],order=1).clip(-1.5,1.5))[:,None];k=(a_*sm((lu-62)/40)).clip(0,1)[:,None];C=C*(1-k)+t*k
nz=h.T;front=np.zeros((1080,1440))+1e3;xi,yi=p[:,0].round().astype(int),p[:,1].round().astype(int);ok=(xi>=0)&(xi<1440)&(yi>=0)&(yi<1080)&~ball;np.minimum.at(front,(yi[ok],xi[ok]),V[ok,1]);front=nd.minimum_filter(front,5);vis=np.zeros(len(V));vis[ok]=sm((front[yi[ok],xi[ok]]+.45-V[ok,1])/.25)
c=nd.map_coordinates(cor,[p[:,1],p[:,0]],order=1,mode='nearest');c=1+(c-1)*vis*(~ball)*(V[:,1]<-4);C*=np.stack([c**.72,c**1.08,c**1.2],1)
im=C0.copy();im[I[:,0],I[:,1]]=C.clip(0,255);m=np.zeros((R,R),bool);m[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~m,return_indices=True);oth=sorted(set(h.part.tolist())-{'head','prop','hair','band','glasses','lens','cord','stone','strap'});u=np.zeros((R,R),bool);A_,_,_=ns['raster'](h,oth,R);u[A_[:,0],A_[:,1]]=1;g=(d>0)&(d<5)&~u;im[g]=im[iy[g],ix[g]];Image.fromarray(im.clip(0,255).astype(np.uint8)).save('../new_nrd/site/a.png');print('shade',c.min().round(2),c.max().round(2),'eye dots',ball.sum())
