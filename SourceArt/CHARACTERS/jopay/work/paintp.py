import json,numpy as np
from geo_ import *
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as nd
from scipy.spatial import cKDTree
R=2048;Z=np.load('ras.npz');B=np.load('body.npz');nm=[str(x) for x in B['parts']];of=dict(zip(nm,B['of']));I=Z['I'].astype(int);P=Z['part'];V=Z['pos'].astype(float);nr=Z['nr'].astype(float);ao=Z['ao'].astype(float);n=len(P);HD=np.load('head.npz');is_=lambda *a:np.isin(P,[nm.index(x) for x in a])
rng=np.random.default_rng(7);noi=lambda s,q:(lambda a:(a-a.mean())/a.std())(sum(np.sin(q@(rng.normal(size=3)/s)+rng.uniform(0,6.3)) for _ in range(9)))
D=json.load(open('site/jopay.json'));H=dict(zip(D['names'],np.array(D['H'],float)))
T=Z['T'][Z['t']];w=Z['w'].astype(float);bas=np.c_[w];pv=lambda A:(A[T]*w).sum(1)
C=np.zeros((n,3));hh=np.zeros(n);RO=np.full(n,.85);SK=np.array([168,117,72.])
# ---- skin: one warm brown, redder where blood is near, calm noise. Nothing of the painted light of the old picture
sk=is_('head','arm_l','arm_r','leg','chest','hips','leg_cap');v=V[sk];C[sk]=SK*(1+.020*noi(6,v)+.006*noi(1.6,v))[:,None];RO[sk]=.60
cb=is_('chest','head');q_=V[cb]-[0,0,1.9];X_=np.abs(q_[:,0]);zc_=np.interp(X_,[1.2,3,5.5,8,11],[114.4,114.8,116.,117.6,118.6]);m_=sm((X_-1.0)/1.2)*sm((11.5-X_)/3)*sm((-q_[:,1]-1.0)/2.);d_=q_[:,2]-zc_
C[cb]*=1+(-.11*np.exp(-((d_+.95)/.62)**2)*m_+.05*np.exp(-((d_-.15)/.5)**2)*m_)[:,None]*np.array([.8,1.,1.1]);hh[cb]+=.12*np.exp(-(d_/.75)**2)*m_
red=np.zeros(n)
for q in 'lr':
    red+=.5*np.exp(-(np.linalg.norm(V-(H['calf_'+q]+[0,-5,0]),axis=1)/3.2)**2)*is_('leg');e=H['lowerarm_'+q];bk=nz(nz(e-H['upperarm_'+q])-nz(H['hand_'+q]-e));red+=.6*np.exp(-(np.linalg.norm(V-(e+bk*4),axis=1)/2.6)**2)*is_('arm_'+q)
# ---- hands: knuckles, folds, palms, nails
HK=D['K']['hand'];KH=1.36
for q in 'lr':
    m=np.where(is_('arm_'+q))[0];v=V[m];nn=nr[m];Q='_'+q;M=np.array(HK['M'][q]);HN=H['hand'+Q];up=M[:,2];L=(v-HN)@M;palm=sm((-(nn@up)-.1)/.5)*sm((L[:,0]+.3)/1.2);C[m]*=1+palm[:,None]*np.array([.12,.17,.20])
    ii=np.abs(L[:,0]);hh[m]-=.045*(np.exp(-((L[:,0]+.1)/.10)**2)+.7*np.exp(-((L[:,0]+.75)/.09)**2))*sm((-(nn@up)-.2)/.3)
    kI,kP=np.array(HK['K']['index']),np.array(HK['K']['pinky']);X=(L-kI)@nz(kP-kI)/np.linalg.norm(kP-kI);Y=L[:,0]/HK['K']['middle'][0]
    for cur in(lambda x:.80-.10*x+.10*(x-.5)**2,lambda x:.72-.42*x+.05*np.sin(3*x),lambda x:.80-1.25*np.clip(x,0,.55)**.8):g=np.exp(-((Y-cur(X))/.02)**2)*palm*((X>-.1)&(X<1.05)&(Y<.98));hh[m]-=.05*g;C[m]*=1-.10*g[:,None]
    FN=['thumb','index','middle','ring','pinky'];JJ={f:np.array(HK['J'][f]) for f in FN}
    def dist(J):
        b=np.full(len(v),1e9)
        for a_,b_ in zip(J[:-1],J[1:]):t=np.clip((L-a_)@(b_-a_)/((b_-a_)@(b_-a_)),0,1);b=np.minimum(b,np.linalg.norm(L-a_-np.outer(t,b_-a_),axis=1))
        return b
    DD=np.stack([dist(JJ[f]) for f in FN],1);own=DD.argmin(1)
    for k,f in enumerate(FN):
        J=JJ[f];fg=(own==k)&(DD[:,k]<1.78);Dd=[nz(J[i+1]-J[i]) for i in range(3)];dor=np.array(HK['UP'][f][2]);nl=nn@M;sd=np.cross(Dd[2],dor);x=(L-J[2])@Dd[2];y=(L-J[2])@sd;e_=x[fg].max()
        for p_,dj,ud in((J[1],nz(Dd[0]+Dd[1]),HK['UP'][f][1]),(J[2],nz(Dd[1]+Dd[2]),HK['UP'][f][2])):
            a_=(L-p_)@dj;top=sm((nl@np.array(ud)-.1)/.5)*fg;bot=sm((-(nl@np.array(ud))-.1)/.5)*fg;red[m]+=.55*np.exp(-(a_/.55)**2)*top;hh[m]+=-.010*np.cos(a_*2*np.pi/.28)*np.exp(-(a_/.36)**2)*top-.045*np.exp(-(a_/.075)**2)*bot
        if f!='thumb':red[m]+=.4*np.exp(-(np.linalg.norm(L-J[0],axis=1)/1.3)**2)*sm((nn@up-.2)/.5)
        red[m]+=.5*sm((x/e_-.45)/.5)*fg
        hw=(.46 if f=='thumb' else .37 if f!='pinky' else .31)*KH;x0,x1=e_*.42,e_*.93;xc,hl=(x0+x1)/2,(x1-x0)/2;kk=(np.abs(y/hw)**2.6+np.abs((x-xc)/hl)**2.6)**(1/2.6);ds=(1-kk)*hw;on_=sm((nl@dor-.02)/.22)*fg;na=(sm(ds/.11+.5)*on_)[:,None];ri=np.exp(-((ds+.05)/.06)**2)*on_
        moon=sm((x0+.17-x)/.12)[:,None];fre=sm((x-(x1-.10))/.11)[:,None];ca=np.array([214,150,122.])*(1-moon*.5)+np.array([228,184,162.])*moon*.5;ca=ca*(1-fre)+np.array([232,200,180.])*fre;C[m]=C[m]*(1-na)+ca*na;red[m]*=1-na[:,0];hh[m]+=.035*na[:,0]-.05*ri*(1-na[:,0]*.5);C[m]*=(1-.16*ri*(1-na[:,0]))[:,None];RO[m]=RO[m]*(1-na[:,0])+.36*na[:,0]
