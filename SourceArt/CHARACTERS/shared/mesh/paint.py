# colours, bumps, shade and shine of the new sheet. Old paint only where it is good
import json
from geo import *
from PIL import Image
from scipy import ndimage as nd
R=2048;TX='/opt/kalyeah-hero-study/narda/tex/';Z=np.load('ras.npz');B=np.load('base.npz');nm=[str(x) for x in B['parts']];H=dict(zip([str(x) for x in B['names']],B['H']));I=Z['I'].astype(int);P=Z['part'];pos=Z['pos'].astype(float);op=Z['op'].astype(float);nr=Z['nr'].astype(float);n=len(P);HD=np.load('hand.npz')
uv=np.zeros((n,2));tt=np.zeros(n,int)
for k in range(4):z=np.load(f'near{k}.npz');uv[k::4]=z['uv'];tt[k::4]=z['tt']
is_=lambda *a:np.isin(P,[nm.index(x) for x in a]);has=np.isfinite(uv[:,0])
def samp(f,ch=3):
    im=np.asarray(Image.open(f).convert('RGB' if ch==3 else 'RGBA' if ch==4 else 'L')).astype(np.float32);S=im.shape[0];im=im.reshape(S,S,-1);o=np.zeros((n,im.shape[2]));x=uv[has,0]*S-.5;y=(1-uv[has,1])*S-.5
    for c in range(im.shape[2]):o[has,c]=nd.map_coordinates(im[...,c],[y,x],order=1,mode='nearest')
    return o
A=samp('../nrd/site/a_old.png');rng=np.random.default_rng(7);noi=lambda s,q:(lambda a:(a-a.mean())/a.std())(sum(np.sin(q@(rng.normal(size=3)/s)+rng.uniform(0,6.3)) for _ in range(9)))
mx=A.max(1);mn=A.min(1);lum=A.mean(1);skinny=(A[:,0]-A[:,2]>45)&(lum>105);V=pos
# skin tone from her own paint
cal=is_('leg')&(V[:,2]>12)&(V[:,2]<26)&skinny;SK=np.median(A[cal],0);fa=is_('head')&(V[:,1]<-8)&(V[:,2]>122)&(V[:,2]<130)&skinny;FS=np.median(A[fa],0);nk=is_('head')&(V[:,2]>117.5)&(V[:,2]<121)&(V[:,1]<0)&skinny;NS=np.median(A[nk],0);print('skin leg',SK.round(),'face',FS.round(),'neck',NS.round())
C=A.copy();SK=(SK+FS)/2 if np.abs(SK-FS).max()<40 else SK
skin=lambda q,b=SK:b*(1+.018*noi(5,q)+.010*noi(1.1,q))[:,None]
# legs: black shorts to just above the knee, skin under them
m=is_('leg');z=V[m,2];s=skin(V[m]);knee=np.minimum.reduce([np.linalg.norm(V[m]-(H['calf_'+q]+[0,-4.5,0]),axis=1) for q in'lr']);s*=1-.07*sm((4.2-knee)/3)[:,None]*np.array([.4,1,1]);k=sm((z-25.0)/3.0)[:,None]*1.;c=C[m]*(1-k)+s*k
HEM=42.595;bl=np.array([25,25,28.])*(1+.05*noi(.35,V[m]))[:,None];st=np.exp(-((z-HEM-1.5)/.10)**2)*.55+np.exp(-((z-HEM)/.16)**2)*-.4;bl=bl*(1+st)[:,None];k=sm((z-HEM+.12)/.24)[:,None];sh_=1-.35*sm((z-HEM+1.6)/1.6)[:,None]*(1-k);C[m]=c*sh_*(1-k)+bl*k
# head: the neck loses the painted collar and cords, the back of the neck its cracks
m=is_('head');q=V[m];o_=op[m];nz_=((q[:,2]<118.3)|((q[:,1]>1.5)&(q[:,2]<127)&(np.abs(q[:,0])<8.0)));k=sm((118.6-q[:,2])/1.6);k=np.maximum(k,sm((q[:,1]-1.0)/1.5)*sm((127.5-q[:,2])/1.5)*(np.abs(q[:,0])<8.2));C[m]=C[m]*(1-k[:,None])+skin(q,NS)*k[:,None]
LB_=np.load('lod0.npz');qf=LB_['F'][:,3]>=0;FCp=np.r_[LB_['FC'],LB_['FC'][qf]][Z['t']]
m=np.where(is_('head')&(np.abs(V[:,0])<9.6))[0];q=V[m];k=np.maximum(sm((119.2+(q[:,1]+7)*.60-q[:,2])/2.2)*(np.abs(q[:,0])<7.9),(FCp[m]==5)*1.);k=np.maximum(k,sm((q[:,1]-1.5)/1.2)*sm((9.3-np.abs(q[:,0]))/.8));C[m]=C[m]*(1-k[:,None])+skin(q,NS)*k[:,None]
# dark scribbles behind the ears and at the corners of the mouth
def clean(bad,ok,k=150):
    g=np.where(ok&~bad)[0];g=g[rng.permutation(len(g))[:30000]];b=np.where(bad)[0]
    if len(b):d,j=cKDTree(V[g]).query(V[b],k=k);w=1/(d+.4)**2;C[b]=(C[g][j]*w[...,None]).sum(1)/w.sum(1)[:,None]
    return len(b)
