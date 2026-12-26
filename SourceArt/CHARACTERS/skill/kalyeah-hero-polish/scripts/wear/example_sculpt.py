"""Inggo: every spike of the sheet is one mass. F: points in the front picture, B: in the back picture (dots of the crops), so the outline stays his"""
from hairsculpt import *
from headtrace import Head
D=json.load(open(os.environ['HERO']));v_=np.frombuffer(base64.b64decode(D['v']),np.float32).reshape(-1,3).astype(float);q_=np.array(D['part']);C0=V(0,1.2,143.)
s=Skull.of(v_[((q_=='head')&(v_[:,2]>137)&(abs(v_[:,0])<12.5))|(q_=='scalp')],C0)
EYE=float(np.mean([v_[D['eyes'][k]['i']][:,2].mean() for k in 'lr']))
HEAD=Head(123.3,EYE,-15.3)      # the head of a normal person behind his face: see headtrace.py
_f=s.f
def low(d):
    """what the hair stands on. Front and top: as high as the sheet needs. Back: the skull of a normal person and a little more, so the hair does not make the head look long or tall"""
    d=nz(np.asarray(d,float));e=np.degrees(np.arcsin(np.clip(d[...,2],-1,1)));front=_f(d)-2.0*sm((e-22)/38);back=HEAD.ray(C0,d,np.interp(e,[-40,-22,-8,8,30,45,60,75,90],[-2.2,-1.1,-.2,.1,.4,1.7,2.7,3.9,5.2]));w=sm(d[...,1]/.5);return front*(1-w)+back*w
s.f=low
def line(az):a=np.abs((np.asarray(az,float)+180)%360-180);return np.interp(a,[0,35,55,75,100,125,150,180],[22,20,12,0,-12,-33,-42,-42])
def skin_y(x,z,h,side=1):
    y=np.linspace(0,24,121)*side;p=np.stack([np.full(121,x),y+1.2*(side<0),np.full(121,z)],1);k=np.where(s.height(p)>=h)[0];return p[k[0],1] if len(k) else p[-1,1]
def F(pts,hs,w,h=None,**k):
    """a spike seen from the front: dots of the picture. hs: height over the skin where the head is behind it; past the head it goes on softly to the back"""
    P=[];y=None;(x0,z0),(x1,z1)=pts[0],pts[1];l=np.hypot(x1-x0,z1-z0);pts=[(x0-(x1-x0)/l*24,z0-(z1-z0)/l*24+10*(x0>290)*(x0<610))]+list(pts);hs=[-.7]+[max(q,.35) for q in hs]      # the root starts inside the head and comes out of it, no cut end
    for (x,z),q in zip(pts,hs):
        X,Z=(x-440)/18.,EYE+(508-z)/18.;yy=np.linspace(0,-22,111);g=s.height(np.stack([np.full(111,X),yy+0.,np.full(111,Z)],1));a=np.where(g>=q)[0]
        y=yy[a[0]] if len(a) and a[0]>0 else (min((y if y is not None else -4)+2.0,1.5));P.append(V(X,y,Z))
    return Mass(P,w,h or w*.6,**{'out':(0,-1,.25),'root':.34,**k})
def B(pts,w,hs=(0,.9,1.4,2.2),h=None,**k):
    """a petal of the star at the back: it lies on the head, hs is the height over the skin"""
    P=[];n=len(pts)
    for i,(x,z) in enumerate(pts):X,Z=(1347-x)/16.4,EYE+(505-z)/16.4;P.append(V(X,skin_y(X,Z,np.interp(i/(n-1),np.linspace(0,1,len(hs)),hs)),Z))
    if abs(pts[0][0]-1362)<30 and abs(pts[0][1]-272)<14:                                  # out of the crown: the root starts under its neighbours on the other side, so all of them turn out of one whorl
        a,b=P[0],P[1];q=a-(b-a)/np.linalg.norm(b-a)*1.6+np.cross(nz(a-s.c),nz(b-a))*1.0;P=[s.at(nz(q-s.c),-.5)]+P;k={'root':.42,**k}
    return Mass(P,w,h or w*.55,**k)
