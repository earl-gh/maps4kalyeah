"""writes the paint scripts of Jopay from the ones of hero 3: same skin, hands and folds, his own face, shirt and pants"""
s=open('../ing/painti.py').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:100]);s=s.replace(a,b)
def cut(a,b,new):
    global s
    i=s.index(a);j=s.index(b,i+1);s=s[:i]+new+s[j:]
r("site/inggo.json","site/jopay.json");r("SK=np.array([168,114,72.])","SK=np.array([168,117,72.])")
r("q_=V[cb];X_=np.abs(q_[:,0]);","q_=V[cb]-[0,0,1.9];X_=np.abs(q_[:,0]);")
r("KH=1.30","KH=D['K']['hand']['K']['index'][0] and float(np.linalg.norm(H['middle_01_l']-H['hand_l'])/7.2)" if 0 else "KH=1.36")
# face: heights and widths of the clean head in the size of hero 3, so the soft tones sit in the same places
r("fr=hm&(V[:,1]<-6)","fr=hm&(V[:,1]<-6);Zf=137.5+(V[:,2]-142.2)/np.where(V[:,2]<142.2,1.13,1.10);axf=ax/1.16")
r("blush=np.exp(-(((ax-6.7)/2.9)**2+((V[:,2]-133.4)/1.9)**2))*fr*.7+np.exp(-((ax/2.0)**2+((V[:,2]-133.9)/1.5)**2))*fr*.55+hm*sm((ax-10.8)/1.8)*sm((V[:,2]-128)/2)*sm((140.6-V[:,2])/1.6)*.75*(V[:,1]>-5)",
  "blush=np.exp(-(((axf-6.7)/2.9)**2+((Zf-133.4)/1.9)**2))*fr*.55+np.exp(-((axf/2.0)**2+((Zf-133.9)/1.5)**2))*fr*.5+hm*sm((ax-12.2)/1.8)*sm((V[:,2]-134)/2)*sm((147-V[:,2])/1.6)*.75*(V[:,1]>-4)")
