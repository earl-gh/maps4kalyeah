# heights of the cloth folds in cm: one set that is always there and eight that the motion switches on. Drawn on the resting body, so they run over the seams
from geo import *
from PIL import Image
from scipy import ndimage as nd
import os
R=2048;TX='/opt/kalyeah-hero-study/narda/tex/';Z=np.load('ras.npz');B=np.load('base.npz');PTz=np.load('pt.npz');nm=[str(x) for x in B['parts']];H=dict(zip([str(x) for x in B['names']],B['H']));I=Z['I'].astype(int);P=Z['part'];V=Z['pos'].astype(float);nr=Z['nr'].astype(float);n=len(P)
is_=lambda *a:np.isin(P,[nm.index(x) for x in a]);rng=np.random.default_rng(3)
def fold(p,a,b,w,amp,bow=0.,per=None):
    # one ridge with a valley beside it, thin at both ends, strongest at a third
    a,b=np.array(a,float),np.array(b,float);q=p-a
    if per:q[:,0]=(q[:,0]+per/2)%per-per/2
    d=b-a;L=np.linalg.norm(d);d/=L;t=q@d/L;s=q@np.array([-d[1],d[0]])-bow*4*t*(1-t);k=np.exp(-(s/w)**2)-.55*np.exp(-((s-1.55*w)/(.8*w))**2)-.25*np.exp(-((s+1.6*w)/(.9*w))**2);return amp*k*sm(t/.22)*sm((1-t)/.45)
# cotton jersey is about a millimetre thick: a fold is 4 to 7 cm wide and there are few of them. Many narrow lines look like silk
fold0=fold;SOFT=2.9
def fold(p,a,b,w,amp,bow=0.,per=None):return fold0(p,a,b,w*SOFT,amp*(1.25 if SOFT>1 else 1),bow,per)
W=np.zeros((n,9))     # 0 always, 1 to 8 the moving sets
m=np.where(is_('shirt'))[0];v=V[m];sl=np.maximum(np.abs(v[:,0])-13.0-3.2*sm((101-v[:,2])/6),0)*sm((v[:,2]-90)/3);body=1-sm(sl/3.2);arm=1-body;ph=np.arctan2(v[:,0],-(v[:,1]-.8));PER=2*np.pi*14;p=np.c_[ph*14,v[:,2]];acc=np.zeros((len(m),9))
z0=v[:,2].min();print('shirt from',z0.round(1),'to',v[:,2].max().round(1))
for r,z in enumerate(np.r_[z0+8,z0+15.5]):        # belly
    for j in range(2):
        c=(-1)**(r+j)*rng.uniform(3.,11.);l=rng.uniform(3.5,7.5);t_=rng.uniform(.4,2.6)*np.sign(c);acc[:,1]+=fold(p,(c-l,z-t_),(c+l,z+t_),rng.uniform(.7,1.2),rng.uniform(.16,.36),-.7,PER)
        c=44+(-1)**(r+j)*rng.uniform(1.5,6.5);acc[:,2]+=fold(p,(c-l,z+.9),(c+l,z+rng.uniform(.2,1.6)),rng.uniform(.55,.8),rng.uniform(.34,.5),-.9,PER)
for r,s0 in enumerate(np.arange(-44,44,22)+rng.uniform(-3,3,4)):              # twist: slanted lines all round
    for j in range(1):
        z=z0+11+j*10.5+rng.uniform(-3,3);l=rng.uniform(5,11);k=rng.uniform(.45,1.05);w,a=rng.uniform(.75,1.5),rng.uniform(.30,.60);c=s0+rng.uniform(-4.2,4.2)+j*3.5;a*=rng.choice([.25,.7,1.,1.15]);l*=rng.uniform(.75,1.25)
        acc[:,3]+=fold(p,(c-l*.8,z-l*k),(c+l*.8,z+l*k),w,a,.5,PER);acc[:,4]+=fold(p,(-(c-l*.8),z-l*k),(-(c+l*.8),z+l*k),w,a,-.5,PER)
