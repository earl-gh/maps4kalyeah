import json,numpy as np
from geo_ import *
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as nd
from scipy.spatial import cKDTree
R=2048;Z=np.load('ras.npz');B=np.load('body.npz');nm=[str(x) for x in B['parts']];of=dict(zip(nm,B['of']));I=Z['I'].astype(int);P=Z['part'];V=Z['pos'].astype(float);nr=Z['nr'].astype(float);ao=Z['ao'].astype(float);n=len(P);HD=np.load('head.npz');is_=lambda *a:np.isin(P,[nm.index(x) for x in a])
rng=np.random.default_rng(7);noi=lambda s,q:(lambda a:(a-a.mean())/a.std())(sum(np.sin(q@(rng.normal(size=3)/s)+rng.uniform(0,6.3)) for _ in range(9)))
D=json.load(open('site/jumong.json'));H=dict(zip(D['names'],np.array(D['H'],float)))
T=Z['T'][Z['t']];w=Z['w'].astype(float);bas=np.c_[w];pv=lambda A:(A[T]*w).sum(1)
C=np.zeros((n,3));hh=np.zeros(n);RO=np.full(n,.85);SK=np.array([170,121,82.])
# ---- skin: one warm brown, redder where blood is near, darker outside of the arms, calm noise
sk=is_('head','arm_l','arm_r','leg','chest','side');v=V[sk];c=SK*(1+.022*noi(6,v)+.006*noi(1.6,v))[:,None];C[sk]=c;RO[sk]=.60;hh[sk]=.003*noi(.10,v)*0
# collar bones and the small hollow between them, soft, as on his sheet
cb=is_('chest','head');q_=V[cb];X_=np.abs(q_[:,0]);zc_=np.interp(X_,[1.2,3,5.5,8,11],[117.2,117.5,118.6,120.2,121.6]);m_=sm((X_-1.0)/1.2)*sm((11.5-X_)/3)*sm((-q_[:,1]-1.0)/2.);d_=q_[:,2]-zc_
sh_=-.16*np.exp(-((d_+.95)/.62)**2)*m_+.07*np.exp(-((d_-.15)/.5)**2)*m_-.15*np.exp(-(q_[:,0]/1.0)**2-((q_[:,2]-117.6)/1.0)**2)*sm((-q_[:,1]-4)/2)
C[cb]*=1+sh_[:,None]*np.array([.8,1.,1.1]);hh[cb]+=.16*np.exp(-(d_/.75)**2)*m_-.10*np.exp(-(q_[:,0]/.9)**2-((q_[:,2]-117.6)/1.0)**2)*sm((-q_[:,1]-4)/2)
# his own colors: the skin of the face is read from the ORIGINAL texture at the nearest point of the original model. Mouth, brows and eyes are filled from around, their lines come after
from fit import OV as OV0,OT as OT0,Z as Z0
def bake(q,k=16):
    A=np.asarray(Image.open('../h12/characters/C02_Jumong/textures/T_C02_Jumong_Albedo.png').convert('RGB')).astype(float);A=nd.uniform_filter(A,(3,3,1));T0=np.load('old_parts.npz')['skin'];key={tuple(t):i for i,t in enumerate(OT0)};ti=np.array([key[tuple(t)] for t in T0]);U=Z0['uv0'][Z0['T0']][ti];a,b,c=(OV0[T0[:,i]] for i in range(3));best=np.full(len(q),1e9);out=np.zeros((len(q),3));ix=cKDTree((a+b+c)/3).query(q,k=k)[1]
    for j in range(k):
        i=ix[:,j];p0,e1,e2,w_=a[i],b[i]-a[i],c[i]-a[i],q-a[i];d11,d12,d22,w1,w2=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1),(w_*e1).sum(1),(w_*e2).sum(1);D_=np.maximum(d11*d22-d12*d12,1e-12);v_=np.clip((d22*w1-d12*w2)/D_,0,1);u_=np.clip((d11*w2-d12*w1)/D_,0,1);s_=np.maximum(v_+u_,1);v_,u_=v_/s_,u_/s_;d=((p0+e1*v_[:,None]+e2*u_[:,None]-q)**2).sum(1);m=d<best;best[m]=d[m];uv=U[i,0]*(1-v_-u_)[:,None]+U[i,1]*v_[:,None]+U[i,2]*u_[:,None];h,wd=A.shape[:2];o=A[np.clip(((1-uv[:,1])*h).astype(int),0,h-1),np.clip((uv[:,0]*wd).astype(int),0,wd-1)];out[m]=o[m]
    return out,np.sqrt(best)