hd_=is_('head');ear=hd_&(np.abs(V[:,0])>4.5)&(V[:,2]>117)&(V[:,2]<138)&(V[:,1]>-3.5);cl=C.mean(1);print('scribbles',clean(ear&((cl<122)|(C[:,0]-C[:,2]<58)),ear&(cl>130)))
fh=hd_&(V[:,2]>133.5)&(V[:,1]<1)&((V[:,2]>137.1)|(V[:,0]<-6.3)|(V[:,0]>6.9));lc=C.mean(1);print('forehead strokes',clean(fh&(lc<140),fh&(lc>150),120))
mr=hd_&(V[:,1]<-6)&(np.abs(np.abs(V[:,0])-3.75)<.75)&(np.abs(V[:,2]-126.2)<1.3)&(EFp0:=np.ones(n,bool));cw=hd_&(V[:,1]<-6)&(np.abs(V[:,0])>4.4)&(np.abs(V[:,0])<6.5)&(np.abs(V[:,2]-126)<2.5);q=np.where(mr)[0];g=np.where(cw)[0];g=g[rng.permutation(len(g))[:20000]];d,j=cKDTree(V[g]).query(V[q],k=120);k=(sm((np.abs(V[q,0])-3.15)/.35)*sm((4.5-np.abs(V[q,0]))/.5)*sm((1.3-np.abs(V[q,2]-126.2))/.5))[:,None];C[q]=C[q]*(1-k)+C[g][j].mean(1)*k
# paint of the old glasses round the eyes: the skin of the cheek and the lid comes back
m=is_('head');ey=np.zeros(n);ein=np.zeros(n,bool)
for sx in(1,-1):
    dx,dz=np.abs(V[:,0]-.0*sx-sx*4.25),V[:,2]-133.0;ey=np.maximum(ey,sm((4.9-np.hypot(dx*.85,dz))/1.2));ein|=((dx/2.35)**2+(dz/1.35)**2<1)
