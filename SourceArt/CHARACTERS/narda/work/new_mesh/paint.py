# colours, bumps, shade and shine of the new sheet. Old paint only where it is good
import json
from geo import *
from PIL import Image
from scipy import ndimage as nd
R=2048;TX='../../tex/';Z=np.load('ras.npz');B=np.load('base.npz');nm=[str(x) for x in B['parts']];H=dict(zip([str(x) for x in B['names']],B['H']));I=Z['I'].astype(int);P=Z['part'];pos=Z['pos'].astype(float);op=Z['op'].astype(float);nr=Z['nr'].astype(float);n=len(P);HD=np.load('hand.npz')
uv=np.zeros((n,2));tt=np.zeros(n,int)
for k in range(4):z=np.load(f'near{k}.npz');uv[k::4]=z['uv'];tt[k::4]=z['tt']
is_=lambda *a:np.isin(P,[nm.index(x) for x in a]);has=np.isfinite(uv[:,0])
def samp(f,ch=3):
    im=np.asarray(Image.open(f).convert('RGB' if ch==3 else 'RGBA' if ch==4 else 'L')).astype(np.float32);S=im.shape[0];im=im.reshape(S,S,-1);o=np.zeros((n,im.shape[2]));x=uv[has,0]*S-.5;y=(1-uv[has,1])*S-.5
    for c in range(im.shape[2]):o[has,c]=nd.map_coordinates(im[...,c],[y,x],order=1,mode='nearest')
    return o
A=samp('../ready/site/a_old.png');rng=np.random.default_rng(7);noi=lambda s,q:(lambda a:(a-a.mean())/a.std())(sum(np.sin(q@(rng.normal(size=3)/s)+rng.uniform(0,6.3)) for _ in range(9)))
mx=A.max(1);mn=A.min(1);lum=A.mean(1);skinny=(A[:,0]-A[:,2]>45)&(lum>105);V=pos
# skin tone from her own paint
cal=is_('leg')&(V[:,2]>12)&(V[:,2]<26)&skinny;SK=np.median(A[cal],0);fa=is_('head')&(V[:,1]<-8)&(V[:,2]>122)&(V[:,2]<130)&skinny;FS=np.median(A[fa],0);nk=is_('head')&(V[:,2]>117.5)&(V[:,2]<121)&(V[:,1]<0)&skinny;NS=np.median(A[nk],0);print('skin leg',SK.round(),'face',FS.round(),'neck',NS.round())
C=A.copy();SK=(SK+FS)/2 if np.abs(SK-FS).max()<40 else SK
skin=lambda q,b=SK:b*(1+.018*noi(5,q)+.010*noi(1.1,q))[:,None]
# legs: black shorts to just above the knee, skin under them
m=is_('leg');z=V[m,2];s=skin(V[m]);knee=np.minimum.reduce([np.linalg.norm(V[m]-(H['calf_'+q]+[0,-4.5,0]),axis=1) for q in'lr']);s*=1-.07*sm((4.2-knee)/3)[:,None]*np.array([.4,1,1]);k=sm((z-25.0)/3.0)[:,None]*1.;c=C[m]*(1-k)+s*k
HEM=42.6;bl=np.array([25,25,28.])*(1+.05*noi(.35,V[m]))[:,None];st=np.exp(-((z-HEM-1.5)/.10)**2)*.55+np.exp(-((z-HEM)/.16)**2)*-.4;bl=bl*(1+st)[:,None];k=sm((z-HEM+.12)/.24)[:,None];sh_=1-.35*sm((z-HEM+1.6)/1.6)[:,None]*(1-k);C[m]=c*sh_*(1-k)+bl*k
# head: the neck loses the painted collar and cords, the back of the neck its cracks
m=is_('head');q=V[m];o_=op[m];nz_=((q[:,2]<118.3)|((q[:,1]>1.5)&(q[:,2]<127)&(np.abs(q[:,0])<8.0)));k=sm((118.6-q[:,2])/1.6);k=np.maximum(k,sm((q[:,1]-1.0)/1.5)*sm((127.5-q[:,2])/1.5)*(np.abs(q[:,0])<8.2));C[m]=C[m]*(1-k[:,None])+skin(q,NS)*k[:,None]
# paint of the old glasses round the eyes: the skin of the cheek and the lid comes back
m=is_('head');ey=np.zeros(n);ein=np.zeros(n,bool)
for sx in(1,-1):
    dx,dz=np.abs(V[:,0]-.0*sx-sx*4.25),V[:,2]-133.0;ey=np.maximum(ey,sm((4.9-np.hypot(dx*.85,dz))/1.2));ein|=((dx/2.35)**2+(dz/1.35)**2<1)