for S,ch in((1,5),(-1,6)):                                  # pull from the arm pit over chest and back
    for s0,dirs in((17.5,(232,247)),(26.5,(26,-6,-38))):
        for a in dirs:
            a=np.radians(a+rng.uniform(-5,5));l=rng.uniform(11,16);h0=101.5+rng.uniform(-2.2,1.2);acc[:,ch]+=fold(p,(S*(s0+np.cos(a)*1.),h0+np.sin(a)*1.),(S*(s0+np.cos(a)*l),h0+np.sin(a)*l),rng.uniform(.75,1.05),rng.uniform(.14,.26),rng.uniform(-.7,.9)*S,PER)
for i in range(8):                                         # hem ripples, always there
    s0=-44+i*88/8+rng.uniform(-1.6,1.6);l=rng.uniform(7,12);acc[:,0]+=fold(p,(s0+rng.uniform(-2.,2.),z0+l),(s0,z0-3.5),rng.uniform(.8,1.2),rng.uniform(.16,.28),.5,PER)
acc[:,0]+=.42*(acc[:,5]+acc[:,6])+.22*acc[:,1]+.2*acc[:,2];acc*=body[:,None]
bk=sm((np.abs(ph)-1.25)/.55);acc[:,0]*=1-bk;acc[:,1:]*=(1-.94*bk)[:,None]      # the back is plain cloth: no line is drawn there
sa=np.zeros((len(m),9))
for S,ch,q in((1,5,'l'),(-1,6,'r')):                        # sleeves: rings that crowd under the shoulder, slanted
    A,E=H['upperarm_'+q],H['lowerarm_'+q];d=nz(E-A);u=(v-A)@d;f=nz(np.array([0,-1.,0])-d*(-d[1]));g=np.cross(d,f);ps=np.arctan2((v-A)@g,(v-A)@f);p2=np.c_[ps*5.4,u];per=2*np.pi*5.4;on=v[:,0]*S>8
    for i,u0 in enumerate((3.4,8.2)):
        c=rng.uniform(-17,17);l=rng.uniform(5,8);x=fold(p2,(c-l,u0-1.3),(c+l,u0+1.3),.55,rng.uniform(.18,.26),.4,per);x+=fold(p2,(c+15-l,u0+1.9),(c+15+l,u0-.4),.55,rng.uniform(.16,.24),-.4,per);sa[:,ch]+=x*on
    sa[:,0]+=.55*sa[:,ch]
acc+=sa*arm[:,None];ed=sm((v[:,2]-z0-.2)/1.8);acc*=(ed*.8+.2)[:,None];col=1-sm((v[:,2]-113.5)/3.);acc*=col[:,None];W[m]=acc
# thick hems: a rolled edge and one stitched line on body and sleeves
for S,q in((1,'l'),(-1,'r')):
    A,E=H['upperarm_'+q],H['lowerarm_'+q];u=(v-A)@nz(E-A);on=(v[:,0]*S>8)&(arm>.6)&(u>4)
    if on.any():ue=np.percentile(u[on],99.5);W[m[on],0]+=(-.13*np.exp(-((u-ue+2.0)/.16)**2)+.07*sm((u-ue+2.0)/.35))[on]
on=body>.6;gr=np.linspace(-np.pi,np.pi,49);gz=np.array([np.percentile(v[on&(np.abs((ph-g+np.pi)%(2*np.pi)-np.pi)<.16),2],.5) for g in gr]);gz=np.convolve(np.r_[gz[-4:-1],gz,gz[1:4]],np.ones(7)/7,'valid');lz=np.interp(ph,gr,gz)
W[m[on],0]+=(-.13*np.exp(-((v[:,2]-lz-2.0)/.16)**2)+.07*sm((lz+2.0-v[:,2])/.35))[on]
SOFT=1.
# skirt
m=np.where(is_('skirt'))[0];v=V[m];ph=np.arctan2(v[:,0]-.3,-(v[:,1]+1.5));zt=v[:,2].max();zb=v[:,2].min();acc=np.zeros((len(m),9));print('skirt from',zb.round(1),'to',zt.round(1));K=15;t=(zt-2.6-v[:,2])/(zt-zb)
rd=np.hypot(v[:,0]-.3,v[:,1]+1.5)
for i in range(K):
    a0=-np.pi+(i+.5+rng.uniform(-.25,.25))*2*np.pi/K;le=rng.uniform(.35,.95);am=rng.uniform(.3,.52);w0=rng.uniform(1.0,1.5);d=(ph-a0-.10*t*rng.uniform(-1,1)+np.pi)%(2*np.pi)-np.pi;s=d*rd;w=w0*(1+1.5*np.clip(t,0,1));acc[:,7]+=am*(np.exp(-(s/w)**2)-.5*np.exp(-((s-1.6*w)/(.9*w))**2)-.2*np.exp(-((s+1.6*w)/(.9*w))**2))*sm(t/.05)*sm((le-t)/.4)