fr_=m&(V[:,1]<-6);bad=fr_&(ey>0)&(V[:,2]<135.1)&~ein&((A[:,0]-A[:,2])<88)&(lum>118);good=fr_&~ein&((A[:,0]-A[:,2])>=90)&(lum>140)&(V[:,2]>125)&(V[:,2]<137);g=np.where(good)[0];g=g[rng.permutation(len(g))[:20000]];bi=np.where(bad)[0];d,j=cKDTree(V[g]).query(V[bi],k=160);w=1/(d+.5)**2;C[bi]=(C[g][j]*w[...,None]).sum(1)/w.sum(1)[:,None];print('spots of old glasses healed',len(bi))
# soft edge of the healed spots
from collections import defaultdict
ne=np.where(fr_&(ey>0)&~ein&(lum>118)&(V[:,2]<135.1))[0];kd=cKDTree(V[ne]);_,j=kd.query(V[bi],k=24);C[bi]=C[bi]*.4+C[ne][j].mean(1)*.6
# the new eyes: ball, lids, lashes, crease, all by rule
EFp=(B['ef'][np.load('lod0.npz')['vi'][Z['T'][Z['t']]]]*Z['w'][...,None]).sum(1);TGv=np.zeros(len(B['V']),int);h0=np.where(B['VP']==nm.index('head'))[0][0];hg=B['htag'];TGv[h0:h0+len(hg)]=[1 if x.startswith("('balll") else 2 if x.startswith("('ballr") else 0 for x in hg];TGp=TGv[Z['T'][Z['t']]].min(1)
m=is_('head');lid=np.where(m&(EFp[:,3]>.02)&(TGp==0))[0];gs=np.where(good)[0];d,j=cKDTree(V[gs]).query(V[lid],k=200);w=1/(d+.7)**2;sk_=(C[gs][j]*w[...,None]).sum(1)/w.sum(1)[:,None];k=sm(EFp[lid,3]/.9)[:,None];C[lid]=C[lid]*(1-k)+sk_*k*(1+.0*k)
c=C[lid];xo=np.abs(V[lid,0])-4.2;crease=np.exp(-((1-EFp[lid,2])/.22)**2)*(EFp[lid,2]>.2);c*=1-.30*crease[:,None]*np.array([.7,1,1.05]);c*=1-(.10*sm(EFp[lid,0]*1.4))[:,None]*np.array([.5,1,1])
la=sm((EFp[lid,0]-(.62-.10*np.clip(xo/1.6,-1,1)))/.10);ll=sm((EFp[lid,1]-.90)/.08)*.55*sm((xo+1.3)/1.2);DK=np.array([38,24,20.]);c=c*(1-la[:,None])+DK*la[:,None];c=c*(1-ll[:,None])+np.array([96,58,46.])*ll[:,None];C[lid]=c
for q,s in((1,1),(2,-1)):
    e=np.where(m&(TGp==q))[0];b_=np.array([s*4.05,-8.78,133.12]);r=V[e]-b_;r/=np.linalg.norm(r,axis=1)[:,None];x,zz=r[:,0]*2.15,r[:,2]*2.15;ro=np.where(r[:,1]<0,np.hypot(x,zz),3);an=np.arctan2(zz,x);ec=np.array([236,235,232.])*(1-.0*ro)[:,None];ec*=(1-.30*sm((zz-.35)/.9)-.22*sm((ro-1.25)/.8))[:,None]*np.array([1,.985,.975])
    IR=1.06;fib=.5+.5*np.sin(an*23+2.1*np.sin(an*7));g=np.clip((zz+IR)/(2*IR),0,1)[:,None];ic=np.array([186,112,54.])*(1-g)+np.array([92,48,24.])*g;ic*=(.93+.12*fib*np.clip(ro/IR,0,1))[:,None];ic*=1-.62*sm((ro-.80)/.24)[:,None];ic*=1-.90*sm((.46-ro)/.07)[:,None]*np.array([.97,1,1]);k=sm((IR-ro)/.06)[:,None];ec=ec*(1-k)+ic*k
    for hx_,hz_,hr_,am in((-.36,.40,.23,1.),(.34,-.42,.12,.6)):k=sm((hr_-np.hypot(x-hx_,zz-hz_))/.06)[:,None]*am;ec=ec*(1-k)+np.array([255,252,246.])*k
    C[e]=ec