# ---- face
W=HD['V'];tag=np.array([str(t) for t in HD['tag']]);ht=[str(t) for t in np.load('../n43/base.npz')['htag']];row=np.array([int(t.split(',')[1]) if ',' in t else -1 for t in ht]);hm=is_('head');h0=of['head'];CJ=np.array(HD['CJ'],float)
at=lambda A:pv(np.r_[np.zeros(h0),A,np.zeros(len(B['V'])-h0-len(A))]);ax=np.abs(V[:,0]);fr=hm&(V[:,1]<-6);Zf=137.5+(V[:,2]-142.2)/np.where(V[:,2]<142.2,1.13,1.10);axf=ax/1.16
blush=np.exp(-(((axf-6.7)/2.9)**2+((Zf-133.4)/1.9)**2))*fr*.55+np.exp(-((axf/2.0)**2+((Zf-133.9)/1.5)**2))*fr*.5+hm*sm((ax-12.2)/1.8)*sm((V[:,2]-134)/2)*sm((147-V[:,2])/1.6)*.75*(V[:,1]>-4)
red+=blush;C[sk]*=1-np.clip(red[sk],0,1)[:,None]*np.array([0,.09,.10])
# scalp: skin at the forehead and the temples, then the dark of the hair roots
m=is_('scalp');nn_=T[m]-of['scalp'];RN=37;lv=((nn_//RN)*w[m]).sum(1);az_=np.degrees(np.abs(np.arctan2(V[m,0],-(V[m,1]-2.5))));k=sm((lv-np.interp(az_,[0,60,125,150,180],[2.0,1.6,1.2,.4,.2]))/.8)[:,None];C[m]=SK*(1-k)+np.array([34,30,29.])*k;RO[m]=.8;hs_=np.where(hm&(V[:,2]>130))[0][::9];d_,i_=cKDTree(V[hs_]).query(V[m],k=30);g_=1/(d_+.4);ao[m]=(np.clip(ao[hs_],0,1)[i_]*g_).sum(1)/g_.sum(1)
import tracep as TR
MV=V+np.stack([pv(B['PF'][:,k]) for k in range(3)],1);PX=TR.pj(MV)
import reffacep as RFF
xz=np.where(hm&(V[:,1]<-3)&(V[:,2]>125)&(V[:,2]<150))[0];mid=sm((7.6-np.abs(V[xz,0]))/1.7);w_=np.maximum(sm((-nr[xz,1]+.05)/.42),mid)*sm((RFF.outline(MV[xz,2])-.3-np.abs(MV[xz,0]))/3.4)*sm((V[xz,2]-126.6)/2.8)*sm((145.6-V[xz,2])/2.);cs=RFF.sample(MV[xz,0],MV[xz,2]);lum=cs.mean(1)
w_=w_*.86;C[xz]=C[xz]*(1-w_[:,None])+cs*w_[:,None];RFW=np.zeros(n);RFW[xz]=w_
# lips, brows and lashes: painted from the traced lines of the sheet, in the place where the face is in the end
def shape(o,i_):return TR.field(np.r_[TR.curve(o),TR.curve(i_)[::-1]])
fc=np.where(fr&(V[:,1]<-6.5)&(np.abs(PX[:,0]-720)<600)&(PX[:,1]>40)&(PX[:,1]<960))[0];p_=PX[fc]
lx,lu,ll=TR.lips();UE=np.c_[lx,lu];LE=np.c_[lx,ll]
def lay(d,soft,col,am,off=0.):
    k=(sm((d+off)/soft+.5)*am)[:,None];C[fc]=C[fc]*(1-k)+np.array(col,float)*k;return k[:,0]
nf_=nr[fc,1]<.25
q=lay(shape(TR.LIPT,UE)(p_),7,(136,76,46),.85);q2=lay(shape(LE,TR.LIPB)(p_),8,(140,76,44),.80);RO[fc[(q>.3)|(q2>.3)]]=.5
du=np.abs(p_[:,1]-np.interp(p_[:,0],lx,lu));q=lay(shape(UE,LE)(p_),4,(84,42,28),.9)      # the rim behind the lips
rim=sm((at(((tag=='mouth')&(row==4))*1.)[fc]-.30)/.3)[:,None]*.92;C[fc]=C[fc]*(1-rim)+np.array([80,40,28.])*rim
for (x_,y_,a_,b_,g_) in((474,790,24,18,.34),(956,790,24,18,.34),(488,793,15,8,.72),(942,793,15,8,.72)):k=(np.exp(-((p_[:,0]-x_)/a_)**2-((p_[:,1]-y_)/b_)**2)*g_)[:,None];C[fc]=C[fc]*(1-k)+np.array([112,58,36.])*k
no=np.sqrt(((ax-1.25)/.68)**2+((V[:,2]-136.0)/.36)**2);k=((1-sm((no-.4)/.8))*sm((-nr[:,2]+.10)/.3)*fr*(V[:,1]<-12))[:,None];C=C*(1-.7*k)+np.array([104,56,34.])*.7*k
# brows: thick and level, a soft arch, thin at the end. Hairs along the brow
for q_ in 'lr':
    f_=TR.field(np.r_[TR.curve(TR.BROW[q_][0]),TR.curve(TR.BROW[q_][1])[::-1]]);s_=1 if q_=='l' else -1;u_=(p_[:,0]-715)*s_;hair=.5+.5*np.sin(p_[:,1]*.17-u_*.10+1.1*np.sin(u_*.045));dt=f_(p_);lay(dt,10+8*sm((135-u_)/40),(62,38,27),.94,off=(hair-.5)*1.2);k=fc[dt>0];C[k]*=(.97+.06*hair[dt>0])[:,None];RO[k]=.8
for sx,q in((1,'l'),(-1,'r')):
    m=np.where(tag=='eye'+q)[0];ed=m[row[m]==3];c0=CJ*[sx,1,1];an=np.arctan2(W[ed,2]-c0[2],(W[ed,0]-c0[0])*sx);o=np.argsort(an);E=W[ed][o];E=np.r_[E,E[:1]];S=np.concatenate([E[i]+(E[i+1]-E[i])*np.linspace(0,1,12,False)[:,None] for i in range(len(E)-1)]);j=np.where(fr&(V[:,0]*sx>1.5)&(ax<12.6)&(np.abs(V[:,2]-c0[2])<4.0))[0];dd,ii=cKDTree(S).query(V[j]);s=S[ii];lnz=136.34+(s[:,0]*sx-2.86)*.22;upp=sm((s[:,2]-lnz-.10)/.35);xo=np.clip((s[:,0]*sx-5.7)/2.85,-1,1)
    ball=at(((tag=='ball'+q)*1.))[j]>.5;jj=j[~ball];p2=PX[jj];up_=TR.curve(TR.EYE[q]['up']);lo_e=TR.curve(TR.EYE[q]['lo']);da=TR.field(np.r_[TR.curve(TR.LASH[q]),up_[::-1]])(p2);op=TR.field(np.r_[up_,lo_e[::-1]])(p2);mid_=np.interp(p2[:,0],*(up_[np.argsort(up_[:,0])].T))
    lw_=np.interp(p2[:,0],*(lo_e[np.argsort(lo_e[:,0])].T));tp=sm(((mid_+lw_)/2-p2[:,1])/8+.5);k=np.maximum(sm(da/5+.5),sm(op/4+.8)*tp)[:,None]*.95;C[jj]=C[jj]*(1-k)+np.array([62,32,20.])*k;RO[jj[k[:,0]>.4]]=.7;ri=at(((tag=='eye'+q)&(row==4))*1.)[jj];k=np.maximum(np.exp(-(np.clip(-op,0,99)/7)**2)*(1-tp)*(1-k[:,0])*.42,sm((ri-.15)/.3)*.85)[:,None];C[jj]=C[jj]*(1-k)+np.array([112,62,40.])*k
    e=j[ball];r=nz(V[e]-c0);RR=float(HD['RJ'])/1.14;x_,zz=r[:,0]*RR,r[:,2]*RR-(142.36-c0[2])/1.14;ro=np.where(r[:,1]<0,np.hypot(x_,zz),3);an=np.arctan2(zz,x_);ec=np.array([176,160,148.])*np.ones((len(e),1));ec*=(1-.50*sm((zz-.10)/1.05)-.30*sm((ro-1.65)/1.3))[:,None]*np.array([1,.985,.97]);IR=1.60;fib=.5+.5*np.sin(an*25+2.1*np.sin(an*7));g=np.clip((zz+IR)/(2*IR),0,1)[:,None];ic=np.array([128,78,18.])*(1-g)+np.array([64,38,16.])*g;ic*=(.92+.14*fib*np.clip(ro/IR,0,1))[:,None];ic*=1-.42*sm((ro-1.34)/.30)[:,None];ic=ic+(np.array([46,25,14.])-ic)*(.90*sm((.95-ro)/.22))[:,None];ec=ec+(np.array([160,96,70.])-ec)*(.75*sm((-x_*np.sign(c0[0])-2.05)/.45))[:,None];k=sm((IR-ro)/.16)[:,None];ec=ec*(1-k)+ic*k
    for hx,hz,hr,am in((-.62,.40,.21,.94),(.55,-.60,.10,.10)):k=sm((hr-np.hypot(x_-hx,zz-hz))/.07)[:,None]*am;ec=ec*(1-k)+np.array([246,238,226.])*k
    C[e]=ec;RO[e]=.25;ao[e]=1
for (x_,y_,a_,b_,g_,c_) in((486,792,9,6,.95,(78,42,28)),(944,792,9,6,.95,(78,42,28))):k=(sm(1.5-np.sqrt(((p_[:,0]-x_)/a_)**2+((p_[:,1]-y_)/b_)**2))*g_*(at(np.char.startswith(tag,'ball')*1.)[fc]<.5))[:,None];C[fc]=C[fc]*(1-k)+np.array(c_,float)*k
te=np.where(is_('teeth'))[0];p3=PX[te];xx=(p3[:,0]-715)/215;u3,l3=np.interp(p3[:,0],lx,lu),np.interp(p3[:,0],lx,ll);k=np.clip(1-np.abs(xx*1.08)**1.8,0,1)*sm((p3[:,1]-u3+2)/26);C[te]=np.array([104,58,46.])+(np.array([190,160,144.])-np.array([104,58,46.]))*k[:,None];RO[te]=.35;ao[te]=1
# the underside of the jaw lies in shadow, as on the sheet, so there is one jaw line and no second one
k=hm*sm((-nr[:,2]-.22)/.55)*sm((130.4-V[:,2])/2.)*sm((V[:,2]-121.5)/2.5)*sm((11-np.abs(V[:,0]))/2)*.30;C*=1-k[:,None]*np.array([.85,1.,1.05])
# ---- cloth
A=np.arctan2(V[:,0],-(V[:,1]-.4));TRIM=np.array([222,196,200.])
def WORDS():
    """my own heavy block letters, as wide as the sheet has them: NEVER, GIVE and UP under each other, all three as wide as the block. Mask of 20.6 x 30.5 cm"""
    Q=40;wd,hg=20.6,30.6;im=Image.new('L',(int(wd*Q),int(hg*Q)),0);dr=ImageDraw.Draw(im)
    def box(ox,oy,w,h,add,cut_=()):      # a letter: polygons in 0..1 of its box
        for P_ in add:dr.polygon([((ox+a*w)*Q,(oy+b*h)*Q) for a,b in P_],fill=255)
        for P_ in cut_:dr.polygon([((ox+a*w)*Q,(oy+b*h)*Q) for a,b in P_],fill=0)
    R_=lambda a,b,c,d:[(a,b),(c,b),(c,d),(a,d)]
    def rnd(ox,oy,w,h,r=.9):      # round outer shape
        dr.rounded_rectangle([ox*Q,oy*Q,(ox+w)*Q,(oy+h)*Q],radius=r*Q,fill=255)
    def hole(ox,oy,w,h,r=.35):dr.rounded_rectangle([ox*Q,oy*Q,(ox+w)*Q,(oy+h)*Q],radius=r*Q,fill=0)
    def N_(x,y,w,h):box(x,y,w,h,[R_(0,0,.36,1),R_(.64,0,1,1),[(0,0),(.40,0),(1,1),(.60,1)]])
    def E_(x,y,w,h):t=.19*(h+4)/11*1.0;t=min(t*11/h*.62,.25);box(x,y,w,h,[R_(0,0,.46,1),R_(0,0,1,t),R_(0,.5-t*.48,.93,.5+t*.48),R_(0,1-t,1,1)])
    def V_(x,y,w,h):box(x,y,w,h,[[(0,0),(.37,0),(.50,.66),(.63,0),(1,0),(.70,1),(.30,1)]])
    def R__(x,y,w,h):rnd(x,y,w,h*.58);box(x,y,w,h,[R_(0,0,.42,1),R_(0,.40,.5,.58),[(.42,.52),(.80,.52),(.88,.58),(.96,.68),(1,1),(.61,1),(.58,.66),(.42,.62)]]);hole(x+.42*w,y+.155*h,.20*w,.255*h,.22)
    def G_(x,y,w,h):rnd(x,y,w,h,1.2);hole(x+.40*w,y+.17*h,.21*w,.66*h,.4);box(x,y,w,h,[R_(.52,.47,1,.63),R_(.72,.47,1,1)],[R_(.60,.37,1.02,.47)])
    def I_(x,y,w,h):box(x,y,w,h,[R_(0,0,1,1)])
    def U_(x,y,w,h):rnd(x,y+h*.4,w,h*.6,2.4);box(x,y,w,h,[R_(0,0,1,.7)]);hole(x+.37*w,y-2,.26*w,.84*h+2,.9);box(x,y,w,h,[],[R_(.37,-.02,.63,.4)])
    def P_(x,y,w,h):rnd(x,y,w,h*.62,2.2);box(x,y,w,h,[R_(0,0,.39,1),R_(0,0,.5,.62)]);hole(x+.38*w,y+.165*h,.25*w,.29*h,.8)
    g=.42;w=(wd-4*g)/5
    for k,f in enumerate((N_,E_,V_,E_,R__)):f(k*(w+g)-(.10 if k==2 else 0),0,w+(.2 if k==2 else 0),6.7)
    wi=2.55;w=(wd-wi-3*g)/3;y=8.1
    G_(0,y,w,8.6);I_(w+g,y,wi,8.6);V_(w+wi+1.6*g,y,w+.35,8.6);E_(2*w+wi+3*g,y,w,8.6);w=(wd-.7)/2;y=18.2;U_(0,y,w,12.3);P_(w+.7,y,w,12.3)
    return nd.gaussian_filter((np.asarray(im)>127).astype(float),Q*.05),Q
# plain undershorts on the body inside the pants: dark cotton with a band at the waist and a hem on the thigh
m=is_('hips','leg');v=V[m];z=v[:,2];k=(sm((z-55.0)/.25)*sm((86.5-z)/.25))[:,None];rib=1-.10*np.exp(-((z-83.6)/.12)**2)-.10*np.exp(-((z-55.9)/.10)**2);u_=np.array([44,47,56.])*((1+.03*noi(3,v))*rib)[:,None];C[m]=C[m]*(1-k)+u_*k;RO[m]=np.where(k[:,0]>.5,.92,RO[m])
def heat(v):return 1+.020*noi(5,v)+.012*noi(.5,v)
BV,BF,BP=B['V'],B['F'],B['FP'];import collections
def rims(k,nmax=None):      # open edges of a cloth as dense points, with the number of their loop
    F_=BF[BP==nm.index(k)];F_=F_[(np.where(F_>=0,F_-of[k],0)<(nmax or 10**9)).all(1)];E=collections.Counter(tuple(sorted(e)) for f in F_ for e in zip([a for a in f if a>=0],np.roll([a for a in f if a>=0],-1)));bd=[e for e,c in E.items() if c==1];return np.concatenate([BV[a]+(BV[b]-BV[a])*np.linspace(0,1,14)[:,None] for a,b in bd])
# ---- the T-shirt: purple cotton with the yellow words, a ribbed collar, two rows of thread on the hems
NTT=int(D['nt']);m=np.where(is_('tank'))[0];v=V[m];PUR=np.array([98,47,128.]);c=PUR*heat(v)[:,None];LT,LQ=WORDS();lx=(v[:,0]+10.3)*LQ;ly=(111.2-v[:,2])*LQ
hard=nd.map_coordinates(LT,[ly,lx],order=1,mode='constant')*(v[:,1]<0)*(nr[m,1]<-.02);crk=1-.10*sm((noi(.35,v)-1.1)/.6)      # rubber print: worn a little
YEL=np.array([224,178,34.])*(1+.018*noi(3,v))[:,None];pr_=np.clip(hard*crk,0,1);c=c*(1-pr_[:,None])+YEL*pr_[:,None];hh[m]+=.025*hard;RO[m]=np.where(hard>.5,.66,.93)
TR_=rims('tank',NTT);dd,ii=cKDTree(TR_).query(v);ez=TR_[ii];col_=(ez[:,2]>112)&(np.abs(ez[:,0])<18.4);hem_=ez[:,2]<80;ins_=(T[m]-of['tank']>=NTT).any(1);wd=np.where(col_,1.25,np.where(hem_,1.5,1.35))
k=np.exp(-((dd-wd)/.09)**2)*~ins_;c=c*(1-.20*k)[:,None];hh[m]+=-.06*k+.04*sm((wd-dd)/.2)*~ins_      # the step of the folded edge
dsh=sm((np.sin(np.where(hem_|col_,np.arctan2(v[:,0],-(v[:,1]-.4))*17,v[:,1]*1.3+v[:,2])*2*np.pi/.6)+.35)/.35);k=(np.exp(-((dd-wd+.25)/.06)**2)*dsh*~ins_*~col_)[:,None];c=c+(np.array([146,92,172.])-c)*.55*k
rb=np.sin(np.arctan2(v[:,0],-(v[:,1]-3.))*300*.5)*(dd<1.1)*col_*~ins_;c*=(1+.035*rb)[:,None];hh[m]+=.016*rb;dp_=((T[m]-of['tank']>=NTT+(len(BV[of['tank']:of['shorts']])-NTT)//2)*w[m]).sum(1);C[m]=c*(1-.38*dp_*ins_)[:,None]
# ---- denim: twill with small light and dark threads; one rolled hem shows the pale inside
import pickle;SG=np.load('srg.npz');rg0=SG['r'];NL_=int(SG['NL']);m=np.where(is_('shorts'))[0];v=V[m];z=v[:,2];s=np.sign(v[:,0]);al=np.arctan2((v[:,0]-11.4*s)*s,-(v[:,1]-.4));fr3=rg0[T[m]-of['shorts']];cu=(fr3>=NL_+2).all(1);rf=np.where(cu,(fr3*w[m]).sum(1),-9.)
tw=np.sin((al*9.5+z)*2*np.pi/.16)*.5;fade=np.exp(-((al)/.75)**2)*np.exp(-((z-62)/6.)**2);DN=np.array([44,74,100.]);DP=np.array([84,118,146.]);c=DN*(1+.035*noi(4,v)+.025*noi(.35,v)+.035*tw)[:,None];c+=(np.array([78,110,136.])-c)*(.24*fade)[:,None];c=np.where(cu[:,None],DP*(1+.035*noi(3,v)+.05*noi(.3,v)-.06*tw)[:,None],c)
ST=np.array([128,152,176.]);dash=lambda t:sm((np.sin(t*2*np.pi/.62)+.35)/.35)
def line(d,t,w=.075,am=.8,groove=.05):
    global c;k=np.exp(-(d/w)**2)*dash(t)*am;c=c*(1-k[:,None])+ST*k[:,None];hh[m]+=-groove*np.exp(-(d/.12)**2)
def seam(d,on_,w=.09):
    global c;k=np.exp(-(d/w)**2)*on_;c=c*(1-.30*k)[:,None];hh[m]+=-.07*k
bk_=v[:,1]>1;ft_=v[:,1]<-2;X=v[:,0]
sd_=(np.abs(al)-np.pi/2)*9;ons=(~cu)*(al>0)*1.;seam(np.where(ons>0,sd_,9),1.);line(np.where(ons>0,sd_-.45,9),z)
sa=(np.abs(al)-np.pi/2)*9.8;k=np.exp(-(np.maximum(np.abs(sa)-.42,0)/.10)**2)*cu;hh[m]+=.07*k;c=c*(1+.10*k)[:,None]
for q_ in(-.52,.52):c=c*(1-.22*np.exp(-((sa-q_)/.07)**2)*cu)[:,None]
line(np.where(cu,sa-.26,9),z,.07,.55);line(np.where(cu,sa+.26,9),z,.07,.55)
c=c*(1-.42*np.exp(-((rf-(NL_+3.))/.45)**2)*cu)[:,None]      # shade where the roll begins
HT=54.6+(np.abs(X)-3.)/17*4.6-.75;line(np.where(cu&(rf<NL_+7),HT-z,9),al*9.8,.075,.8)
sh_=(~cu)*np.exp(-np.maximum(z-(HT+.75),0)/.7);c=c*(1-.20*sh_)[:,None]
seam(np.where(bk_&(z>64),X,9),1.);line(np.where(bk_&(z>64),X-.42,9),z);seam(np.where(ft_&(z>65),X,9),1.)
pk_=np.abs(X)-np.interp(z,[66.5,69,72,75],[16.4,14.4,12.4,11.2]);seam(np.where(ft_&(z>66.5),pk_,9),1.);line(np.where(ft_&(z>66.5),pk_+.45,9),z);line(np.where(ft_&(z>66.5),pk_+.80,9),z)
PK=np.load('pocket.npz');s_=np.interp(np.abs(X),PK["g"],PK["s"]);yk=74.3+s_*.14;yo=np.where(bk_&(~cu),z-yk,9);hh[m]+=.05*sm((yo+.05)/.12)*(yo<8);seam(yo,1.,.08);line(yo-.28,s_,.06,.62)
PO=np.array([(-4.6,0),(4.6,0),(4.2,7.6),(0,9.6),(-4.2,7.6)])
def inside(p):      # way to the edge of a pocket, plus inside; way along the edge; which side
    D1=np.full(len(p),1e9);T1=np.zeros(len(p));E1=np.zeros(len(p),int);ins=np.ones(len(p),bool)
    for ei,(a_,b_) in enumerate(zip(PO,np.roll(PO,-1,0))):
        d_=b_-a_;Ln=np.linalg.norm(d_);d_=d_/Ln;t_=np.clip((p-a_)@d_,0,Ln);dd=np.linalg.norm(p-a_-t_[:,None]*d_,axis=1);b2=dd<D1;D1=np.where(b2,dd,D1);T1=np.where(b2,t_,T1);E1=np.where(b2,ei,E1);ins&=((p-a_)[:,0]*d_[1]-(p-a_)[:,1]*d_[0])<0
    return np.where(ins,D1,-D1),T1,E1
import pocketp as PKP
ta=np.radians(5.);du,dz=s_-PKP.CU,z-PKP.CZ;sg,_,_=inside(np.c_[du*np.cos(ta)+dz*np.sin(ta),du*np.sin(ta)-dz*np.cos(ta)]);on_=bk_&(~cu);c=c*(1-.34*np.exp(-np.maximum(-sg-.05,0)/.30)*(sg>-2)*on_)[:,None]
C[m]=c;RO[m]=.92
# the back pockets
m=np.where(is_('pocket'))[0];v=V[m];z=v[:,2];ti=T[m]-of['pocket'];X=v[:,0];tx=(PK['tex'][ti]*w[m][...,None]).sum(1);pu,pw=tx.T;inn=((ti%PK['one'])>=PK['outer']).any(1)
tw=np.sin((pu+pw)*2*np.pi/.16)*.5;c=DN*(1.035+.035*noi(4,v)+.04*noi(2.2,v)+.025*noi(.35,v)+.035*tw)[:,None];hh[m]=0
sg,T1,E1=inside(np.c_[pu,pw]);side=(E1>0)&~inn
fa=np.exp(-((pu/2.9)**2+((pw-4.8)/3.0)**2));c=c+(np.array([84,116,142.])-c)*(.28*fa*(1+.35*noi(1.2,v)).clip(0,2))[:,None]      # the middle rubs pale
wr=np.exp(-((sg+.02)/.10)**2)*(.6+.5*noi(.5,v).clip(-1,1));c=c+(np.array([116,146,170.])-c)*(.42*wr.clip(0,1))[:,None]
line(np.where(side,sg-.24,9),T1,.06,.68);line(np.where(side,sg-.64,9),T1,.06,.68)
hq=np.where((sg>.1)&~inn,pw,9.);line(hq-1.08,pu,.06,.68);c=c*(1-.22*np.exp(-((hq-1.32)/.10)**2))[:,None]
c=np.where(inn[:,None],DP*np.clip(.62+pw*.10+.4,.28,.8)[:,None]*(1+.04*noi(.4,v))[:,None],c);c=c*(1-.30*sm((-sg-.12)/.25)*side)[:,None]
C[m]=c;RO[m]=.92
# wrist bands of terry cloth, the strap of woven cotton
for k_,q_ in(('band_w',(222,219,222)),('band_r',(176,30,32))):
    m=is_(k_);v=V[m];C[m]=np.array(q_,float)*(1+.03*noi(.22,v)+.02*noi(1.5,v))[:,None];RO[m]=.96;hh[m]+=.045*noi(.16,v)+.03*noi(.3,v)
m=np.where(is_('strap_b'))[0];ST3=pickle.load(open('parts.pkl','rb'))['STRC'];d_,i_=cKDTree(ST3[0]).query(V[m]);q_=V[m]-ST3[0][i_];a_=(q_*ST3[2][i_]).sum(1);t_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ST3[0],axis=0),axis=1))][i_]+(q_*nz(np.gradient(ST3[0],axis=0))[i_]).sum(1)
C[m]=np.array([216,213,220.])*(1+.02*noi(.8,V[m])+.02*np.sin(t_*2*np.pi/.30)*np.sign(np.sin(a_*2*np.pi/.5)))[:,None];hh[m]+=.02*np.sin(t_*2*np.pi/.30);C[m]*=(1-.14*np.exp(-((np.abs(a_)-1.0)/.06)**2)*sm((np.sin(t_*2*np.pi/.55)+.3)/.3))[:,None];RO[m]=.9
# slippers: purple rubber, yellow straps
m=is_('sole_l','sole_r');C[m]=np.array([92,48,116.])*(1+.02*noi(1.6,V[m]))[:,None]*(1-.05*(nr[m,2]>.6))[:,None];RO[m]=.8
m=is_('strap');C[m]=np.array([222,176,52.])*(1+.02*noi(.8,V[m]))[:,None];RO[m]=.6
# ---- folds, the same nine sets as on the first hero
WIDE=2.5
def fold(p,a,b,w,amp,bow=0.,per=None):
    a,b=np.array(a,float),np.array(b,float);q=p-a;w=w*WIDE*1.15;amp=amp*1.25
    if per:q[:,0]=(q[:,0]+per/2)%per-per/2
    d=b-a;L=np.linalg.norm(d);d/=L;t=q@d/L;s=q@np.array([-d[1],d[0]])-bow*4*t*(1-t);k=np.exp(-(s/w)**2)-.55*np.exp(-((s-1.55*w)/(.8*w))**2)-.25*np.exp(-((s+1.6*w)/(.9*w))**2);return amp*k*sm(t/.22)*sm((1-t)/.45)