OUT=[F([(420,250),(505,170),(585,122),(635,72),(660,12)],(.0,1.1,1.7,2.,2.),3.5,None,seed=1,groove=1.3),          # the biggest
 F([(335,245),(345,150),(400,88),(455,52),(516,43)],(.0,1.1,1.7,2.,2.),2.9,None,seed=2),
 F([(268,240),(252,165),(272,110),(314,71)],(.0,1.1,1.7,2.,2.),2.1,None,seed=3),
 F([(330,200),(325,135),(348,98),(384,76)],(.0,1.1,1.7,2.,2.),1.6,None,seed=4),
 F([(260,265),(215,212),(178,192),(143,192)],(.0,1.1,1.7,2.,2.),1.6,None,seed=5),
 F([(262,300),(190,238),(128,258),(82,317)],(.0,1.1,1.7,2.,2.),2.8,None,seed=6),
 F([(260,385),(170,415),(85,405),(29,367)],(.0,1.1,1.7,2.,2.),3.0,None,seed=7,groove=1.2),
 F([(620,275),(715,262),(792,255),(839,218)],(.0,1.1,1.7,2.,2.),2.9,None,seed=8,groove=1.2),
 F([(630,235),(680,200),(720,190),(758,198)],(.0,1.1,1.7,2.,2.),1.7,None,seed=9),
 F([(620,240),(655,180),(672,145),(679,110)],(.0,1.1,1.7,2.,2.),1.6,None,seed=10),
 F([(650,345),(715,325),(768,345),(803,386)],(.0,1.1,1.7,2.,2.),1.7,None,seed=11),
 F([(630,380),(715,410),(785,455),(844,471)],(.0,1.1,1.7,2.,2.),3.0,None,seed=12,groove=1.2),
 F([(650,430),(700,470),(745,500),(798,516)],(.0,1.1,1.7,2.,2.),1.7,None,seed=13),
 F([(240,350),(160,350),(100,355),(60,362)],(.0,1.1,1.7,2.,2.),1.9,None,seed=14)]
OUT+=[F([(362,268),(372,195),(394,140),(430,100)],(.0,.9,1.4,1.7),2.2,None,seed=26),F([(585,285),(630,250),(690,228),(740,226)],(.0,1.,1.5,1.7),2.3,None,seed=27),F([(395,262),(425,185),(455,125),(505,95)],(.0,1.,1.5,1.8),2.5,None,seed=15),F([(300,262),(292,185),(310,140),(345,112)],(.0,1.,1.5,1.8),2.1,None,seed=16),F([(560,262),(605,205),(632,165),(655,128)],(.0,1.1,1.6,1.8),2.5,None,seed=17),
 F([(500,262),(540,215),(590,180),(640,150)],(.0,1.3,1.9,2.),2.3,None,seed=18),F([(250,320),(205,285),(160,290),(120,318)],(.0,.9,1.4,1.7),2.2,None,seed=19),F([(640,325),(700,300),(745,300),(790,318)],(.0,.9,1.4,1.7),2.3,None,seed=24),F([(262,262),(228,225),(196,215),(165,222)],(.0,.9,1.4,1.7),2.0,None,seed=25)]
BANG=[F([(440,268),(445,350),(428,425),(388,497)],(.0,1.,1.2,1.),1.5,.8,seed=20),
 F([(462,268),(475,340),(480,395),(474,438)],(.0,1.,1.2,1.),1.0,.6,seed=21),
 F([(400,275),(365,385),(270,455),(185,508)],(.0,1.,1.2,1.),1.4,.8,seed=22),
 F([(480,275),(530,380),(590,425),(640,470)],(.0,1.,1.2,1.),1.2,.7,seed=23)]
K=(1362,272)
# the long petals of the crown lift at their own ends, so the outline from the side is hair and not a smooth hat. Short extra spikes there look like leaves
STAR=[B([K,(1345,350),(1350,440),(1366,532)],2.5,(0,1.,1.7,3.3),seed=30),B([(1375,275),(1430,335),(1480,410),(1502,494)],2.3,(0,1.,1.7,3.3),seed=31),B([(1352,275),(1300,335),(1250,415),(1232,505)],2.3,(0,1.,1.7,3.3),seed=32),
 B([(1350,268),(1280,290),(1210,300),(1155,322)],2.0,seed=33),B([(1378,268),(1430,262),(1490,275),(1532,338)],2.0,seed=34),
 B([(1355,262),(1310,235),(1260,215),(1212,192)],2.2,(0,1.,1.6,2.7),seed=35),B([(1370,262),(1385,230),(1410,200),(1437,172)],1.9,(0,1.,1.7,3.3),seed=36),B([(1345,280),(1270,335),(1190,380),(1120,440)],2.4,(0,1.2,2.4,3.6),seed=37),B([(1385,280),(1460,320),(1540,360),(1600,430)],2.4,(0,1.2,2.4,3.6),seed=38)]