mo=np.where(m&(EFp[:,4]>.05))[0];k=sm((EFp[mo,4]-.05)/.5)[:,None];C[mo]=C[mo]*(1-k)+np.array([86,38,34.])*k
# nose and the skin beside the mouth by rule: clean cheek skin, soft shade under the nose, two soft nostrils, a faint line round the wings
ax=np.abs(V[:,0]);fz=m&(V[:,1]<-9.5);zn=np.where(fz&(ax<4.6)&(V[:,2]>126.7)&(V[:,2]<130.2)|fz&(ax>2.75)&(ax<4.6)&(V[:,2]>124.6)&(V[:,2]<=126.7)&(EFp[:,4]<.02))[0];gd_=np.where(fz&(ax>3.2)&(ax<6.5)&(V[:,2]>126.8)&(V[:,2]<130.5)&(C.mean(1)>164))[0];gd_=gd_[rng.permutation(len(gd_))[:20000]];d,j=cKDTree(V[gd_]).query(V[zn],k=400);w=1/(d+1.)**2;base_c=(C[gd_][j]*w[...,None]).sum(1)/w.sum(1)[:,None]
v=V[zn];xa=ax[zn];y_=v[:,1];z_=v[:,2];un=sm((-nr[zn,2]-.12)/.6)*sm((-12.35-y_)/.5);base_c*=1-(.17*un)[:,None]*np.array([.75,1,1.05])
no=np.sqrt(((xa-.98)/.62)**2+((y_+13.25)/.72)**2+((z_-128.5)/.75)**2);k=(1-sm((no-.45)/.75))*sm((-nr[zn,2]+.05)/.25);base_c=base_c*(1-.80*k[:,None])+np.array([84,42,34.])*.80*k[:,None]
wg=np.exp(-((xa-2.0)/.22)**2)*np.exp(-((z_-128.9)/.75)**2);base_c*=1-(.13*wg)[:,None]*np.array([.7,1,1.05]);base_c*=1+(.02*np.exp(-(xa/.8)**2)*sm((z_-129)/.8))[:,None]
k=(sm((z_-126.72)/.45)*sm((130.2-z_)/.8)*sm((4.6-xa)/1.1));kc=sm((xa-2.8)/.35)*sm((4.6-xa)/.7)*sm((z_-124.6)/.6)*sm((127.6-z_)/.4);k=np.maximum(k,kc)[:,None];C[zn]=C[zn]*(1-k)+base_c*k
# hair and band: any pale or skin spot takes the colour of the hair beside it
def heal(m,bad,k=12):
    g=np.where(m&~bad)[0];b=np.where(m&bad)[0]
    if not len(b):return 0
    g=g[rng.permutation(len(g))[:60000]];d,j=cKDTree(V[g]).query(V[b],k=k);w=1/(d+.3)**2;C[b]=(C[g][j]*w[...,None]).sum(1)/w.sum(1)[:,None]*(1+.10*noi(.35,V[b]*[1,1,.12]))[:,None];return len(b)