F9=np.zeros((n,9));r3=np.random.default_rng(3);m=np.where(is_('tank'))[0];v=V[m];ph=A[m];K_=14.;PER=2*np.pi*K_;p=np.c_[ph*K_,v[:,2]];acc=np.zeros((len(m),9))
for r,z in enumerate((90.5,98.)):
    for j in range(2):c=(-1)**(r+j)*r3.uniform(3.,11.);l=r3.uniform(3.5,7.5);t_=r3.uniform(.4,2.6)*np.sign(c);acc[:,1]+=fold(p,(c-l,z-t_),(c+l,z+t_),r3.uniform(.7,1.2),r3.uniform(.16,.34),-.7,PER);c=PER/2+(-1)**(r+j)*r3.uniform(1.5,6.5);acc[:,2]+=fold(p,(c-l,z+.9),(c+l,z+r3.uniform(.2,1.6)),r3.uniform(.55,.8),r3.uniform(.25,.4),-.9,PER)
for r,s0 in enumerate(np.arange(-PER/2,PER/2,PER/4)+r3.uniform(-3,3,4)):
    for j in range(1):z=95+j*10.5+r3.uniform(-3,3);l=r3.uniform(5,11);k=r3.uniform(.45,1.05);w_,a_=r3.uniform(.75,1.5),r3.uniform(.22,.5);c=s0+r3.uniform(-4.2,4.2)+j*3.5;acc[:,3]+=fold(p,(c-l*.8,z-l*k),(c+l*.8,z+l*k),w_,a_,.5,PER);acc[:,4]+=fold(p,(-(c-l*.8),z-l*k),(-(c+l*.8),z+l*k),w_,a_,-.5,PER)