fr_=m&(V[:,1]<-6);bad=fr_&(ey>0)&(V[:,2]<135.1)&~ein&((A[:,0]-A[:,2])<88)&(lum>118);good=fr_&~ein&((A[:,0]-A[:,2])>=90)&(lum>140)&(V[:,2]>125)&(V[:,2]<137);g=np.where(good)[0];g=g[rng.permutation(len(g))[:20000]];bi=np.where(bad)[0];d,j=cKDTree(V[g]).query(V[bi],k=160);w=1/(d+.5)**2;C[bi]=(C[g][j]*w[...,None]).sum(1)/w.sum(1)[:,None];print('spots of old glasses healed',len(bi))
# soft edge of the healed spots
from collections import defaultdict
ne=np.where(fr_&(ey>0)&~ein&(lum>118)&(V[:,2]<135.1))[0];kd=cKDTree(V[ne]);_,j=kd.query(V[bi],k=24);C[bi]=C[bi]*.4+C[ne][j].mean(1)*.6
# hair and band: any pale or skin spot takes the colour of the hair beside it
def heal(m,bad,k=12):
    g=np.where(m&~bad)[0];b=np.where(m&bad)[0]
    if not len(b):return 0
    g=g[rng.permutation(len(g))[:60000]];d,j=cKDTree(V[g]).query(V[b],k=k);w=1/(d+.3)**2;C[b]=(C[g][j]*w[...,None]).sum(1)/w.sum(1)[:,None]*(1+.10*noi(.35,V[b]*[1,1,.12]))[:,None];return len(b)
m=is_('hair');bad=(lum>96)|(A[:,0]-A[:,2]>62);print('hair spots healed',heal(m,bad)/m.sum())
m=is_('band');bad=(mx-mn>26)|(lum<170);print('band spots healed',heal(m,bad)/m.sum())
# shirt: plain cloth
m=is_('shirt');C[m]=np.array([222,221,217.])*(1+.006*noi(6,V[m]))[:,None]
m=is_('sole_l','sole_r');C[m]=np.array([58,68,40.])*(1+.05*noi(1.2,V[m]))[:,None]*(1-.18*(nr[m,2]>.6))[:,None]
# height of small things in cm, plus and minus: weave, seams, nails, skin lines
hh=np.zeros(n)
m=is_('shirt');a=V[m];
for s in(1,-1):
    A0,E0=H['upperarm_'+'lr'[s<0]],H['lowerarm_'+'lr'[s<0]];d=nz(E0-A0);u=(a-A0)@d;L=np.linalg.norm(E0-A0);su=(a[:,0]*s>13.5)
    print('sleeve end at',u[su].max().round(1),'of',L.round(1));e=u[su].max();hx=np.where(su,-.05*np.exp(-((u-(e-1.7))/.13)**2),0);t=hh[m];t+=hx;hh[m]=t