# hair: painted new. Strands run from the crown down, long soft ones and fine ones, darker at the roots of every lock, no old paint
m=is_('hair');q=V[m];an=np.arctan2(q[:,0],-(q[:,1]-2.5));dn_=np.clip((150-q[:,2])/50,0,1);wv=.10*np.sin(q[:,2]*.21+an*3)+.05*np.sin(q[:,2]*.47-an*5);a_=an+wv*dn_;top_=np.clip((q[:,2]-140)/8,0,1);a2=a_
r1=np.random.default_rng(21);st=lambda fr,k_:sum(np.sin(a2*f_+q[:,2]*.05*s_+o_) for f_,s_,o_ in zip(r1.uniform(*fr,k_),r1.normal(size=k_),r1.uniform(0,6.3,k_)))/k_**.5
big,mid_,fine=st((7,16),6),st((22,44),7),st((60,105),8)
sh=.5+.17*big+.13*mid_+.07*fine;sh=np.clip(sh,0,1)[:,None];base=np.array([47,34,27.])*(1-sh)+np.array([98,72,52.])*sh
base*=(1.06-.20*sm((dn_-.55)/.45))[:,None];C[m]=base;print('hair painted new',m.sum())
m=is_('band');C[m]=np.array([226,226,224.])*(1+.010*noi(3,V[m])+.006*noi(.35,V[m]))[:,None]
# skin of the head away from eyes, brows, nose, mouth and the inside of the ears: only the soft change of tone stays, every old line goes
m=is_('head')&(EFp[:,4]<=.02)&(TGp==0)&(EFp[:,3]<=.02);ax=np.abs(V[:,0]);fr=V[:,1]<-4
kp=np.zeros(n);kp=np.maximum(kp,fr*sm((3.3-np.hypot((ax-4.1)*.98,(V[:,2]-137.0)*1.45))/.9));kp=np.maximum(kp,fr*sm((3.7-np.hypot((ax-4.2)*.8,V[:,2]-133))/.7));kp=np.maximum(kp,fr*sm((5.6-ax)/.8)*sm((131.-V[:,2])/.8)*sm((V[:,2]-122.6)/.8));kp=np.maximum(kp,(ax>9.6)*sm((V[:,2]-126)/1.)*1.)
i_=np.where(m)[0];sb=i_[r1.permutation(len(i_))[:16000]];ks=cKDTree(V[sb]);_,j=ks.query(V[sb],k=70);md_=np.median(C[sb][j],1);md_=np.array([md_[x].mean(0) for x in j[:,:24]]);ok=np.where(m&(kp<.999))[0];d,j=ks.query(V[ok],k=12);w=1/(d+.25)**2;sf=(md_[j]*w[...,None]).sum(1)/w.sum(1)[:,None];k=(1-kp[ok])[:,None];C[ok]=C[ok]*(1-k)+sf*k;print('skin lines smoothed',len(ok))
# skin close to the hairline: old strokes of hair are gone, one soft tone taken from the forehead and the cheek beside it
q_=np.where(is_('head')&(V[:,2]>133)&(V[:,1]<3)&((V[:,2]>140.2)|(np.abs(V[:,0])>7.3)))[0];w1=np.maximum(sm((V[q_,2]-140.2)/1.2),sm((np.abs(V[q_,0])-7.7)/.6)*sm((V[q_,2]-133.)/1.5))*(np.abs(V[q_,0])<9.7);gd=np.where(is_('head')&(V[:,1]<-3)&(np.abs(V[:,0])<9)&(((V[:,2]>138.6)&(V[:,2]<141)&(np.abs(V[:,0])<6))|((V[:,2]>129)&(V[:,2]<131.5)&(np.abs(V[:,0])>5.8))))[0];gd=gd[r1.permutation(len(gd))[:12000]];d,j=cKDTree(V[gd]).query(V[q_],k=500);w=1/(d+2.)**2;c_=(C[gd][j]*w[...,None]).sum(1)/w.sum(1)[:,None];C[q_]=C[q_]*(1-w1[:,None])+c_*w1[:,None];print('hairline skin cleaned',(w1>.5).sum())
# shirt: plain cloth
m=is_('shirt');C[m]=np.array([222,221,217.])*(1+.006*noi(6,V[m]))[:,None]
m=is_('sole_l','sole_r');C[m]=np.array([58,68,40.])*(1+.05*noi(1.2,V[m]))[:,None]*(1-.18*(nr[m,2]>.6))[:,None]
# height of small things in cm, plus and minus: weave, seams, nails, skin lines
hh=np.zeros(n)
m=is_('shirt');a=V[m];
for s in(1,-1):
    A0,E0=H['upperarm_'+'lr'[s<0]],H['lowerarm_'+'lr'[s<0]];d=nz(E0-A0);u=(a-A0)@d;L=np.linalg.norm(E0-A0);su=(a[:,0]*s>13.5)&(a[:,2]>94)&(u>4)
    print('sleeve end at',u[su].max().round(1),'of',L.round(1));e=u[su].max();hx=np.where(su,-.05*np.exp(-((u-(e-1.7))/.13)**2),0);t=hh[m];t+=hx;hh[m]=t
