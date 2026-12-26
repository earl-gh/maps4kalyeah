"""Jumong: layered hair over and under a tied bandana, long at the neck. F: dots of the front crop of the sheet, B: of the back crop, so the outline is his.
HERO=hero.json SKIN=a.png python3 example_layered.py OUT ; then: python3 example_layered.py OUT paint"""
from hairsculpt import *
from headtrace import Head
D=json.load(open(os.environ['HERO']));fl=lambda k,t:np.frombuffer(base64.b64decode(D[k]),t);v_=fl('v',np.float32).reshape(-1,3).astype(float);n_=fl('nn',np.float32).reshape(-1,3).copy();q_=np.array(D['part'])
EYE=float(np.mean([D['eyes'][k]['c'][2] for k in 'lr']));CHIN=float(os.environ.get('CHIN',127.));_h=v_[(q_=='head')&(abs(v_[:,0])<1.5)&(abs(v_[:,2]-EYE-4)<2)];HEAD=Head(CHIN,EYE,float(_h[:,1].min()))
C0=V(0,HEAD.c[1],144.);dr=lambda p:nz(p-C0)
# the bandana sat on hair that was far too deep: its back half comes in to the head of a normal person, the knot with it
BD=q_=='band';v_[BD,1]-=1.5*sm((v_[BD,1]-1.)/10.)
bv=v_[BD];_t=way(np.arange(0,361,3)[:,None],np.arange(-90,91,3)[None]);T_=fl('T',np.uint16).reshape(-1,3).astype(int);w_=np.array([(i,j,6-i-j) for i in range(7) for j in range(7-i)])/6.;bs=np.einsum('wk,tkc->twc',w_,v_[T_[BD[T_].all(1)]]).reshape(-1,3);bs=bs[~((abs(bs[:,0])<3.4)&(bs[:,1]>5)&(bs[:,2]<140.8))]
u_=dr(bs);r_=np.linalg.norm(bs-C0,axis=1);az_=np.degrees(np.arctan2(u_[:,0],-u_[:,1]))%360;AZ=np.arange(0,361,6);sel=[np.where(np.abs((az_-a+180)%360-180)<6)[0] for a in AZ]
per=lambda x:np.interp(np.arange(0,361,6),AZ,nd.gaussian_filter1d(x[:-1],1.,mode='wrap').tolist()+[nd.gaussian_filter1d(x[:-1],1.,mode='wrap')[0]])
el_=np.degrees(np.arcsin(u_[:,2]));INN=per(np.array([np.percentile(r_[i],4) for i in sel]));OUTR=per(np.array([np.percentile(r_[i],90) for i in sel]));LO=per(np.array([np.percentile(el_[i],4) for i in sel]));HI=per(np.array([np.percentile(el_[i],96) for i in sel]));at_=lambda x,a:np.interp(np.asarray(a)%360,np.arange(0,361,6),x)
def ang(d):d=nz(np.asarray(d,float));return np.degrees(np.arctan2(d[...,0],-d[...,1])),np.degrees(np.arcsin(d[...,2].clip(-1,1)))
def base_(d):
    """what the hair stands on: the head of a normal person, a little higher on top, and pressed in under the bandana"""
    a,e=ang(d);h=HEAD.ray(C0,d,np.interp(e,[-40,-20,-8,8,30,45,60,75,90],[-1.4,-.5,0,.5,1.1,2.0,2.8,3.3,3.5]));i=at_(INN,a)-.75;w=sm((e-at_(LO,a)+7)/5)*(1-sm((e-at_(HI,a)-1)/9));return h*(1-w)+np.minimum(h*1.,i)*w
def over_(d):
    """what the top layer stands on: the bandana, and above it a soft way up to the crown"""
    a,e=ang(d);o=at_(OUTR,a)+.12;t=at_(HI,a);w=1-sm((e-t+1)/26);return np.maximum(base_(d)+.1,o*w+base_(d)*(1-w))