fm=np.where(is_('head')&(V[:,2]>120)&(V[:,2]<148.5)&(V[:,1]<4))[0];vf=V[fm];c1,d1=bake(vf);c2,d2=bake(vf*[-1,1,1]);ok1,ok2=((d<1.1)&(c[:,0]>118)&(c[:,0]-c[:,2]>38) for c,d in((c1,d1),(c2,d2)));fx=np.abs(vf[:,0])
hole=(fx<7.6)&(vf[:,2]>129.9)&(vf[:,2]<134.1)|(fx>1.0)&(fx<10.6)&(vf[:,2]>138.4)&(vf[:,2]<147)&(vf[:,1]<-6)|(vf[:,2]>146);hole|=(vf[:,2]>116)&(vf[:,2]<129)&(vf[:,1]>-4.5);hole|=(fx>7.7)&(vf[:,2]>126)&(vf[:,2]<147);ok1&=~hole;ok2&=~hole;w1,w2=ok1*1.,ok2*1.;cc=(c1*w1[:,None]+c2*w2[:,None])/np.maximum(w1+w2,1)[:,None];ok=(w1+w2)>0
g=np.where(ok&~((fx<3.)&(vf[:,2]>133.6)&(vf[:,2]<136.2))&~((fx<8.5)&((np.abs(vf[:,2]-129.4)<.5)|(np.abs(vf[:,2]-138.1)<.3))))[0];g=g[::max(1,len(g)//40000)];cc=cc*(SK/np.array([184,126,95.]));dd,ii=cKDTree(vf[g]).query(vf,k=24);wt=1/(dd+.6)**1.8;fill=(cc[g][ii]*wt[...,None]).sum(1)/wt.sum(1)[:,None];hd=cKDTree(vf[hole][::7]).query(vf)[0];sw=(sm((hd-.1)/1.3)*np.where((fx<2.8)&(vf[:,2]>133.9)&(vf[:,2]<136),sm((vf[:,2]-133.9)/.8),1))[:,None];cc=np.where(ok[:,None],fill*(1-sw)+(.25*fill+.75*cc)*sw,fill)
k=(sm((vf[:,2]-121)/5)*sm((3.5-vf[:,1])/4)*sm((13.2-fx)/2))[:,None];C[fm]=C[fm]*(1-k)+cc*k;BK=np.zeros(n);BK[fm]=k[:,0];print('face color from the original',round(float(ok.mean()),2),'mean',cc[fx<9].mean(0).round())
red=np.zeros(n)
for q in 'lr':
    red+=.5*np.exp(-(np.linalg.norm(V-(H['calf_'+q]+[0,-5,0]),axis=1)/3.2)**2)*is_('leg');e=H['lowerarm_'+q];bk=nz(nz(e-H['upperarm_'+q])-nz(H['hand_'+q]-e));red+=.6*np.exp(-(np.linalg.norm(V-(e+bk*4),axis=1)/2.6)**2)*is_('arm_'+q)
# ---- hands: knuckles, folds, palms, nails
HK=D['K']['hand'];KH=1.08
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
        J=JJ[f];fg=(own==k)&(DD[:,k]<1.45);Dd=[nz(J[i+1]-J[i]) for i in range(3)];dor=np.array(HK['UP'][f][2]);nl=nn@M;sd=np.cross(Dd[2],dor);x=(L-J[2])@Dd[2];y=(L-J[2])@sd;e_=x[fg].max()
        for p_,dj,ud in((J[1],nz(Dd[0]+Dd[1]),HK['UP'][f][1]),(J[2],nz(Dd[1]+Dd[2]),HK['UP'][f][2])):
            a_=(L-p_)@dj;top=sm((nl@np.array(ud)-.1)/.5)*fg;bot=sm((-(nl@np.array(ud))-.1)/.5)*fg;red[m]+=.55*np.exp(-(a_/.55)**2)*top;hh[m]+=-.010*np.cos(a_*2*np.pi/.28)*np.exp(-(a_/.36)**2)*top-.045*np.exp(-(a_/.075)**2)*bot
        if f!='thumb':red[m]+=.4*np.exp(-(np.linalg.norm(L-J[0],axis=1)/1.3)**2)*sm((nn@up-.2)/.5)
        red[m]+=.5*sm((x/e_-.45)/.5)*fg
        hw=(.46 if f=='thumb' else .37 if f!='pinky' else .31)*KH;x0,x1=e_*.42,e_*.93;xc,hl=(x0+x1)/2,(x1-x0)/2;kk=(np.abs(y/hw)**2.6+np.abs((x-xc)/hl)**2.6)**(1/2.6);ds=(1-kk)*hw;on_=sm((nl@dor-.02)/.22)*fg;na=(sm(ds/.11+.5)*on_)[:,None];ri=np.exp(-((ds+.05)/.06)**2)*on_
        moon=sm((x0+.17-x)/.12)[:,None];fre=sm((x-(x1-.10))/.11)[:,None];ca=np.array([214,150,122.])*(1-moon*.5)+np.array([228,184,162.])*moon*.5;ca=ca*(1-fre)+np.array([232,200,180.])*fre;C[m]=C[m]*(1-na)+ca*na;red[m]*=1-na[:,0];hh[m]+=.035*na[:,0]-.05*ri*(1-na[:,0]*.5);C[m]*=(1-.16*ri*(1-na[:,0]))[:,None];RO[m]=RO[m]*(1-na[:,0])+.36*na[:,0]
# ---- face
W=HD['V'];tag=np.array([str(t) for t in HD['tag']]);ht=[str(t) for t in np.load('../n43/base.npz')['htag']];row=np.array([int(t.split(',')[1]) if ',' in t else -1 for t in ht]);hm=is_('head');h0=of['head']
at=lambda A:(lambda f:pv(f))(np.r_[np.zeros(h0),A,np.zeros(len(B['V'])-h0-len(A))]);ax=np.abs(V[:,0]);fr=hm&(V[:,1]<-6)
blush=np.exp(-(((ax-6.9)/3.0)**2+((V[:,2]-136.9)/1.9)**2))*fr*.85+np.exp(-((ax/2.2)**2+((V[:,2]-136.9)/1.5)**2))*fr*.75+is_('head')*(ax>10.8)*(V[:,2]>132)*.55*(V[:,1]>-4)
red+=blush*(1-.85*BK);C[sk]*=1-np.clip(red[sk],0,1)[:,None]*np.array([0,.09,.10])
# lips: mouth rows, soft edge; the line between the lips
mr=at(((tag=='mouth')*1.));mu=np.where(fr&(mr>.02))[0];rows=sorted(set(row[tag=='mouth']));zl=np.median(W[(tag=='mouth')&(row==max(rows)),2]);wd=np.abs(W[tag=='mouth',0]).max()
x=ax/wd;zc_=lambda x:zl-.02-.30*np.clip(x,0,1)**1.25*0;up=V[:,2]-zl;top=.74*(1-np.clip(x/.93,0,1)**2.0)*(1-.18*np.exp(-(V[:,0]/.45)**2));bot=.98*(1-np.clip(x/.90,0,1)**2.0)
k=np.where(up>0,sm((top-up)/.32),sm((bot+up)/.38))*fr*(V[:,1]<-9)*sm((1.0-x)/.10);LP=np.where((up>0)[:,None],np.array([160,97,76.]),np.array([176,107,86.]));C=C*(1-.55*k[:,None])+LP*.55*k[:,None];RO=np.where(k>.3,.45,RO)
# inside of the lips is dark where the surface turns in
inn=at(((tag=='mouth')&(row>=max(rows)-0))*1.);k=(sm((inn-.55)/.4)*fr*sm((.97-x)/.12))[:,None];C=C*(1-k)+np.array([112,62,50.])*k
k=(np.exp(-((ax-wd*.97)/.42)**2-((V[:,2]-zl+.02)/.30)**2)*fr*(V[:,1]<-8)*.22)[:,None];C=C*(1-k)+np.array([122,70,54.])*k;RO=np.where(k[:,0]>.15,.75,RO)
# nostrils and the shade under the nose
no=np.sqrt(((ax-.92)/.55)**2+((V[:,2]-134.85)/.30)**2);k=((1-sm((no-.4)/.8))*sm((-nr[:,2]+.10)/.3)*fr*(V[:,1]<-13))[:,None];C=C*(1-.75*k)+np.array([112,64,46.])*.75*k
k=(np.exp(-((np.hypot(ax-1.72,(V[:,2]-135.25)*.95)-.80)/.22)**2)*sm((ax-1.8)/.5)*sm((136.0-V[:,2])/.8)*fr*(V[:,1]<-11)*.42+np.exp(-(ax/1.9)**4-((V[:,2]-134.55)/.42)**2)*fr*(V[:,1]<-12)*.42)[:,None];C=C*(1-k)+np.array([128,76,56.])*k
# brows: level and calm, full at the inside, thin at the end. Hairs along the brow
bx=(ax-1.95)/(9.1-1.95);zb=144.0+.32*np.sin(np.clip(bx,0,1)*np.pi*.75)-1.45*np.clip(bx-.30,0,1)**1.35*1.35;th=np.interp(bx,[0,.10,.35,.7,1],[.50,.74,.74,.46,.06]);d=V[:,2]-zb;k=sm((th-np.abs(d))/.30+.45)*sm((bx+.05-.16*np.abs(d+.15)**1.5)/.16)*sm((1.02-bx)/.06)*fr
hair=.5+.5*np.sin(d*9+ax*5+1.2*np.sin(ax*3));C=C*(1-.94*k[:,None])+(np.array([82,61,51.])*(.95+.10*hair)[:,None])*.94*k[:,None];RO=np.where(k>.4,.8,RO)
# ---- the painted face of the character sheet goes on through the front camera; it replaces all of the lines above
import refface as RFF
xz=np.where(is_('head')&(V[:,1]<-3)&(V[:,2]>125)&(V[:,2]<149))[0];mid=sm((6.6-np.abs(V[xz,0]))/1.5);jw=(sm((V[xz,2]-124.5)/4)*sm((-V[xz,1]-3)/4))[:,None];C[xz]*=1-jw*np.array([.09,.13,.15]);w_=np.maximum(sm((-nr[xz,1]+.05)/.42),mid)*sm((RFF.outline(V[xz,2])-.35-np.abs(V[xz,0]))/1.5)*sm((V[xz,2]-126.2)/1.1);C[xz]=C[xz]*(1-w_[:,None])+RFF.sample(V[xz,0],V[xz,2])*w_[:,None];RFW=np.zeros(n);RFW[xz]=w_
k=(.75*sm((inn-.55)/.4)*fr*sm((1.0-ax/wd)/.12))[:,None];C=C*(1-k)+np.array([98,56,36.])*k
# lids: lash line grows to the outer corner, a soft crease above
for sx,q in((1,'l'),(-1,'r')):
    m=np.where(tag=='eye'+q)[0];ed=m[row[m]==3];c0=HD['CJ']*[sx,1,1];an=np.arctan2(W[ed,2]-c0[2],(W[ed,0]-c0[0])*sx);o=np.argsort(an);E=W[ed][o];E=np.r_[E,E[:1]];S=np.concatenate([E[i]+(E[i+1]-E[i])*np.linspace(0,1,12,False)[:,None] for i in range(len(E)-1)]);j=np.where(fr&(V[:,0]*sx>1.5)&(ax<10.2)&(np.abs(V[:,2]-140.5)<3.6))[0];dd,ii=cKDTree(S).query(V[j]);s=S[ii];upp=sm((s[:,2]-139.75-.11*(s[:,0]*sx-5.8))/.35);xo=np.clip((s[:,0]*sx-5.8)/2.9,-1,1)
    ball=at(((tag=='ball'+q)*1.))[j]>.5;wl=.27+.12*np.clip(xo,-.6,1);k=(sm((wl-dd)/.26+.5)*upp*(~ball)*sm((1.16-xo)/.2))[:,None];C[j]=C[j]*(1-k)+np.array([52,33,23.])*k;k=(sm((.13-dd)/.12+.3)*(1-upp)*(~ball)*.45)[:,None];C[j]=C[j]*(1-k)+np.array([132,82,62.])*k
    k=(np.exp(-((dd-.95)/.16)**2)*upp*(~ball)*(V[j,2]>s[:,2])*sm((1.02-np.abs(xo))/.25)*.0)[:,None];C[j]*=1-k*np.array([.9,1,1.]);k=(np.exp(-(dd/1.5)**2)*(~ball)*.0)[:,None];C[j]*=1-k*np.array([.8,1,1])
    # eye ball: white with a shade of the lid, warm brown iris, dark ring, two lights
    e=j[ball];r=nz(V[e]-c0);RR=float(HD['RJ']);x_,zz=r[:,0]*RR,r[:,2]*RR;ro=np.where(r[:,1]<0,np.hypot(x_,zz),3);an=np.arctan2(zz,x_);ec=np.array([186,172,156.])*np.ones((len(e),1));ec*=(1-.62*sm((zz+.15)/1.05)-.30*sm((ro-1.55)/1.3))[:,None]*np.array([1,.985,.97]);IR=1.48;fib=.5+.5*np.sin(an*25+2.1*np.sin(an*7));g=np.clip((zz+IR)/(2*IR),0,1)[:,None];ic=np.array([104,76,28.])*(1-g)+np.array([42,33,14.])*g;ic*=(.92+.14*fib*np.clip(ro/IR,0,1))[:,None];ic*=1-.42*sm((ro-1.22)/.30)[:,None];ic*=1-.60*sm((.88-ro)/.55)[:,None];ec=ec+(np.array([168,108,82.])-ec)*(.75*sm((-x_*np.sign(c0[0])-2.05)/.45))[:,None];k=sm((IR-ro)/.16)[:,None];ec=ec*(1-k)+ic*k
    for hx,hz,hr,am in((-.44,.30,.19,.92),(.50,-.62,.10,.10)):k=sm((hr-np.hypot(x_-hx,zz-hz))/.07)[:,None]*am;ec=ec*(1-k)+np.array([246,238,216.])*k
    C[e]=ec;RO[e]=.25;ao[e]=1
# ---- cloth
A=np.arctan2(V[:,0],-(V[:,1]-.4))
weave=lambda u,v_,p:.5*np.sin(u*2*np.pi/p)*np.sin(v_*2*np.pi/p)
m=is_('tank');C[m]=np.array([76,77,79.])*(1+.020*noi(5,V[m])+.012*noi(.5,V[m]))[:,None];RO[m]=.93
m=is_('shorts');z=V[m,2];s=np.sign(V[m,0]);al=np.arctan2((V[m,0]-11.6*s)*s,-(V[m,1]+2.3));c=np.array([130,130,136.])*(1+.022*noi(5,V[m])+.012*noi(.5,V[m]))[:,None];lz=51.4+.5*np.cos(al*2)+2.3*np.clip(1-np.abs(al-np.pi/2)/.26,0,1);hem=sm((lz+1.55-z)/.12+.5)[:,None];c=c*(1-hem)+np.array([116,134,152.])*hem;st=np.exp(-((z-lz-1.75)/.07)**2)*(.5+.5*np.sign(np.sin(al*46)));c*=(1+.28*st)[:,None];ss=np.exp(-((np.abs(al)-np.pi/2)/.012)**2)*(z<66);c*=(1-.16*ss)[:,None];C[m]=c;RO[m]=.9;hh[m]+=-.05*np.exp(-((z-lz-1.6)/.10)**2)-.05*ss
m=is_('wrist');W0,E0=H['hand_l'],H['lowerarm_l'];u=(V[m]-E0)@nz(W0-E0);e_2=nz(np.cross(W0-E0,[0,1.,0]));e_3=nz(np.cross(W0-E0,e_2));an_=np.arctan2((V[m]-E0)@e_3,(V[m]-E0)@e_2)*3.4;lo_=np.sin(u*2*np.pi/.34+.8*np.sin(an_*2.1))*np.sin(an_*2*np.pi/.40+.9*np.sin(u*3.3));C[m]=np.array([35,35,38.])*(1+.05*noi(.5,V[m])+.22*lo_)[:,None];RO[m]=1.;hh[m]+=.045*lo_
m=np.where(is_('bracelets'))[0];fb=T[m].min(1)-of['bracelets'];C[m]=np.array([[214,52,46.],[238,190,44.],[52,118,196.]])[np.clip(fb//192,0,2)];C[m]*=(1+.07*noi(.9,V[m])+.03*noi(.2,V[m]))[:,None];RO[m]=.72
# bandana: black cotton, small white dots in rows, a thin white line near both edges
from hair import bandc,foldz,BN,BR
m=np.where(is_('band'))[0];vb=T[m].max(1)-of['band'];a=np.arctan2(V[m,0],-(V[m,1]-.8));zc,hf=bandc(a);kf=(V[m,2]-zc)/hf;ring=vb<BN*BR
# the square cloth lies folded from corner to corner, so its print stands at a slant and every fold cuts it. Plain dark cotton, few small paisley drops,
# the printed border of the square crosses at both temples and again before the knot, as on the character sheet. My own drawing
def cloth_print():
    S=64;W_,H_=96.,16.;im=Image.new('L',(int(W_*S),int(H_*S)),0);dr=ImageDraw.Draw(im);rg=np.random.default_rng(11);pt=lambda P:[(float(((x+W_/2)%W_ if 0 else x+W_/2)*S),float((H_/2-y)*S)) for x,y in P]
    def drop(ox,oy,R_,flip,tilt,dots=False):
        t=np.linspace(0,2*np.pi,70);c,s_=np.cos(tilt),np.sin(tilt)
        def pl(k):
            y=np.cos(t);x=np.sin(t)*np.abs(np.sin(t/2))**1.35*.92;y=y*np.where(y>0,1.6,1.)*k*R_;x=(x*k*R_*1.05+.19*np.clip(y/R_,0,2)**2*R_)*flip;return pt(np.c_[ox+x*c-y*s_,oy+x*s_+y*c])
        for k,f in((1.,225),(.84,0),(.66,215),(.5,0)):dr.polygon(pl(k),fill=f)
        for u,v,r in((0,-.10,.17),(.03,.42,.12)):p=pt([(ox+(u*flip*c-v*s_)*R_,oy+(u*flip*s_+v*c)*R_)])[0];r*=R_*S;dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=225)
    for i,x in enumerate(np.arange(-45.6,47,4.8)):
        for j,y in enumerate(np.arange(-7.2,8,3.7)):drop(x+2.4*(j%2)+rg.uniform(-.3,.3),y+rg.uniform(-.1,.1),.66,(-1)**(i+j),rg.uniform(-.5,.5)+(np.pi if rg.random()<.4 else 0))
    def border(x0,sl,wd):      # a strip of the border: x0 where it crosses the middle line, sl its slant
        d=np.array([np.cos(sl),np.sin(sl)]);q=np.array([-d[1],d[0]]);P=lambda t,e:np.array([x0,0])+d*t+q*e;box=[P(-14,-wd),P(14,-wd),P(14,wd),P(-14,wd)];dr.polygon(pt(box),fill=0)
        for e,w,f in((-wd,.07,225),(-wd+.24,.04,190),(wd,.07,225),(wd-.24,.04,190),(-.30*wd,.04,190),(.34*wd,.04,190)):dr.line(pt([P(-14,e),P(14,e)]),fill=f,width=max(2,int(w*S)))
        for t in np.arange(-14,14,.8):
            p=pt([P(t,-.63*wd)])[0];r=.16*S;dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],outline=225,width=4)
            dr.line(pt([P(t,.45*wd),P(t+.25,.62*wd),P(t+.5,.45*wd)]),fill=210,width=4)
        for t in np.arange(-13,14,1.75):drop(*P(t,.02*wd),.27*wd,1,sl+np.pi/2*(1 if int(t*4)%2 else -1))
    for s in(1,-1):border(s*7.2,s*.80,1.55);border(s*12.6,-s*.86,1.55);border(s*31.5,s*.92,1.5);border(s*37.5,-s*.75,1.5)
    im.resize((1536,256)).save('tile.png');return nd.gaussian_filter(np.asarray(im).astype(float)/255,2.2),S,W_,H_
TL,TS,TW_,TH=cloth_print()
ua=a*46/np.pi;s1,s2=foldz(a);y=kf*2.75;lay=np.where(kf<s1+.02,0,np.where(kf<s2+.02,1,2));du=np.choose(lay,[0.,-2.5,2.1]);dv=np.choose(lay,[1.9,0.,2.0]);sl_=np.choose(lay,[0.,.03,-.03])
def look(u,v):return nd.map_coordinates(TL,[(TH/2-v)*TS,(np.clip(u,-47.5,47.5)+TW_/2)*TS],order=1,mode='nearest')
pr_=look((ua+du+48)%96-48,y+dv+sl_*ua*.25)
q=V[m]-[0,14.5,143.6];pr_=np.where(ring,pr_,look((q[:,0]*1.0+q[:,2]*.7+6.2),q[:,2]*.8-q[:,0]*.5+1.));pr_*=.55+.45*sm(noi(.45,V[m])*.5+.75)
# creases: soft lines that wander along the band and run together at the knot; dark under every fold edge
bk=np.exp(-((np.pi-np.abs(a))/.62)**2);cr=np.zeros(len(m))
for i in range(9):
    z0=-.92+i*.225;w=.035+.02*(i%3);p=z0+.07*np.sin(a*(2+i%3)+i*1.9)+.05*np.sin(5*a+i);on_=sm(.55+.6*np.sin(a*(1.5+.5*(i%4))+i*2.3)+bk);cr+=np.exp(-((kf-p)/w)**2)*on_*(.35+.9*bk)
ed=np.exp(-(((kf-s1-.05)/.045))**2)*(kf>s1)+np.exp(-(((kf-s2-.05)/.045))**2)*(kf>s2);rol=np.exp(-((kf-s1+.05)/.05)**2)+np.exp(-((kf-s2+.05)/.05)**2)
kq=V[m]-np.array([0,V[m][~ring][:,1].mean(),142.7]);kr=.5+.5*np.sin((kq[:,2]*.83+kq[:,0]*.55)*5.2);cr=np.where(ring,cr,kr*.45);ed=np.where(ring,ed,0);rol=np.where(ring,rol,0)
c=np.array([43,46,52.])*(1+.05*noi(.7,V[m])-.34*np.clip(cr,0,1)-.55*ed+.20*rol)[:,None];k=np.clip(pr_*1.35,0,.95)*(1-.35*np.clip(cr,0,1));C[m]=c*(1-k[:,None])+np.array([205,208,210.])*k[:,None];hh[m]+=-.085*np.clip(cr,0,1.3);RO[m]=.92
soft=lambda r,d:sm((r-d)/.10+.5)
m=is_('sole_l','sole_r');C[m]=np.array([150,147,139.])*(1+.04*noi(1.2,V[m]))[:,None]*(1-.18*(nr[m,2]>.6))[:,None];RO[m]=.85
m=is_('strap');C[m]=np.array([66,57,52.])*(1+.03*noi(.8,V[m]))[:,None];RO[m]=.7
# ---- folds, the same nine sets as on the first hero: always, belly, back, twist both ways, pull of both arms, hips
# cotton jersey is about a millimetre thick: it cannot fold tightly. A fold is 4 to 7 cm wide and there are few of them. Many narrow lines look like silk or foil
WIDE=2.5
def fold(p,a,b,w,amp,bow=0.,per=None):
    a,b=np.array(a,float),np.array(b,float);q=p-a;w=w*WIDE*1.15;amp=amp*1.25
    if per:q[:,0]=(q[:,0]+per/2)%per-per/2
    d=b-a;L=np.linalg.norm(d);d/=L;t=q@d/L;s=q@np.array([-d[1],d[0]])-bow*4*t*(1-t);k=np.exp(-(s/w)**2)-.55*np.exp(-((s-1.55*w)/(.8*w))**2)-.25*np.exp(-((s+1.6*w)/(.9*w))**2);return amp*k*sm(t/.22)*sm((1-t)/.45)
F9=np.zeros((n,9));r3=np.random.default_rng(3);m=np.where(is_('tank'))[0];v=V[m];ph=A[m];K_=15.5;PER=2*np.pi*K_;p=np.c_[ph*K_,v[:,2]];acc=np.zeros((len(m),9))
for r,z in enumerate((93.5,100.5)):
    for j in range(2):c=(-1)**(r+j)*r3.uniform(3.,11.);l=r3.uniform(3.5,7.5);t_=r3.uniform(.4,2.6)*np.sign(c);acc[:,1]+=fold(p,(c-l,z-t_),(c+l,z+t_),r3.uniform(.7,1.2),r3.uniform(.16,.34),-.7,PER);c=PER/2+(-1)**(r+j)*r3.uniform(1.5,6.5);acc[:,2]+=fold(p,(c-l,z+.9),(c+l,z+r3.uniform(.2,1.6)),r3.uniform(.55,.8),r3.uniform(.25,.4),-.9,PER)
for r,s0 in enumerate(np.arange(-PER/2,PER/2,PER/4)+r3.uniform(-3,3,4)):
    for j in range(1):z=97+j*10.5+r3.uniform(-3,3);l=r3.uniform(5,11);k=r3.uniform(.45,1.05);w_,a_=r3.uniform(.75,1.5),r3.uniform(.22,.5);c=s0+r3.uniform(-4.2,4.2)+j*3.5;acc[:,3]+=fold(p,(c-l*.8,z-l*k),(c+l*.8,z+l*k),w_,a_,.5,PER);acc[:,4]+=fold(p,(-(c-l*.8),z-l*k),(-(c+l*.8),z+l*k),w_,a_,-.5,PER)
for S,ch in((1,5),(-1,6)):
    for s0,dirs in((18.5,(228,246)),(29.5,(-52,-68))):
        for a in dirs:a=np.radians(a+r3.uniform(-5,5));l=r3.uniform(9,14);h0=103.5;acc[:,ch]+=fold(p,(S*(s0+np.cos(a)),h0+np.sin(a)),(S*(s0+np.cos(a)*l),h0+np.sin(a)*l),r3.uniform(.75,1.05),r3.uniform(.16,.28),r3.uniform(-.7,.9)*S,PER)
# the rope gathers the cloth: short upright folds above and under it, always there; they grow with the hips
for i in range(9):
    s0=-PER/2+(i+.5+r3.uniform(-.34,.34))*PER/9;l=r3.uniform(6,12);x=fold(p,(s0,88.9),(s0+r3.uniform(-1.2,1.2),88.9+l),r3.uniform(.5,.8),r3.uniform(.14,.26),.3,PER);s1=s0+r3.uniform(-.8,.8);x+=fold(p,(s1,87.1),(s1+r3.uniform(-1.6,1.6),87.1-l*1.7),r3.uniform(.5,.9),r3.uniform(.18,.34),-.4,PER);acc[:,0]+=x;acc[:,7]+=.8*x
acc[:,0]+=.35*(acc[:,5]+acc[:,6])+.2*acc[:,1];zt=v[:,2];lo=66.3;acc*=(sm((zt-lo-.2)/1.8)*.8+.2)[:,None];acc*=(1-sm((zt-112)/6))[:,None];F9[m]=acc
# hems: neck, arms and bottom are rolled and stitched
TV=B['V'][of['tank']:of['tank']+1004];TF=B['F'][B['FP']==nm.index('tank')]-of['tank'];TF=TF[(TF<1004).all(1)];import collections;E=collections.Counter(tuple(sorted(e)) for f in TF for e in zip(f,np.roll(f,-1)));bd=[e for e,c in E.items() if c==1];S=np.concatenate([TV[a]+(TV[b]-TV[a])*np.linspace(0,1,14)[:,None] for a,b in bd]);dd=cKDTree(S).query(v)[0];wd=np.where(v[:,2]<75,1.6,1.05);hh[m]+=-.10*np.exp(-((dd-wd)/.11)**2)+.05*sm((wd-dd)/.3);C[m]*=(1-.10*np.exp(-((dd-wd)/.10)**2))[:,None]
m=np.where(is_('shorts'))[0];v=V[m];s=np.sign(v[:,0]);al=np.arctan2((v[:,0]-11.6*s)*s,-(v[:,1]+2.3));acc=np.zeros((len(m),9));q=np.c_[al*9.5,v[:,2]];per=19*np.pi
for i in range(5):c=-per/2+(i+r3.uniform(.2,.8))*per/5;acc[:,8]+=fold(q,(c,r3.uniform(66,70)),(c+r3.uniform(-3,3),r3.uniform(53,57)),r3.uniform(.7,1.1),r3.uniform(.2,.34),.6,per)
for a in(-60,-105):a=np.radians(a+r3.uniform(-6,6));acc[:,8]+=fold(q,(-9+np.cos(a)*1.5,67+np.sin(a)*1.5),(-9+np.cos(a)*13,67+np.sin(a)*13),.8,.26,.5,per)
acc[:,0]=.55*acc[:,8];F9[m]=acc;F9=np.clip(F9,-.6,.6)
# ---- to the sheet
k=np.zeros((R,R),bool);k[I[:,0],I[:,1]]=1;dt,(IY,IX_)=nd.distance_transform_edt(~k,return_indices=True);MK=dt<9
def put(v,fill):v=v.reshape(n,-1);o=np.zeros((R,R,v.shape[1]),np.float32);o[I[:,0],I[:,1]]=v;return np.where(MK[...,None],o[IY,IX_],np.array(fill,np.float32))
er=is_('head')&(np.abs(V[:,0])>10.6)&(V[:,1]>-5.5)&(V[:,2]>130)&(V[:,2]<143);C*=1-(er*.50*sm((.86-np.clip(ao,0,1))/.45))[:,None]*np.array([.75,1,1.05]);AOs=np.clip(ao,0,1);soft=is_('head')&(V[:,1]<-8);ey=soft*np.exp(-(((ax-5.2)/3.4)**2+((V[:,2]-141.4)/2.6)**2)**2);AOs=np.where(soft,.45+.55*AOs,AOs);AOs=AOs+(1-AOs)*np.maximum(.72*ey,.85*RFW);sh=(.60+.40*np.clip(AOs/.92,0,1))
cav=np.clip(-F9[:,0]/.35,0,1);C*=(sh*(1-.18*cav))[:,None]*np.where(sk[:,None],np.array([1,1,1.])+(1-sh)[:,None]*np.array([.28,.02,-.05]),1)
im=put(C,(150,120,100));Image.fromarray(im.clip(0,255).astype(np.uint8)).save('site/a.png')
Wm=nd.gaussian_filter(put(F9[:,1:],0.),(1,1,0));enc=lambda a:np.clip(127.5+a/.6*127.5,0,255).round().astype(np.uint8);half=lambda a:a.reshape(1024,2,1024,2,-1).mean((1,3));e=enc(half(Wm))
for i,c in enumerate(((0,1,2),(3,4,5),(6,7,7))):
    q_=e[...,list(c)].copy()
    if i==2:q_[...,2]=127      # this layer belongs to crunch.py: run it now, a bake empties it
    Image.fromarray(q_).save(f'site/w{i}.png')
hb=nd.gaussian_filter(put(F9[:,0]+hh,0.)[...,0],.6)
# weave of the cloth in the sheet itself: threads of 4 dots, very low
yy,xx=np.mgrid[0:R,0:R];cl=put((is_('tank','shorts','band'))*1.,0.)[...,0];hb+=cl*.0045*(np.sin(xx*np.pi/1.5)*np.sin(yy*np.pi/1.5))
gy,gx=np.gradient(hb);gy=-gy;TU=Z['TU'];Vv=B['V'];Tt=Z['T'];e1,e2=Vv[Tt[:,1]]-Vv[Tt[:,0]],Vv[Tt[:,2]]-Vv[Tt[:,0]];a,b=TU[:,1]-TU[:,0],TU[:,2]-TU[:,0];Dt=a[:,0]*b[:,1]-a[:,1]*b[:,0];Dt=np.where(np.abs(Dt)<1e-14,1e-14,Dt)[:,None];cu=np.linalg.norm((e1*b[:,1:2]-e2*a[:,1:2])/Dt,axis=1)/R;cv=np.linalg.norm((e2*a[:,:1]-e1*b[:,:1])/Dt,axis=1)/R;sc=put(np.c_[np.clip(cu[Z['t']],.02,1),np.clip(cv[Z['t']],.02,1)],(.11,.11))
nx,ny=np.clip(-gx/sc[...,0],-1.6,1.6),np.clip(-gy/sc[...,1],-1.6,1.6);N=np.stack([nx,ny,np.ones_like(nx)],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);Image.fromarray(((N+1)*127.5).round().astype(np.uint8)).save('site/n.png')
Image.fromarray((put(RO,.8)[...,0].clip(0,1)*255).astype(np.uint8)).resize((1024,1024),Image.BOX).save('site/r.png')
import subprocess
# the towel has its own picture: towelp.py
print('painted')