lo=a[:,2].min();t=hh[m];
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
        fg=dd<1.25;dor=nz(HD['M'+q]@__import__('hsdf').UP[f][2]);sd_=np.cross(d3,dor);x=(v-J[2])@d3;y=(v-J[2])@sd_;e_=x[fg&(x>0)].max() if (fg&(x>0)).any() else 2
        for j,(p_,dj) in enumerate(((J[1],nz(D[0]+D[1])),(J[2],d3))):
            a_=(v-p_)@dj;top=sm((nn@dor-.1)/.5)*fg;bot=sm((-(nn@dor)-.1)/.5)*fg;red+=.55*np.exp(-(a_/.5)**2)*top;hgt+=-.009*np.cos(a_*2*np.pi/.26)*np.exp(-(a_/.33)**2)*top;hgt-=.045*np.exp(-(a_/.07)**2)*bot
        a_=(v-J[0])@D[0];red+=.4*np.exp(-(a_/.8)**2)*sm((nn@up-.2)/.5)*(dd<1.6)*(f!='thumb')
        red+=.5*sm((x/e_-.45)/.5)*fg*(1-0.)
        # the nail: a rounded plate with a pale half moon and a pale free edge
        hw_=.46 if f=='thumb' else .37 if f!='pinky' else .31;x0,x1=e_*.42,e_*.93;xc,hl=(x0+x1)/2,(x1-x0)/2;kk=(np.abs(y/hw_)**2.6+np.abs((x-xc)/hl)**2.6)**(1/2.6);ds=(1-kk)*hw_/np.maximum(1,1);on_=sm((nn@dor-.02)/.22)*fg
        # the edge of the nail is as wide as two dots of the sheet, so it never shows steps
        na=sm(ds/.11+.5)*on_;ri=np.exp(-((ds+.05)/.06)**2)*on_
        nail=np.array([228,170,146.])*(1+.0*x)[:,None];moon=sm((x0+.17-x)/.12)[:,None];fre=sm((x-(x1-.10))/.11)[:,None];nail=nail*(1-moon*.5)+np.array([236,196,176.])*moon*.5;nail=nail*(1-fre)+np.array([238,208,190.])*fre;c=c*(1-na[:,None])+nail*na[:,None];red*=1-na;hgt+=.035*na-.05*ri*(1-na*.5);c*=(1-.16*ri*(1-na))[:,None]
    c*=1-np.clip(red,0,1)[:,None]*np.array([.03,.12,.12]);C[m]=c;hh[m]=hgt
import mats
EYE=(is_('head')&(C.max(1)<60))|(is_('leg')&(pos[:,2]>40));keepC=C[EYE].copy();C,hh,RO=mats.run(C,hh,Z,B,nr);C[EYE]=keepC
np.savez('pt.npz',C=C.astype(np.float32),hh=hh.astype(np.float32),ro=RO.astype(np.float32))
def put(v,ch,fill):
    o=np.zeros((R,R,ch),np.float32);o[I[:,0],I[:,1]]=v.reshape(n,-1);k=np.zeros((R,R),bool);k[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~k,return_indices=True);o=np.where((d<9)[...,None],o[iy,ix],np.array(fill,float));return o
im=put(C,3,(150,140,120))
LB=np.load('lod0.npz')
def box(k):
    x0,y0,x1,y1=LB['box_'+k];pd=.0015;x0-=pd;y0-=pd;x1+=pd;y1+=pd
    X0,X1=int(x0*R),int(np.ceil(x1*R));Y0,Y1=int((1-y1)*R),int(np.ceil((1-y0)*R));Y,X=np.mgrid[Y0:Y1,X0:X1];return (slice(Y0,Y1),slice(X0,X1)),((X+.5)/R-x0)/(x1-x0),(1-(Y+.5)/R-y0)/(y1-y0)
hx=np.zeros((R,R),np.float32)
# cord: two strands of abaca twisted together
s_,u,w=box('cord');ph=(u*3+w/.8*2)%1;st=np.abs(np.sin(np.pi*ph));fb=np.sin((u*3-w*1.2)*2*np.pi*4+3*st)*.5+.5;c=np.array([176,137,86.])*(.52+.42*st+.13*fb*st)[...,None];im[s_]=c;hx[s_]=.10*st+.015*fb
# stone: gray river pebble
s_,u,w=box('stone');g=nd.gaussian_filter(rng.random(u.shape),1.0);g2=nd.gaussian_filter(rng.random(u.shape),9);g=(g-g.mean())/g.std();g2=(g2-g2.mean())/g2.std();vein=np.exp(-((u-.3-.5*w+.05*np.sin(9*w))/.022)**2);c=np.array([112,120,126.])*(1+.07*g+.09*g2)[...,None];im[s_]=c*(1-vein[...,None]*.45)+np.array([205,206,200])*vein[...,None]*.45;hx[s_]=.01*g
s_,u,w=box('glasses');im[s_]=np.array([196,201,208.])
im=im.clip(0,255);Image.fromarray(im.astype(np.uint8)).save('alb0.png')
np.savez('box.npz',hx=hx);print('done')