s=Skull.of(np.concatenate([C0+way(a,e)*(HEAD.ray(C0,way(a,e)[None])[0]) *np.ones(3)[None] for a in range(0,360,12) for e in range(-60,90,10)]).reshape(-1,3),C0);s.f=base_;s.c=C0
oh=lambda p:np.linalg.norm(p-C0,axis=-1)-over_(p-C0);G=lambda a,e,h:C0+way(a,e)*(over_(way(a,e)[None])[0]+h)
def line(az):a=np.abs((np.asarray(az,float)+180)%360-180);return np.interp(a,[0,40,75,100,125,150,180],[17,14,7,2,-8,-24,-26])
CX,PX,ROW=560.,30.9,712.
def F(pts,hs,w,h=None,**k):
    """a lock seen from the front. hs: height over the bandana or the base. Past the outline it goes on softly to the back"""
    P=[];y=None
    for (x,z),q in zip(pts,np.interp(np.linspace(0,1,len(pts)),np.linspace(0,1,len(hs)),hs)):
        X,Z=(x-CX)/PX,EYE+(ROW-z)/PX;yy=np.linspace(3,-22,126);g=oh(np.stack([np.full(126,X),yy,np.full(126,Z)],1));a=np.where(g>=q)[0];y=yy[a[0]] if len(a) and a[0]>0 else min((y if y is not None else -3)+1.6,3.);P.append(V(X,y,Z))
    return Mass(P,w,h or w*.45,**{'out':tuple(nz(P[len(P)//2]-C0+V(0,-2,2))),'root':.5,'groove':1.3,**k})
BX,BP,BR=535.,27.3,655.
def B(pts,hs,w,h=None,**k):
    P=[]
    for (x,z),q in zip(pts,np.interp(np.linspace(0,1,len(pts)),np.linspace(0,1,len(hs)),hs)):
        X,Z=(BX-x)/BP,EYE+(BR-z)/BP;yy=np.linspace(0,24,121)-2;g=oh(np.stack([np.full(121,X),yy,np.full(121,Z)],1));a=np.where(g>=q)[0];P.append(V(X,yy[a[0]] if len(a) else 1.,Z))
    return Mass(P,w,h or w*.45,**{'root':.5,'groove':1.3,**k})
R_=np.random.default_rng(5);J=lambda q:R_.uniform(-q,q);L4=(-.35,.55,.75,.45);FL=(-.35,.6,.9,.85)
TOP=[F([(556,335),(600,322),(668,352),(712,430),(722,552)],(-.3,.55,.8,.75,.35),1.55,.75,seed=1,n=3),F([(556,300),(640,268),(740,318),(806,420),(862,600)],L4,1.9,.8,seed=2,n=3),F([(556,255),(660,210),(790,262),(880,390),(945,625)],L4,2.3,.9,seed=3,n=3),F([(556,215),(690,165),(850,235),(950,390),(1000,690)],L4,2.1,.85,seed=4,n=3),
 F([(556,185),(700,130),(850,180),(960,300),(1034,333)],FL,1.7,.8,seed=5),F([(560,205),(730,190),(900,300),(990,440),(1030,548)],FL,1.7,.8,seed=6),
 F([(552,335),(505,322),(430,352),(368,440),(330,574)],(-.3,.55,.8,.75,.35),1.5,.75,seed=11,n=3),F([(552,300),(470,268),(370,318),(300,430),(250,612)],L4,1.9,.8,seed=12,n=3),F([(552,255),(440,215),(310,272),(222,400),(168,628)],L4,2.0,.85,seed=13,n=3),F([(552,215),(410,170),(260,250),(160,410),(88,690)],L4,2.1,.85,seed=14,n=3),
 F([(552,185),(420,135),(300,170),(220,205),(160,192)],FL,1.6,.8,seed=15),F([(550,205),(380,195),(210,310),(120,440),(48,474)],FL,1.7,.8,seed=16),
 F([(566,170),(598,122),(662,100),(738,108)],(-.5,.35,.8,1.1),1.2,.6,seed=20,n=2),F([(560,165),(530,116),(490,92),(432,92)],(-.5,.35,.85,1.2),1.05,.55,seed=21,n=2)]
K=(540,190)
BACK=[B([K,(505,300),(500,430),(505,625)],L4,2.1,.85,seed=30,n=3),B([K,(580,310),(590,440),(588,622)],L4,2.3,.9,seed=31,n=3),B([K,(455,270),(420,410),(400,650)],L4,2.3,.9,seed=32,n=3),B([K,(640,270),(690,400),(700,640)],L4,2.3,.9,seed=33,n=3),B([K,(400,245),(330,370),(290,655)],L4,2.3,.9,seed=34,n=3),B([K,(700,255),(790,380),(815,650)],L4,2.3,.9,seed=35,n=3),
 B([K,(350,215),(240,340),(165,668)],L4,2.3,.9,seed=36,n=3),B([K,(750,230),(870,350),(935,668)],L4,2.3,.9,seed=37,n=3),B([K,(380,150),(240,215),(105,306)],FL,1.7,.8,seed=38),B([K,(690,130),(800,150),(900,192)],FL,1.6,.8,seed=39),B([K,(300,240),(180,360),(110,495)],FL,1.7,.8,seed=40),B([K,(780,220),(900,330),(996,446)],FL,1.7,.8,seed=41),
 B([(548,200),(572,138),(618,104),(660,96)],(-.5,.35,.8,1.0),1.1,.6,seed=42,n=2),B([(532,200),(492,130),(446,108),(382,116)],(-.5,.35,.8,1.1),1.1,.6,seed=43,n=2)]
SIDE=[Mass([G(g*a,e,h) for a,e,h in q],w,.9,root=.5,groove=1.3,seed=60+i+10*(g<0),n=3) for g in(1,-1) for i,(q,w) in enumerate(((((12,80,-.3),(58,60,.5),(72,36,.75),(79,12,.65),(82,-4,.35)),2.4),(((60,84,-.3),(88,60,.55),(95,36,.85),(98,8,.8),(100,-8,.5)),2.4),(((150,80,-.3),(118,56,.55),(114,32,.8),(116,6,.75),(117,-11,.45)),2.4),(((168,72,-.3),(140,48,.55),(134,24,.8),(134,0,.75),(134,-13,.45)),2.3),(((5,68,-.3),(38,55,.5),(55,34,.7),(64,14,.65),(68,1,.35)),2.0)))]
# a second, flatter layer in the gaps, so no bare base is seen between two locks
SIDE+=[Mass([G(a+o,e,h) for o,e,h in((0,62,-.4),(0,40,.15),(1,18,.25),(2,at_(LO,a)+5+J(2.),.2))],2.2,.7,root=.6,groove=1.3,seed=200+i,n=2) for i,a in enumerate((52,70,88,106,124,142,160,178,196,214,232,250,268,286,304))]
# ---- the hair under the bandana: it lies on the back of the head, over the neck and the towel, and turns out at the ends
bk=np.isin(q_,['tank','towel','arm_l','arm_r'])|((q_=='head')&(v_[:,2]<134)&(v_[:,1]>-2)&(abs(v_[:,0])<9));BT=cKDTree(v_[bk]);BV,BN=v_[bk],n_[bk]
def clear_(P,gap):
    P=np.array(P,float)
    for _ in range(60):
        d,i=BT.query(P,5);a=np.einsum('ijk,ijk->ij',P[:,None]-BV[i],BN[i]).min(1);b=(a<gap)&(d[:,0]<4)&(P[:,2]<134)
        if not b.any():break
        P[b,1]+=.12
    P[:,1]=np.maximum(nd.gaussian_filter1d(P[:,1],2,mode='nearest'),P[:,1]-.05);return P
def hang(t,z,o=0.):
    """t: 0 behind the ear, 1 the middle of the back. o: out of the layer"""
    a=np.interp(z,[120,124,127,130,134,138,144],[7.6,9.0,10.2,10.7,10.6,10.7,10.9])+o;yb=np.interp(z,[120,126,131,136,141,146],[10.0,9.5,9.6,10.1,10.5,10.3])+o;y0=3.1;th=(1-t)*np.pi/2;return V(a*np.sin(th)**.9,y0+(yb-y0)*np.cos(th)**.8,z)
def neck(g,t,zend,w,o,flick,z0=145.,**k):
    z=np.arange(z0,zend,-1.4);P=np.array([hang(t,q,np.interp(q,[zend,zend+5,136.5,139.2,146],[o,o,o,min(o-.9,-1.0),-1.5])) for q in np.r_[z,zend]]);e=np.linspace(0,1,len(P));n=nz(np.array([hang(t,q,1.)-hang(t,q,0.) for q in np.r_[z,zend]]));P=P+n*(flick*sm((e-.70)/.30))[:,None];P[:,0]*=g;P[:,0]+=g*.35*np.sin(e*4+t*7);P=clear_(P,.75);m=n[len(n)//2]*V(g,1,1);return Mass(list(P),w,.6,**{'out':tuple(m),'N0':60,'prof':([0,.1,.35,.62,.8,.92,1],[.8,.95,1,.9,.62,.3,0]),'groove':1.2,'fan':.8,**k})
NECK=[]      # few broad clumps in front of an even layer, their ends turn out
for g in(1,-1):
    for i,t in enumerate((.02,.17,.32,.48,.64,.80,.95)):NECK.append(neck(g,t,np.interp(t,[0,.3,.7,1],[126.,123.8,121.9,121.2])+J(.6),1.9,.05,.5+J(.2),seed=100+i+20*(g<0),n=2))
    for i,(t,ze,fl_) in enumerate(((.05,129.,2.0),(.24,128.2,1.7),(.42,126.2,1.5),(.60,127.6,1.2),(.78,124.8,1.1),(.93,127.,.9))):NECK.append(neck(g,t,ze+J(1.5),2.1,.8,fl_*1.4,seed=140+i+20*(g<0),n=2,short=(.7,.9)))
    NECK.append(neck(g,0.,131.,1.2,-.35,.5,seed=180+(g<0),n=1))
# ---- in front of the ear: flat hair on the real skin, out from under the bandana
hd=v_[q_=='head'];EAR=(-4.2,1.6,132.,139.9);skin=Skin(hd[(hd[:,2]>124)&(hd[:,2]<149.2)],ax=-2.,ear=EAR);EDGE=[]
for g in(1,-1):
    for i,(da,t) in enumerate(((61,143.6),(65.5,141.2),(70,138.4),(74,136.4),(78,137.6))):EDGE.append(skin.lay([(g*(da-3),149.,-.2),(g*(da-1),146.2,.4),(g*(da),(146+t)/2,.36),(g*(da+1.5),t+J(.25),.03)],1.15,.42,seed=300+i+10*(g<0)))
    for i,(a,t) in enumerate(((34,144.6),(41,144.0),(48,143.9),(55,143.8))):EDGE.append(skin.lay([(g*(a-4),149.5,-.2),(g*(a-2),148.4,.2),(g*a,147.3,.25),(g*(a+4),t,.05)],1.3,.4,seed=360+i+10*(g<0)))      # closes the slit between forehead and bandana
    for i,a in enumerate((87,94,101,108)):EDGE.append(skin.lay([(g*(a-3),149.5,-.2),(g*(a-1),147.4,.5),(g*a,144.2,.6),(g*(a+2),139.9+J(.2),.35)],1.7,.5,seed=340+i+10*(g<0)))      # over the ear
    for i,(a,t) in enumerate(((112,137),(122,133.),(134,130.5),(148,129.),(164,128.5))):EDGE.append(skin.lay([(g*(a-3),146.,-.1),(g*a,141.,.7),(g*(a+1),(141+t)/2,.6),(g*(a+2),t,.05)],1.6,.55,seed=320+i+10*(g<0)))
E_=cKDTree(hd[(abs(hd[:,0])>11.9)&(hd[:,1]>EAR[0]-.4)&(hd[:,1]<EAR[1]+.4)&(hd[:,2]>EAR[2])&(hd[:,2]<EAR[3])])
def trim(G_):
    """the ears keep their place"""
    b=(abs(G_[...,0])>9)&(G_[...,1]>EAR[0]-1)&(G_[...,1]<EAR[1]+1)&(G_[...,2]>EAR[2]-1)&(G_[...,2]<EAR[3]+.2);e=np.full(G_.shape[:3],-9.,np.float32);e[b]=.26-E_.query(G_[b],workers=-1)[0];return e
ALL=EDGE+NECK+SIDE+BACK+TOP
LOOK=[[i%3*600,i//3*600,600,600,a,7,210,140] for i,a in enumerate((0,40,90,140,180,300))]+[[0,1200,600,600,12,6,95,146],[600,1200,600,600,72,4,100,143],[1200,1200,600,600,180,4,105,138]]
INK2=((13,14,17),(24,27,33),(50,56,66),(32,40,53),(7,8,10),(9,10,12))      # the sheet: black with a little blue in the light
if __name__=='__main__':
    import trimesh;O=sys.argv[1]
    if len(sys.argv)<3:
        S=Sculpt(s,ALL,trim=trim,step=float(os.environ.get('STEP',.2)),line=line,base=.45);t=S.high();l=reduce(t,int(os.environ.get('TRIS',17000)),s);S.G=None;S.s=None
        for n,x in(('hi',(np.array(t.vertices),np.array(t.faces))),('lo',(np.array(l.vertices),np.array(l.faces))),('S',S)):pickle.dump(x,open(f'{O}_{n}.pkl','wb'))
    else:
        S=pickle.load(open(O+'_S.pkl','rb'));v,f=pickle.load(open(O+'_lo.pkl','rb'));SZ=int(os.environ.get('SIZE',2048));v,n,u,i=unwrap(trimesh.Trimesh(v,f,process=False),SZ);b=bake(S,v,n,u,i,SZ);paint(S,b,O,INK2,.3,(96,108,128),hairs=.06)
        uv=fl('uv',np.float32).reshape(-1,2);ear=lambda X:(X[:,1]>EAR[0])&(X[:,1]<EAR[1])&(X[:,2]>EAR[2])&(X[:,2]<EAR[3])&(abs(X[:,0])>11.4);scalp(Image.open(os.environ['SKIN']),v_,uv,T_[(q_=='head')[T_].all(1)],EDGE,(20,21,25),ear,rag=.06,soft=.5,above=lambda X,g:(X[:,1]>-6.5)*sm((X[:,2]-np.interp(X[:,1],[-6.5,-4,-2,3,6],[143.5,140.6,140.3,140.,134.])-.1*g)/.6)).save(O+'_skin.png')
        gr=np.full(len(T_),'',object)
        for a,m,nme in D['grp']:gr[a//3:(a+m)//3]=nme
        e_=lambda x:enc(np.ascontiguousarray(x));J_=lambda k:e_(T_[k].astype(np.uint32));P_=v_.astype(np.float32);json.dump(dict(p=e_(v.astype(np.float32)),n=e_(n.astype(np.float32)),u=e_(u.astype(np.float32)),i=e_(i.astype(np.uint32)),hp=e_(P_),hn=e_(n_),hu=e_(uv),hi=J_(gr=='body'),xp=e_(P_),xn=e_(n_),xu=e_(uv),xi=J_(gr=='towel'),xc=0xe4e0d8,look=LOOK),open(O+'.json','w'))