p=np.c_[ph*16,v[:,2]];per=2*np.pi*16
for S in(1,-1):
    for a,l in((112,22),(66,23),(205,17),(-40,17)):
        a=np.radians(a+rng.uniform(-4,4));acc[:,8]+=fold(p,(S*(8.5+np.cos(a)*2.5),49+np.sin(a)*2.5),(S*(8.5+np.cos(a)*l),49+np.sin(a)*l),rng.uniform(2.0,2.9),rng.uniform(.28,.40),.8*S,per)
acc[:,0]=.45*acc[:,7];W[m]=acc
W=np.clip(W,-.6,.6);np.savez('wr.npz',W=W.astype(np.float32))
def put(v,fill,dil=9):
    ch=v.shape[1];o=np.full((R,R,ch),fill,np.float32);o[I[:,0],I[:,1]]=v;return np.where(MK[...,None],o[IY,IX],fill)
k=np.zeros((R,R),bool);k[I[:,0],I[:,1]]=1;d,(IY,IX)=nd.distance_transform_edt(~k,return_indices=True);MK=d<9
im=put(W[:,1:],0.)
im=nd.gaussian_filter(im,(1.0,1.0,0));enc=lambda a:np.clip(127.5+a/.6*127.5,0,255).round().astype(np.uint8);half=lambda a:a.reshape(1024,2,1024,2,-1).mean((1,3))
e=enc(half(im))
# four maps of three channels are safe everywhere (an alpha channel would darken colours on load): sets 1-3, 4-6, 7-8
for i,c in enumerate(((0,1,2),(3,4,5),(6,7,7))):
    q_=e[...,list(c)].copy()
    if i==2:q_[...,2]=127      # this layer belongs to crunch.py: run it now, a bake empties it
    Image.fromarray(q_).save(f'w{i}.png')
# normal map: folds that are always there, small things, and what the old map knew of hair, skirt and face
hb=put((W[:,0]+PTz['hh'])[:,None],0.)[...,0]+np.load('box.npz')['hx'];hb=nd.gaussian_filter(hb,.6);gy,gx=np.gradient(hb);gy=-gy
T=Z['T'];TU=Z['TU'];Vv=np.load('lod0.npz')['V'];tr=Z['t']
def tb(P3,U):
    e1,e2=P3[:,1]-P3[:,0],P3[:,2]-P3[:,0];a,b=U[:,1]-U[:,0],U[:,2]-U[:,0];D=a[:,0]*b[:,1]-a[:,1]*b[:,0];D=np.where(np.abs(D)<1e-14,1e-14,D)[:,None];return (e1*b[:,1:2]-e2*a[:,1:2])/D,(e2*a[:,0:1]-e1*b[:,0:1])/D