for S,ch in((1,5),(-1,6)):
    for s0,dirs in((18.5,(228,246)),(29.5,(-52,-68))):
        for a in dirs:a=np.radians(a+r3.uniform(-5,5));l=r3.uniform(9,14);h0=102.;acc[:,ch]+=fold(p,(S*(s0+np.cos(a)),h0+np.sin(a)),(S*(s0+np.cos(a)*l),h0+np.sin(a)*l),r3.uniform(.75,1.05),r3.uniform(.16,.28),r3.uniform(-.7,.9)*S,PER)
# the shirt hangs loose over the hips: long soft folds from the chest down
for i in range(9):
    s0=-PER/2+(i+.5+r3.uniform(-.34,.34))*PER/9;l=r3.uniform(6,12);x=fold(p,(s0,79),(s0+r3.uniform(-1.6,1.6),82+l),r3.uniform(.6,.9),r3.uniform(.10,.20),.3,PER);s1=s0+r3.uniform(-.8,.8);x+=fold(p,(s1,83),(s1+r3.uniform(-1.6,1.6),72),r3.uniform(.6,1.),r3.uniform(.14,.26),-.4,PER);acc[:,0]+=x;acc[:,7]+=.8*x
acc[:,0]+=.35*(acc[:,5]+acc[:,6])+.2*acc[:,1];zt=v[:,2];lo=71.0;acc*=(sm((zt-lo-.2)/1.8)*.8+.2)[:,None];acc*=((1-sm((zt-113)/6))*(1-.45*hard))[:,None];F9[m]=acc
m=np.where(is_('shorts'))[0];v=V[m];s=np.sign(v[:,0]);al=np.arctan2((v[:,0]-11.4*s)*s,-(v[:,1]-.4));acc=np.zeros((len(m),9));q=np.c_[al*9.5,v[:,2]];per=19*np.pi
for i in range(5):c=-per/2+(i+r3.uniform(.2,.8))*per/5;acc[:,8]+=fold(q,(c,r3.uniform(62,67)),(c+r3.uniform(-3,3),r3.uniform(52,55)),r3.uniform(.6,.9),r3.uniform(.2,.32),.6,per)
for a in(-60,-105):a=np.radians(a+r3.uniform(-6,6));acc[:,8]+=fold(q,(-9+np.cos(a)*1.5,64+np.sin(a)*1.5),(-9+np.cos(a)*11,64+np.sin(a)*11),.7,.26,.5,per)
# the leg sits on the roll: soft flat folds above the cuff
for i in range(4):c=-per/2+(i+r3.uniform(.2,.8))*per/4;l=r3.uniform(3.5,6);acc[:,0]+=fold(q,(c-l,58.4+r3.uniform(0,1.5)),(c+l,58.8+r3.uniform(0,2)),.42,.20,-.4,per)
acc[:,0]+=.5*acc[:,8];acc*=(~cu)[:,None];F9[m]=acc;F9=np.clip(F9,-.6,.6)
# ---- to the sheet
k=np.zeros((R,R),bool);k[I[:,0],I[:,1]]=1;dt,(IY,IX_)=nd.distance_transform_edt(~k,return_indices=True);MK=dt<9
def put(v,fill):v=v.reshape(n,-1);o=np.zeros((R,R,v.shape[1]),np.float32);o[I[:,0],I[:,1]]=v;return np.where(MK[...,None],o[IY,IX_],np.array(fill,np.float32))
er=hm*sm((ax-12.3)/1.6)*(V[:,1]>-4)*sm((V[:,2]-134)/2)*sm((147-V[:,2])/1.8);C*=1-(er*.45*sm((.86-np.clip(ao,0,1))/.45))[:,None]*np.array([.75,1,1.05]);AOs=np.clip(ao,0,1);sd_=hm*sm((V[:,2]-138)/3)*sm((V[:,1]+7)/2)*(1-er);AOs=np.maximum(AOs,.74*sd_);AOs=np.where(is_('scalp'),np.maximum(AOs,.66),AOs);soft=hm*sm((-V[:,1]+1)/8.5);ey=soft*np.exp(-(((ax-6.3)/4.0)**2+((V[:,2]-142.9)/3.0)**2)**2);AOs=AOs+(1-AOs)*.45*soft;AOs=AOs+(1-AOs)*np.maximum(.72*ey,.85*RFW);AOs=np.where(is_('band_w','band_r','strap_b'),.35+.65*AOs,AOs);sh=(.62+.38*np.clip(AOs/.92,0,1))
cav=np.clip(-F9[:,0]/.35,0,1);C*=(sh*(1-.18*cav))[:,None]*np.where(sk[:,None],np.array([1,1,1.])+(1-sh)[:,None]*np.array([.24,.02,-.05]),1)
im=put(C,(150,120,100));Image.fromarray(im.clip(0,255).astype(np.uint8)).save('site/a.png')
Wm=nd.gaussian_filter(put(F9[:,1:],0.),(1,1,0));enc=lambda a:np.clip(127.5+a/.6*127.5,0,255).round().astype(np.uint8);half=lambda a:a.reshape(1024,2,1024,2,-1).mean((1,3));e=enc(half(Wm))
for i,c in enumerate(((0,1,2),(3,4,5),(6,7,7))):
    q_=e[...,list(c)].copy()
    if i==2:q_[...,2]=127      # this layer belongs to crunch.py: run it now, a bake empties it
    Image.fromarray(q_).save(f'site/w{i}.png')