lo=a[:,2].min();t=hh[m];t+=-.05*np.exp(-((a[:,2]-lo-2.0)/.13)**2)*(np.abs(a[:,0])<15);
# collar rib
rn=np.hypot(a[:,0]/1.0,(a[:,1]+.8)/1.12);hh[m]=t
# arms -------------------------------------------------------------
for q in'lr':
    m=np.where(is_('arm_'+q))[0];v=V[m];nn=nr[m];Q='_'+q;c=skin(v);up=HD['up'+q];HN=H['hand'+Q];g=nz(H['middle_01'+Q]-HN);kd=nz(H['pinky_01'+Q]-H['index_01'+Q]);palm=sm((-(nn@up)-.1)/.5)*sm(((v-HN)@g+.3)/1.2)
    c=c*(1-palm[:,None])+(c*np.array([1.05,1.03,1.04]))*palm[:,None];red=np.zeros(len(m));hgt=np.zeros(len(m))
    # elbow: darker skin and folds at the point
    e=H['lowerarm'+Q];fa=nz(HN-e);ua=nz(e-H['upperarm'+Q]);bk=nz(ua-fa);el=np.linalg.norm(v-(e+bk*4),axis=1);red+=.45*sm((4-el)/3);hgt+=0
    # inner fold of the elbow and of the wrist
    ii=np.linalg.norm(v-(e-bk*4),axis=1);hgt-=.06*np.exp(-(((v-e)@nz(fa+ua))/.14)**2)*sm((3.6-ii)/2.);w_=(v-HN)@nz(fa+g)
    hgt-=.045*(np.exp(-((w_+.1)/.10)**2)+.7*np.exp(-((w_+.75)/.09)**2))*sm((-(nn@up)-.2)/.3)
    # palm lines
    X=(v-H['index_01'+Q])@kd/np.linalg.norm(H['pinky_01'+Q]-H['index_01'+Q]);Y=(v-HN)@g/np.linalg.norm(H['middle_01'+Q]-HN)
    for cur in(lambda x:.80-.10*x+.10*(x-.5)**2,lambda x:.72-.42*x+.05*np.sin(3*x),lambda x:.80-1.25*np.clip(x,0,.55)**.8*1.):hgt-=.05*np.exp(-((Y-cur(X))/.02)**2)*palm*((X>-.1)&(X<1.05)&(Y<.98))
    for f in('thumb','index','middle','ring','pinky'):
        J=[H[f'{f}_0{i}{Q}'] for i in(1,2,3)];D=[nz(J[1]-J[0]),nz(J[2]-J[1])];d3=D[1];w=np.array([B['ww'][:,0]]) if 0 else None
        # pixels of this finger: nearest chain
        def dist(J):
            best=np.full(len(v),1e9)
            for a_,b_ in((J[0],J[1]),(J[1],J[2]),(J[2],J[2]+d3*2.2)):t=np.clip((v-a_)@(b_-a_)/((b_-a_)@(b_-a_)),0,1);best=np.minimum(best,np.linalg.norm(v-a_-np.outer(t,b_-a_),axis=1))
            return best
        dd=dist(J)
        for o in('thumb','index','middle','ring','pinky'):
            if o!=f:
                Jo=[H[f'{o}_0{i}{Q}'] for i in(1,2,3)];dd=np.where(dist(Jo)<dd-1e-9,9,dd)
        fg=dd<1.25;u0=up if f!='thumb' else nz(up*.55-kd*.85);dor=nz(u0-d3*(u0@d3));sd_=np.cross(d3,dor);x=(v-J[2])@d3;y=(v-J[2])@sd_;e_=x[fg&(x>0)].max() if (fg&(x>0)).any() else 2
        for j,(p_,dj) in enumerate(((J[1],nz(D[0]+D[1])),(J[2],d3))):
            a_=(v-p_)@dj;top=sm((nn@dor-.1)/.5)*fg;bot=sm((-(nn@dor)-.1)/.5)*fg;red+=.55*np.exp(-(a_/.5)**2)*top;hgt+=-.022*np.cos(a_*2*np.pi/.26)*np.exp(-(a_/.33)**2)*top;hgt-=.045*np.exp(-(a_/.07)**2)*bot
        a_=(v-J[0])@D[0];red+=.4*np.exp(-(a_/.8)**2)*sm((nn@up-.2)/.5)*(dd<1.6)*(f!='thumb')
        red+=.5*sm((x/e_-.45)/.5)*fg*(1-0.)
        # the nail: a rounded plate with a pale half moon and a pale free edge
        hw_=.40 if f=='thumb' else .31 if f!='pinky' else .26;x0,x1=e_*.42,e_*.93;xc,hl=(x0+x1)/2,(x1-x0)/2;rr=(np.abs(y/hw_)**2.6+np.abs((x-xc)/hl)**2.6);na=sm((1.12-rr)/.22)*(nn@dor>.12)*fg;ri=np.exp(-((rr-1.1)/.22)**2)*(nn@dor>.12)*fg
        nail=np.array([228,170,146.])*(1+.0*x)[:,None];moon=sm((x0+.13-x)/.1)[:,None];fre=sm((x-(x1-.09))/.05)[:,None];nail=nail*(1-moon*.5)+np.array([236,196,176.])*moon*.5;nail=nail*(1-fre)+np.array([238,208,190.])*fre;c=c*(1-na[:,None])+nail*na[:,None];red*=1-na;hgt+=.035*na-.05*ri*(1-na*.5);c*=(1-.16*ri*(1-na))[:,None]
    c*=1-np.clip(red,0,1)[:,None]*np.array([.03,.12,.12]);C[m]=c;hh[m]=hgt
np.savez('pt.npz',C=C.astype(np.float32),hh=hh.astype(np.float32))
def put(v,ch,fill):
    o=np.zeros((R,R,ch),np.float32);o[I[:,0],I[:,1]]=v.reshape(n,-1);k=np.zeros((R,R),bool);k[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~k,return_indices=True);o=np.where((d<9)[...,None],o[iy,ix],np.array(fill,float));return o
im=put(C,3,(150,140,120))
def box(x0,y0,x1,y1):
    X0,X1=int(x0*R),int(np.ceil(x1*R));Y0,Y1=int((1-y1)*R),int(np.ceil((1-y0)*R));Y,X=np.mgrid[Y0:Y1,X0:X1];return (slice(Y0,Y1),slice(X0,X1)),((X+.5)/R-x0)/(x1-x0),(1-(Y+.5)/R-y0)/(y1-y0)
hx=np.zeros((R,R),np.float32)
# cord: two strands of abaca twisted together
s_,u,w=box(0,.94,.13,1);ph=(u*3+w/.8*2)%1;st=np.abs(np.sin(np.pi*ph));fb=np.sin((u*3-w*1.2)*2*np.pi*4+3*st)*.5+.5;c=np.array([176,137,86.])*(.52+.42*st+.13*fb*st)[...,None];im[s_]=c;hx[s_]=.10*st+.015*fb
# stone: gray river pebble
s_,u,w=box(.13,.93,.20,1);g=nd.gaussian_filter(rng.random(u.shape),1.0);g2=nd.gaussian_filter(rng.random(u.shape),9);g=(g-g.mean())/g.std();g2=(g2-g2.mean())/g2.std();vein=np.exp(-((u-.3-.5*w+.05*np.sin(9*w))/.022)**2);c=np.array([112,120,126.])*(1+.07*g+.09*g2)[...,None];im[s_]=c*(1-vein[...,None]*.45)+np.array([205,206,200])*vein[...,None]*.45;hx[s_]=.01*g
s_,u,w=box(.20,.93,.31,1);im[s_]=np.array([196,201,208.])
im=im.clip(0,255);Image.fromarray(im.astype(np.uint8)).save('alb0.png')
np.savez('box.npz',hx=hx);print('done')