r("np.interp(az_,[0,60,125,150,180],[2.4,2.4,2.4,.4,.2])","np.interp(az_,[0,60,125,150,180],[2.0,1.6,1.2,.4,.2])");r("np.array([58,34,24.])*k;RO[m]=.8;hs_","np.array([34,30,29.])*k;RO[m]=.8;hs_")
r("import trace as TR","import tracep as TR");r("import refface as RFF","import reffacep as RFF")
cut("xz=np.where(hm","# lips, brows","""xz=np.where(hm&(V[:,1]<-3)&(V[:,2]>125)&(V[:,2]<150))[0];mid=sm((7.6-np.abs(V[xz,0]))/1.7);w_=np.maximum(sm((-nr[xz,1]+.05)/.42),mid)*sm((RFF.outline(MV[xz,2])-.3-np.abs(MV[xz,0]))/3.4)*sm((V[xz,2]-126.6)/2.8)*sm((145.6-V[xz,2])/2.);cs=RFF.sample(MV[xz,0],MV[xz,2]);lum=cs.mean(1)
w_=w_*.86;C[xz]=C[xz]*(1-w_[:,None])+cs*w_[:,None];RFW=np.zeros(n);RFW[xz]=w_
""")
r("(np.abs(PX[:,0]-720)<520)&(PX[:,1]>90)&(PX[:,1]<900)","(np.abs(PX[:,0]-720)<600)&(PX[:,1]>40)&(PX[:,1]<960)")
r("for (x_,y_,a_,b_,g_) in((500,714,26,20,.36),(968,664,24,24,.40),(514,719,16,8,.75),(958,687,16,8,.80))","for (x_,y_,a_,b_,g_) in((474,790,24,18,.34),(956,790,24,18,.34),(488,793,15,8,.72),(942,793,15,8,.72))")
r("no=np.sqrt(((ax-.95)/.55)**2+((V[:,2]-132.25)/.32)**2)","no=np.sqrt(((ax-1.25)/.68)**2+((V[:,2]-136.0)/.36)**2)")
r("s_=1 if q_=='l' else -1;u_=(p_[:,0]-720)*s_","s_=1 if q_=='l' else -1;u_=(p_[:,0]-715)*s_")
r("(74,43,28),.92","(62,38,27),.94")
r("(ax<10.)&(np.abs(V[:,2]-c0[2])<3.4)","(ax<12.6)&(np.abs(V[:,2]-c0[2])<4.0)")
r("e=j[ball];r=nz(V[e]-c0);RR=float(HD['RJ']);x_,zz=r[:,0]*RR,r[:,2]*RR-(137.58-c0[2]);","e=j[ball];r=nz(V[e]-c0);RR=float(HD['RJ'])/1.14;x_,zz=r[:,0]*RR,r[:,2]*RR-(142.36-c0[2])/1.14;")
r("IR=1.54;","IR=1.60;");r("ic=np.array([126,72,24.])*(1-g)+np.array([60,33,17.])*g","ic=np.array([128,78,18.])*(1-g)+np.array([64,38,16.])*g");r("(ro-1.28)/.30","(ro-1.34)/.30")
cut("for (x_,y_,a_,b_,g_,c_) in((516,720","te=np.where(is_('teeth')","for (x_,y_,a_,b_,g_,c_) in((486,792,9,6,.95,(78,42,28)),(944,792,9,6,.95,(78,42,28))):k=(sm(1.5-np.sqrt(((p_[:,0]-x_)/a_)**2+((p_[:,1]-y_)/b_)**2))*g_*(at(np.char.startswith(tag,'ball')*1.)[fc]<.5))[:,None];C[fc]=C[fc]*(1-k)+np.array(c_,float)*k\n")
r("xx=(p3[:,0]-725)/205","xx=(p3[:,0]-715)/215")
r("k=hm*sm((-nr[:,2]-.22)/.55)*sm((127.6-V[:,2])/2.)*sm((V[:,2]-119.5)/2.5)","k=hm*sm((-nr[:,2]-.22)/.55)*sm((130.4-V[:,2])/2.)*sm((V[:,2]-121.5)/2.5)")
cut("def SUPER():","# plain undershorts",'''def WORDS():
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
''')
cut("m=is_('tank');v=V[m];c=np.array([116","# goggles, strap","""def heat(v):return 1+.020*noi(5,v)+.012*noi(.5,v)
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
""")
cut("# goggles, strap","# ---- folds","""# wrist bands of terry cloth, the strap of woven cotton
for k_,q_ in(('band_w',(222,219,222)),('band_r',(176,30,32))):
    m=is_(k_);v=V[m];C[m]=np.array(q_,float)*(1+.03*noi(.22,v)+.02*noi(1.5,v))[:,None];RO[m]=.96;hh[m]+=.045*noi(.16,v)+.03*noi(.3,v)
m=np.where(is_('strap_b'))[0];ST3=pickle.load(open('parts.pkl','rb'))['STRC'];d_,i_=cKDTree(ST3[0]).query(V[m]);q_=V[m]-ST3[0][i_];a_=(q_*ST3[2][i_]).sum(1);t_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ST3[0],axis=0),axis=1))][i_]+(q_*nz(np.gradient(ST3[0],axis=0))[i_]).sum(1)
C[m]=np.array([216,213,220.])*(1+.02*noi(.8,V[m])+.02*np.sin(t_*2*np.pi/.30)*np.sign(np.sin(a_*2*np.pi/.5)))[:,None];hh[m]+=.02*np.sin(t_*2*np.pi/.30);C[m]*=(1-.14*np.exp(-((np.abs(a_)-1.0)/.06)**2)*sm((np.sin(t_*2*np.pi/.55)+.3)/.3))[:,None];RO[m]=.9
# slippers: purple rubber, yellow straps
m=is_('sole_l','sole_r');C[m]=np.array([92,48,116.])*(1+.02*noi(1.6,V[m]))[:,None]*(1-.05*(nr[m,2]>.6))[:,None];RO[m]=.8
m=is_('strap');C[m]=np.array([222,176,52.])*(1+.02*noi(.8,V[m]))[:,None];RO[m]=.6
""")
cut("# trims: a pale band","m=np.where(is_('shorts'))[0];v=V[m];s=np.sign","")
r("# the rope gathers the cloth: short upright folds above and under it, always there; they grow with the hips","# the shirt hangs loose over the hips: long soft folds from the chest down")
r("x=fold(p,(s0,83.4),(s0+r3.uniform(-1.2,1.2),83.4+l),r3.uniform(.5,.8),r3.uniform(.14,.26),.3,PER)","x=fold(p,(s0,79),(s0+r3.uniform(-1.6,1.6),82+l),r3.uniform(.6,.9),r3.uniform(.10,.20),.3,PER)")
r("x+=fold(p,(s1,81.2),(s1+r3.uniform(-1.6,1.6),81.2-l*.8),r3.uniform(.5,.9),r3.uniform(.18,.34),-.4,PER)","x+=fold(p,(s1,83),(s1+r3.uniform(-1.6,1.6),72),r3.uniform(.6,1.),r3.uniform(.14,.26),-.4,PER)")
r("lo=71.6;","lo=71.0;");r("(1-sm((zt-112)/6))","((1-sm((zt-113)/6))*(1-.45*hard))")
r("al=np.arctan2((v[:,0]-11.8*s)*s,-(v[:,1]+1.2));acc","al=np.arctan2((v[:,0]-11.4*s)*s,-(v[:,1]-.4));acc")
r("er=hm*sm((ax-10.9)/1.6)*(V[:,1]>-5.5)*sm((V[:,2]-127)/2)*sm((140.4-V[:,2])/1.8)","er=hm*sm((ax-12.3)/1.6)*(V[:,1]>-4)*sm((V[:,2]-134)/2)*sm((147-V[:,2])/1.8)")
r("sd_=hm*sm((V[:,2]-134)/3)","sd_=hm*sm((V[:,2]-138)/3)");r("(((ax-5.2)/3.4)**2+((V[:,2]-138.2)/2.6)**2)**2","(((ax-6.3)/4.0)**2+((V[:,2]-142.9)/3.0)**2)**2")
r("AOs=np.where(is_('lens','frame'),.5+.5*AOs,AOs);","AOs=np.where(is_('band_w','band_r','strap_b'),.35+.65*AOs,AOs);")
r("is_('tank','shorts','ribbon')","is_('tank','shorts')")
open('paintp.py','w').write(s)
s=open('../ing/painthi.py').read();r("[0,2.5,0]","[0,1.6,0]");r("np.array([76,45,31.])","np.array([47,41,40.])");r("np.array([34,11,3.])","np.array([24,19,17.])");r("(200,5)","(300,5)");r("0,.045,200","0,.055,300");open('painthp.py','w').write(s)
s=open('../ing/rasj.py').read();r('site/inggo.json','site/jopay.json');open('rasp.py','w').write(s)
s=open('../ing/dump.py').read();r('site/inggo.json','site/jopay.json');open('dumpp.py','w').write(s)