hb=nd.gaussian_filter(put(F9[:,0]+hh,0.)[...,0],.6)
# weave of the cloth in the sheet itself: threads of 4 dots, very low
yy,xx=np.mgrid[0:R,0:R];cl=put((is_('tank','shorts'))*1.,0.)[...,0];hb+=cl*.0045*(np.sin(xx*np.pi/1.5)*np.sin(yy*np.pi/1.5))
gy,gx=np.gradient(hb);gy=-gy;TU=Z['TU'];Vv=B['V'];Tt=Z['T'];e1,e2=Vv[Tt[:,1]]-Vv[Tt[:,0]],Vv[Tt[:,2]]-Vv[Tt[:,0]];a,b=TU[:,1]-TU[:,0],TU[:,2]-TU[:,0];Dt=a[:,0]*b[:,1]-a[:,1]*b[:,0];Dt=np.where(np.abs(Dt)<1e-14,1e-14,Dt)[:,None];cu=np.linalg.norm((e1*b[:,1:2]-e2*a[:,1:2])/Dt,axis=1)/R;cv=np.linalg.norm((e2*a[:,:1]-e1*b[:,:1])/Dt,axis=1)/R;sc=put(np.c_[np.clip(cu[Z['t']],.02,1),np.clip(cv[Z['t']],.02,1)],(.11,.11))
nx,ny=np.clip(-gx/sc[...,0],-1.6,1.6),np.clip(-gy/sc[...,1],-1.6,1.6);N=np.stack([nx,ny,np.ones_like(nx)],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);Image.fromarray(((N+1)*127.5).round().astype(np.uint8)).save('site/n.png')
Image.fromarray((put(RO,.8)[...,0].clip(0,1)*255).astype(np.uint8)).resize((1024,1024),Image.BOX).save('site/r.png')
print('painted')