# --- the edge of the hair: small flat hairs that grow out of the real skin, so no bare place stays and no end hangs in the air
skin=Skin(v_[np.isin(q_,['head','scalp'])&(v_[:,2]>123)&(v_[:,2]<148)]);AX=skin.ax
_R=skin.R
class _Round:
    # the real mesh is hollow above the nape. The hair fills it up to the skull of a normal person
    def __call__(o,q):
        r=_R(q);z=q[:,2]*9.;d=np.stack([q[:,1],-q[:,0],0*z],-1);n=np.array([HEAD.ray(V(0,AX,zz),dd[None])[0] for zz,dd in zip(z,d)]);w=sm((d[:,1]-.35)/.35)*sm((z-129.5)/8.);return r+np.maximum(n-.2-r,0)*w
skin.R=_Round();hug=skin.at;lay_=skin.lay
_e=np.random.default_rng(12)
EDGE=[]
for g in(1,-1):
    for i,q in enumerate((((118,145.,.1),(123,141.,.8),(127,137.,.8),(129,133.4,.3)),((128,146.,.1),(133,141.5,.8),(137,137.,.8),(139,133.,.3)),((119,137.,.0),(122,133.6,.45),(125,130.9,.4),(129,128.2,-.1)))):EDGE.append(lay_([(g*a,z,h) for a,z,h in q],(2.3,2.3,1.9)[i],(1.35,1.35,.95)[i],seed=390+i))      # fills the turn from the side to the back
    J=lambda s:_e.uniform(-s,s)
    for i,a in enumerate((4,13,22,31,40,49,58,67,75)):                                 # the front layer: it grows from the hairline and falls close to the forehead, also under the goggles. A thing on the head never replaces hair
        e_=143.4-.0011*max(a-30,0)**2+J(.55);EDGE.append(lay_([(g*(a-3),152.5,-.5),(g*(a-1),149.6,.75),(g*(a+3),146.6,.85),(g*(a+8+J(2)),e_,.12)],1.5+J(.15),.62,seed=300+i))
    for i,(a,z) in enumerate(((54,146.),(62,144.8),(69,143.4),(75,142.))):EDGE.append(lay_([(g*a,z+J(.3),-.25),(g*(a+9),z+.8,.45),(g*(a+20),z+.6,.9),(g*(a+32),z-.8,.9)],1.2,seed=310+i))      # temple: back
    for i,(a,z,t) in enumerate(((79,142.4,138.2),(84,142.8,137.0),(89,142.6,138.3))):EDGE.append(lay_([(g*a,z,-.1),(g*(a+1),z-1.8,.35),(g*(a+3),t,.05)],.85,.42,seed=320+i))                          # in front of the ear
    for i,a in enumerate((85,92,99,106)):EDGE.append(lay_([(g*(a-5),143.6,.1),(g*(a-1),141.2,.55),(g*(a+3),138.3+J(.2),.05)],1.35,.55,seed=330+i))                                    # over the ear, close to the skin
    for i,(a,t) in enumerate(((89,138.0),(97,137.4),(105,137.0),(111,136.2))):EDGE.append(lay_([(g*(a-9),145.,.3),(g*(a-4),142.4,1.25),(g*(a+1),139.8,1.75),(g*(a+6),t+J(.25),1.55)],1.3+J(.12),.62,seed=335+i))      # these rest on the top of the ear
    for i,a in enumerate((94,101)):EDGE.append(lay_([(g*(a-6),144.,.2),(g*(a-2),141.4,.9),(g*(a+2),139.2,1.0),(g*(a+4),137.6,.7)],1.3,.6,seed=325+i))
    for i,(a,t) in enumerate(((112,132.4),(116,131.2),(121,130.5))):EDGE.append(lay_([(g*(a-7),143.4,.3),(g*(a-2),139.6,.95),(g*a,135.6,.8),(g*(a+2),t+J(.3),.05)],1.25,.62,seed=345+i))                      # right behind the ear
    for i,(a,t) in enumerate(((118,136.),(123,133.),(128,131.2),(134,130.2),(141,130.))):EDGE.append(lay_([(g*(a-7),143.6,.3),(g*(a-3),140.,.75),(g*(a+1),(140+t)/2,.4),(g*(a+3),t,-.02)],1.1,.5,seed=340+i))            # behind the ear, down to the neck