t_,b_=tb(Vv[T],TU);cu=np.linalg.norm(t_,axis=1)/R;cv=np.linalg.norm(b_,axis=1)/R;Th=nz(t_)[tr];Bh=nz(b_)[tr]
nx=np.zeros((R,R));ny=np.zeros((R,R));sc=np.ones((R,R,2))*.11;sc[I[:,0],I[:,1],0]=np.clip(cu[tr],.02,1);sc[I[:,0],I[:,1],1]=np.clip(cv[tr],.02,1);nx=-gx/sc[...,0];ny=-gy/sc[...,1]
C=np.load('/opt/kalyeah-hero-study/narda/work/clips0.npz');uv=np.zeros((n,2));tt=np.zeros(n,int)
for q in range(4):z=np.load(f'near{q}.npz');uv[q::4]=z['uv'];tt[q::4]=z['tt']
keep=np.isfinite(uv[:,0])&~is_('shirt','band','hair')&~(is_('head')&(np.abs(V[:,0])<9.4)&~((np.abs(V[:,0])<3.6)&(V[:,2]>122.8)&(V[:,2]<127)&(V[:,1]<-8)))&~(is_('leg')&(V[:,2]>25))&~(is_('head')&((V[:,2]<118.8)|((V[:,1]<-9)&(np.abs(V[:,0])<4.8)&(V[:,2]>126.7)&(V[:,2]<130.2))|((V[:,1]<-9)&(np.abs(V[:,0])>2.5)&(np.abs(V[:,0])<4.8)&(V[:,2]>124.4)&(V[:,2]<127))|((np.hypot((np.abs(V[:,0])-4.25)*.8,V[:,2]-133)<4.2)&(V[:,1]<-6))|((V[:,1]>1)&(V[:,2]<127))))
S=lambda f:(lambda a,x,y:np.stack([nd.map_coordinates(a[...,c],[y*a.shape[0]/R,x*a.shape[0]/R],order=1,mode='nearest') for c in range(a.shape[2])],1))(np.asarray(Image.open(TX+f)).astype(np.float32).reshape(*Image.open(TX+f).size[::-1],-1),uv[keep,0]*R-.5,(1-uv[keep,1])*R-.5)
o=S('T_C01_Narda_Normal.png')[:,:3]/127.5-1;print('old bump strength',np.abs(o[:,:2]).mean().round(3));to,bo=tb((C['co']*149.68)[C['tri'].astype(int)],C['triuv']);dv=nz(to)[tt[keep]]*o[:,:1]+nz(bo)[tt[keep]]*o[:,1:2];dv/=np.maximum(o[:,2:3],.3)
ii=I[keep];nx[ii[:,0],ii[:,1]]+=(dv*Th[keep]).sum(1);ny[ii[:,0],ii[:,1]]+=(dv*Bh[keep]).sum(1)
nx,ny=np.clip(nx,-1.6,1.6),np.clip(ny,-1.6,1.6);N=np.stack([nx,ny,np.ones_like(nx)],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);N=np.where(MK[IY*0+np.arange(R)[:,None],np.arange(R)][...,None],N[IY,IX],[0,0,1]);bx=np.load('box.npz')['hx']!=0;N[bx]=np.stack([nx,ny,np.ones_like(nx)],-1)[bx];N/=np.linalg.norm(N,axis=-1,keepdims=True)
Image.fromarray(((N+1)*127.5).round().astype(np.uint8)).save('nrm.png')
# a soft dark in the valleys of the cloth that is always folded, and the shade map
cav=np.zeros(n);c=is_('shirt','skirt');cav[c]=np.clip(-W[c,0]/.35,0,1)
ao=np.ones(n);q=S('T_C01_Narda_AO.png')[:,0]/255;ao[keep]=q;ao=np.where(is_('hair','skirt','strap','head','leg'),ao,1)*(1-.35*cav);aoi=put(ao[:,None],1.)[...,0]
A=np.asarray(Image.open('alb0.png')).astype(float)*(1-.16*put(cav[:,None],0.));Image.fromarray(A.clip(0,255).astype(np.uint8)).save('alb.png')
Image.fromarray((aoi.clip(0,1)*255).astype(np.uint8)).resize((1024,1024),Image.BOX).save('ao.png')
ms=np.zeros((n,2));ms[:,1]=.22;ms[is_('head','arm_l','arm_r'),1]=.38;ms[is_('leg'),1]=np.where(V[is_('leg'),2]>42.6,.12,.36);ms[is_('shirt','band'),1]=.04;ms[is_('skirt'),1]=.14;ms[is_('hair'),1]=.42;M=put(ms,0.)
LB=np.load('lod0.npz')
def box(k,a,b):
    x0,y0,x1,y1=LB['box_'+k];M[int((1-y1)*R):int(np.ceil((1-y0)*R)),int(x0*R):int(np.ceil(x1*R))]=[a,b]
box('cord',0,.15);box('stone',0,.45);box('glasses',.9,.78);r=half(M);Image.fromarray(np.dstack([r[...,0]]*3+[r[...,1]]).__mul__(255).clip(0,255).astype(np.uint8)).save('ms.png');ry=put(PTz['ro'][:,None].astype(float),.8)[...,0].clip(0,1);LB_=lambda k:(slice(int((1-LB['box_'+k][3])*R),int((1-LB['box_'+k][1])*R)+1),slice(int(LB['box_'+k][0]*R),int(LB['box_'+k][2]*R)+1));ry[LB_('cord')]=.85;ry[LB_('stone')]=.45;Image.fromarray((ry*255).astype(np.uint8)).resize((1024,1024),Image.BOX).save('ro.png');print('maps written')