def N(pts,w,hs=(.2,.95,.85,.12),h=None,flick=0,**k):
    """a clump of the nape, dots of the back crop of the sheet. It follows the neck; a dot beside the neck stays there: that is a flick"""
    az=np.arange(121,240,1.);P=[];n=len(pts);k={'root':.6,'groove':.7,**k}
    for i,(X,Y) in enumerate(pts):
        x=(805-X)/32.8;z=EYE+(250-Y)/32.8*(.94 if Y>455 else 1.);q=np.interp(i/(n-1),np.linspace(0,1,len(hs)),hs);H=np.array([hug(t,z,q) for t in az]);j=np.abs(H[:,0]-x).argmin();P.append(V(x if flick else np.clip(x,H[:,0].min()-.2,H[:,0].max()+.2),H[j,1],z))
    m=P[n//2]-V(0,AX,P[n//2][2]);return Mass(P,w,h or w*.5,out=tuple(nz(m)),**k)
NAPE=[N([(560,120),(470,200),(425,330),(462,452)],1.7,(.3,.9,.8,.5),seed=400),N([(1060,120),(1150,200),(1200,340),(1182,478)],1.7,(.3,.9,.8,.5),seed=401),
 N([(620,230),(600,390),(572,510),(482,590)],2.0,(.3,1.1,1.0,.8),flick=1,seed=402),N([(1010,230),(1030,390),(1062,505),(1142,583)],2.0,(.3,1.1,1.0,.8),flick=1,seed=403),
 N([(690,270),(660,440),(672,570),(708,674)],1.9,seed=404),N([(930,270),(955,440),(928,560),(926,668)],1.8,seed=405),N([(800,250),(812,440),(806,580),(788,690)],2.5,(.2,1.1,1.0,.12),1.0,seed=406),
 N([(740,300),(728,470),(738,610)],1.5,(.1,.5,.02),.6,seed=407),N([(870,300),(878,470),(880,606)],1.5,(.1,.5,.02),.6,seed=408),N([(610,280),(596,440),(628,585)],1.6,(.1,.5,.02),.6,seed=409),N([(1000,280),(1020,430),(990,580)],1.6,(.1,.5,.02),.6,seed=410),
 N([(520,220),(500,370),(520,520)],1.6,(.1,.6,.05),.7,seed=411),N([(1100,220),(1115,370),(1090,520)],1.6,(.1,.6,.05),.7,seed=412)]
UNDER=[B([(1290,400),(1250,470),(1236,520),(1222,596)],2.3,(-.3,.9,1.2,.7),seed=50),B([(1320,430),(1296,500),(1294,520),(1290,556)],2.4,(-.3,.9,1.2,.7),seed=51),B([(1355,440),(1362,510),(1360,570),(1346,640)],2.4,(-.3,1.,1.3,.8),seed=52),B([(1400,430),(1420,500),(1424,525),(1430,566)],2.4,(-.3,.9,1.2,.7),seed=53),B([(1440,400),(1470,460),(1480,520),(1492,602)],2.3,(-.3,.9,1.2,.7),seed=54),
 B([(1250,350),(1190,420),(1172,465),(1170,512)],2.4,(-.3,.9,1.3,1.1),seed=55),B([(1470,350),(1520,420),(1528,465),(1526,508)],2.4,(-.3,.9,1.3,1.1),seed=56)]
CROWN=[B([K,(1378,320),(1396,372),(1402,424)],2.1,(0,1.1,1.9,3.4),seed=95),B([K,(1335,305),(1312,344),(1300,384)],2.1,(0,1.1,1.8,2.9),seed=96),B([K,(1300,205),(1235,140),(1180,95)],3.0,(-.2,1.2,1.7,2.6),seed=90),B([(1364,268),(1352,180),(1335,125),(1306,92)],2.7,(-.2,1.2,1.6,2.5),seed=91),B([(1368,268),(1425,190),(1456,145),(1472,114)],2.6,(-.2,1.2,1.6,2.5),seed=92),
 B([(1358,272),(1270,238),(1170,232),(1062,252)],3.0,(-.2,1.3,1.9,2.9),seed=93),B([(1370,272),(1460,238),(1560,252),(1645,300)],3.0,(-.2,1.3,1.9,2.9),seed=94)]
# the sides grow out of the crown as well, so nothing runs against the star
SIDE=[Mass([s.at(way(a*g,e),h) for a,e,h in q],w,w*.58,root=.45,seed=60+i+4*(g<0)) for g in(1,-1) for i,(q,w) in enumerate(((((172,64,-.6),(128,55,1.1),(104,38,1.7),(90,16,2.1)),3.0),(((172,56,-.3),(142,40,1.1),(120,16,1.7),(108,-10,1.9)),2.9),(((174,50,-.3),(152,26,1.1),(134,0,1.5),(127,-25,1.7)),2.7),(((165,68,-.3),(104,70,.9),(76,54,1.5),(62,36,1.8)),2.8),(((68,12,-.3),(82,2,.8),(91,-6,1.0),(97,-12,.7)),1.7)))]
def twin(m,dy,k=.93,w=1.):
    """the same spike again further back and a little inside, so the crown of spikes has depth from the side and no bare head behind it"""
    P=np.array(m.P,float);c=s.c;t=np.linspace(0,1,len(P));P=c+(P-c)*np.linspace(1,k,len(P))[:,None];P[:,1]+=dy*(1-.25*t);u=nz(P[0]-c);P[0]=s.at(u,-.6);u=nz(P[1]-c);g=np.linalg.norm(P[1]-c)-s.f(u);P[1]=s.at(u,max(g,.5) if g<2 else g);return Mass(list(P),m.w*w,m.w*w*.62,out=tuple(nz(u*V(.6,1,1)+V(0,0,.4))),root=.42,seed=m.seed+200)
by={m.seed:m for m in OUT};BACK=[twin(by[k],d,q) for k,d,q in((1,3.8,.78),(2,3.5,.80),(3,2.2,.80),(6,6.5,.9),(5,8,.92),(7,6,.88),(8,6.5,.88),(9,7,.92),(12,6.,.88),(17,3.,.80),(11,8,.95))]
ALL=EDGE+NAPE+BACK+OUT+BANG+STAR+UNDER+SIDE+CROWN
if __name__=='__main__':
    # python3 example_sculpt.py OUT   writes OUT_hi, OUT_lo, OUT_S (pickle); then: python3 example_sculpt.py OUT paint
    import trimesh;O=sys.argv[1]
    if len(sys.argv)<3:
        S=Sculpt(s,ALL,step=float(os.environ.get('STEP',.2)),line=line);t=S.high();l=reduce(t,int(os.environ.get('TRIS',17000)),s);S.G=None;S.s=None
        for n,x in(('hi',(np.array(t.vertices),np.array(t.faces))),('lo',(np.array(l.vertices),np.array(l.faces))),('S',S)):pickle.dump(x,open(f'{O}_{n}.pkl','wb'))
    else:
        S=pickle.load(open(O+'_S.pkl','rb'));v,f=pickle.load(open(O+'_lo.pkl','rb'));SZ=int(os.environ.get('SIZE',2048));v,n,u,i=unwrap(trimesh.Trimesh(v,f,process=False),SZ);b=bake(S,v,n,u,i,SZ);paint(S,b,O,INK,.3,(104,112,126),hairs=.06);T=np.frombuffer(base64.b64decode(D['T']),np.uint16).reshape(-1,3);uv=np.frombuffer(base64.b64decode(D['uv']),np.float32).reshape(-1,2);nn=np.frombuffer(base64.b64decode(D['nn']),np.float32)
        ear=lambda X:(X[:,1]>-3.4)&(X[:,1]<3.4)&(X[:,2]>130.4)&(X[:,2]<138.8)&(abs(X[:,0])>10.2);scalp(Image.open(os.environ['SKIN']),v_,uv,T[np.isin(q_,['head','scalp'])[T].all(1)],EDGE+NAPE,(20,20,22),ear,above=144.6).save(O+'_skin.png')
        k=np.isin(q_,['head','ribbon','scalp','tank','arm_l','arm_r','chest']);sc=q_=='scalp';v_[sc]-=nz(v_[sc]-s.c)*(np.maximum(s.height(v_[sc])+.25,0)*sm((cKDTree(v_[q_=='head']).query(v_[sc])[0]-.05)/1.5))[:,None]      # the hidden scalp goes a little inside, never at its join with the head: that would open a slit
        J=dict(p=enc(v.astype(np.float32)),n=enc(n.astype(np.float32)),u=enc(u.astype(np.float32)),i=enc(i.astype(np.uint32)),hp=enc(v_.astype(np.float32)),hn=enc(nn),hu=enc(uv),hi=enc(T[k[T].all(1)].astype(np.uint32)));G=D.get('gog')
        if G:J.update({'g'+k:enc(np.frombuffer(base64.b64decode(G[k]),t).astype(w)) for k,t,w in(('p',np.float32,np.float32),('n',np.float32,np.float32),('u',np.float32,np.float32),('i',np.uint16,np.uint32))})
        json.dump(J,open(O+'.json','w'))
