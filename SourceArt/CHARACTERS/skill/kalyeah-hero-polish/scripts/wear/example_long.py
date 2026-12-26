"""Narda: long wavy black hair with a centre part under a band. Same order as example_sculpt.py: HERO=, SKIN= ; python3 example_long.py OUT ; python3 example_long.py OUT paint"""
from hairsculpt import *
from headtrace import Head
D=json.load(open(os.environ['HERO']));v_=np.frombuffer(base64.b64decode(D['v']),np.float32).reshape(-1,3).astype(float);n_=np.frombuffer(base64.b64decode(D['nn']),np.float32).reshape(-1,3).astype(float);q_=np.array(D['part']);C0=V(0,-.8,136.)
EYE=float(np.mean([D['eyes'][k]['c'][2] for k in 'lr']));HEAD=Head(121.5,EYE,-12.4);hd=v_[q_=='head'];bd=v_[q_=='band']
dr=lambda p:nz(np.asarray(p,float)-C0)
# ---- G: the outside of the hair on the head. Under the band it fills the band, behind it it stands a little higher, at the back it follows a normal head
_d=way(np.arange(0,360,9)[:,None],np.arange(-40,91,9)[None]).reshape(-1,3);_B=np.load(os.environ['ITEMS']+'/band.npy');_z=lambda g:np.stack([nd.zoom(g[...,k],(5,4),order=1) for k in range(3)],-1).reshape(-1,3);_e=len(_B[0])//10;bs=_z(_B[0][_e:-_e]);bd=_B[1][_e:-_e].reshape(-1,3)      # its ends lie under the hair behind the ear. inner side of the new band (prop skill, narda_items)
bu=dr(bs);bt=cKDTree(bu);bi=np.linalg.norm(bs-C0,axis=1)
near=bt.query(_d)[0];back=_d[(near>.16)&(_d[:,1]>-.1)&((_d[:,1]>.10)|(_d[:,2]>.8))];e=np.degrees(np.arcsin(back[:,2]))
PB=C0+back*(HEAD.ray(C0,back)+np.interp(e,[-40,-15,0,25,45,60,75,90],[1.4,2.2,2.5,2.7,3.1,3.7,4.4,4.9]))[:,None]
g=np.unique(bu.round(1),axis=0);inn=np.array([bi[bt.query_ball_point(q,.10)].min() for q in nz(g)]);PI=C0+nz(g)*(inn-.12)[:,None]
f_=hd[(hd[:,1]<-3)&(hd[:,2]>135.5)&(bt.query(dr(hd))[0]>.14)];PF=C0+dr(f_)*(np.linalg.norm(f_-C0,axis=1)+1.0)[:,None]
sd=hd[(hd[:,2]>129)&(hd[:,2]<137)&(abs(hd[:,0])<9.6)&(hd[:,1]>-8)&(bt.query(dr(hd))[0]>.12)];PS=C0+dr(sd)*(np.linalg.norm(sd-C0,axis=1)+.8)[:,None]
s=Skull.of(np.concatenate([PB,PI,PF]),C0,.6);_g=s.f;DEPTH=1.25;s.f=lambda d:_g(d)-DEPTH
_t=way(np.arange(0,360,2)[:,None],np.arange(-90,91,2)[None]);_q=bt.query(_t.reshape(-1,3))[0];_l=bt.query_ball_point(_t.reshape(-1,3),.05,workers=-1);_i=np.array([bi[a].min() if len(a) else 40. for a in _l]);_a=bt.query(_t.reshape(-1,3))[1];_i=np.minimum(_i,bi[_a]+np.maximum(_q-.045,0)*45)-.12;_i=_i.reshape(_t.shape[:2]).clip(0,40);_i=nd.minimum_filter(_i,3,mode=('wrap','nearest'))
ET=cKDTree(hd[(hd[:,1]>-2.6)&(hd[:,1]<2.4)&(hd[:,2]>125.5)&(hd[:,2]<135.6)&(abs(hd[:,0])>9.)])
def trim(G):
    """the band presses the hair in: outside of its inner side nothing is left"""
    d=G-C0.astype(np.float32);r=np.linalg.norm(d,axis=-1);u=d/np.maximum(r,1e-6)[...,None];b=(abs(G[...,0])>8)&(abs(G[...,1])<4)&(G[...,2]>124)&(G[...,2]<137);e=np.full(r.shape,-9.,np.float32);e[b]=.42-ET.query(G[b],workers=-1)[0]      # the ear keeps its place as well
    return np.maximum(e,r-nd.map_coordinates(_i,[np.degrees(np.arctan2(u[...,0],-u[...,1]))%360/2,(np.degrees(np.arcsin(u[...,2].clip(-1,1)))+90)/2],order=1,mode='nearest'))          # what the masses stand on; their tops reach G
def line(az):a=np.abs((np.asarray(az,float)+180)%360-180);return np.interp(a,[0,15,33,50,72,92,106,125,180],[37,34,27,12,4,3,-18,-45,-60])
# ---- the body, so long hair lies on the shirt and never in it
bk=np.isin(q_,['shirt','arm_l','arm_r'])|((q_=='head')&(v_[:,2]<131)&(v_[:,1]>-2)&(abs(v_[:,0])<8));BT=cKDTree(v_[bk]);BV,BN=v_[bk],n_[bk]
def clear_(P,gap):
    P=np.array(P,float)
    for _ in range(60):
        d,i=BT.query(P,5);a=np.einsum('ijk,ijk->ij',P[:,None]-BV[i],BN[i]).min(1);b=(a<gap)&(d[:,0]<4.5)&(P[:,2]<131)
        if not b.any():break
        P[b,1]+=.15
    P[:,1]=np.maximum(nd.gaussian_filter1d(P[:,1],2,mode='nearest'),P[:,1]-.05);return P
WL,TOP=12.,128.      # length of a wave and the height where the outline is widest, from the sheet
def hang(t,z,inn=0.,amp=1.,ph=0.,g=1,dy=0.):
    """a place on the curtain. t: 0 beside the neck, 1 the middle of the back. The wave starts under the ear and grows to the ends, neighbours swing together"""
    a=np.interp(z,[100,104,108,116,122.6,128,134],[11.6,12.7,14.0,14.8,14.3,14.2,12.7])-inn;y0=np.interp(z,[98,104,110,118,126,134],[8.5,7.,5.2,3.2,2.6,3.3])+dy;yb=np.interp(z,[98,106,114,120,126,134],[12.4,12.6,12.6,12.4,12.5,12.2])-inn;th=(1-t)*np.pi/2;A=amp*np.interp(z,[108,118,128,134],[1.75,1.5,1.0,.25]);p=2*np.pi*(TOP-z)/WL+ph+(g<0)*np.pi*sm((t-.35)/.55)
    x,y=a*np.sin(th)**.92,y0+(yb-y0)*np.cos(th)**.75;tx,ty=np.cos(th)*1.,-np.sin(th)*.75;l=np.hypot(tx,ty);w=A*np.cos(p);o=.55*A*np.sin(p);tx,ty=(tx/l,ty/l) if t>.25 else (1.,0.);return V(g*(x+w*tx+o*np.sin(th)*.5),y+w*ty+o*np.cos(th),z)
LONG=([0,.06,.2,.45,.62,.76,.88,1],[.35,.55,.85,1.,.96,.76,.42,0.])
def slerp(a,b,k):w=np.arccos(np.clip(a@b,-1,1));return (np.sin((1-k)*w)[:,None]*a+np.sin(k*w)[:,None]*b)/np.sin(w)
def longlock(g,t,root,zend,w,h=.62,inn=0.,ph=0.,hs=(.0,.45,.62,.62),amp=1.,tip=0.,dy=0.,up=0.,**k):
    """one lock: from the part over the head to the ear, then down in waves. root: direction it grows from"""
    a=nz(V(*root)*V(g,1,1));H0=hang(t,133.,inn,amp,ph,g,dy);b=dr(H0);q=np.linspace(0,1,9)[:-1];U=slerp(a,b,q);P=s.at(U,0)+U*np.interp(q,np.linspace(0,1,len(hs)),np.array(hs)-inn)[:,None];P=[p for p in P if p[2]>134.2 or p[1]<0] if dy==0 else [V(g*7.6,4.2,136.),V(g*8.2,3.8,134.4)]
    z=np.arange(132.4,zend,-1.5);Q=np.array([hang(t,x,inn-up,amp,ph,g,dy) for x in np.r_[z,zend]]);e=np.linspace(0,1,len(Q));Q[:,0]+=g*tip*sm((e-.72)/.28);Q=clear_(Q,h+.30+up);return Mass(list(P)+list(Q),w,h,**{'N0':96,'prof':LONG,'split':.66,'short':(.80,.95),'soft':2.4,'out':tuple(a),'n':2,'fan':.8,'groove':.8,**k})
R_=np.random.default_rng(7);J=lambda q:R_.uniform(-q,q)
CURT=[];UNDER=[]
# root directions along the part, from just behind the band to the crown
part=lambda k:(.03,np.interp(k,[0,1],[-.12,.62]),np.interp(k,[0,1],[.99,.78]))
for g in(1,-1):
    for i,t in enumerate((0.,.15,.30,.45,.60,.75,.90)):
        CURT.append(longlock(g,t,part(i/6),np.interp(t,[0,.3,.6,1],[108.5,105,102.4,100.6])+(1.5,-1.4,1.8,-1.6,1.2,-1.8,1.5)[(i+3*(g<0))%7],(1.55 if i==0 else (1.9,2.7,1.8,2.6,2.0,2.8,2.0)[(i+(g<0))%7]),(.75,.95,.7,.95,.75,.95,.8)[i],ph=-.9*t+J(.35),tip=(1.6,-1.1,1.3,-1.6,1.4,-1.2,1.)[(i+2*(g<0))%7],hs=(.0,.45,.85,(1.7,1.6,1.2,.8,.62,.62,.62)[i]) if i%2 else (.0,.38,.75,(1.6,1.6,1.0,.7,.5,.5,.5)[i]),seed=100+i+20*(g<0),n=2))
    for i,t in enumerate((.04,.2,.36,.52,.68,.84,.98)):                                       # the layer below: closes every gap and gives the dark depth between the locks
        UNDER.append(longlock(g,t,part(i/6),np.interp(t,[0,.3,.6,1],[110.5,107,104.4,102.6])+J(.7),2.3,.6,inn=1.1,ph=-.9*t+.5+J(.3),amp=.7,seed=200+i+20*(g<0),n=1))
CURT.append(longlock(1,.999,(.01,.66,.75),99.2,2.5,.9,ph=-1.0,tip=-1.6,hs=(.0,.55,.72,.66),seed=140,n=2))
    # a few locks lie over the others and swing a little out of step: without them the back looks combed
for g,t,k_,ze,w,ph,ti in((1,.10,.1,109.5,1.3,.5,1.4),(1,.42,.45,103.5,1.5,.1,-1.6),(1,.72,.7,105.,1.3,-1.5,1.7),(-1,.22,.2,107.,1.5,.3,-1.5),(-1,.55,.5,104.5,1.3,-1.1,1.6),(-1,.85,.8,102.,1.6,-.2,1.5)):CURT.append(longlock(g,t,part(k_),ze,w,.62,ph=ph,tip=ti,up=.55,hs=(.0,.6,.95,1.0),amp=1.1,seed=int(150+t*100+100*(g<0)*.5),n=2))
for g in(1,-1):
    for i,(t,dy,ze,inn) in enumerate(((0.,-.1,113.,1.9),(0.,-.9,116.,3.3),(0.,-.6,119.,4.6))):UNDER.append(longlock(g,t,part(.1),ze,1.5,.6,inn=inn,dy=dy,ph=.3,amp=.6,seed=230+i+5*(g<0),n=1))      # right behind the ear, closes the look from the side
# loose single hairs beside the outline, as on the sheet
LOOSE=[]
for g in(1,-1):
    for i,(t,z0,z1,o) in enumerate(((.02,133,118.5,.95),(.0,124,107.5,1.0))):
        z=np.arange(z0,z1,-1.2);e=np.linspace(0,1,len(z));P=np.array([hang(t,x,.5,1.05,.1*g,g) for x in z]);P[:,0]+=g*(1.75*o*np.sin(np.pi*np.clip(e*1.05,0,1))**.8);LOOSE.append(Mass(list(clear_(P,.45)),.46,.34,n=0,N0=60,prof=([0,.1,.5,.85,1],[.5,.9,1,.6,0]),soft=2,out=(g,.3,0),groove=.3,seed=300+i+5*(g<0)))
# ---- in front of the band: from the part down over the temple, over the top of the ear and behind it
def onG(az,el,h):return s.at(way(az,el),h)
FRONT=[]
for g in(1,-1):
    for i,(r,m,e,w) in enumerate((((3,39),((20,33),(40,18),(58,5),(80,0),(100,-3)),(112,-18),1.35),((3,44),((22,39),(44,25),(63,12),(84,6),(105,1)),(116,-15),1.6),((3,50),((26,48),(48,36),(68,23),(90,16),(110,8)),(120,-10),1.7),((3,58),((30,58),(52,46),(72,33),(94,24),(114,12)),(124,-8),1.9),((4,68),((40,69),(60,58),(80,44),(100,32),(118,18)),(128,-4),2.1))):
        P=[onG(-g*3.5,r[1]+1.,-.5),onG(g*1.0,r[1],.42)]+[onG(g*a,b,(.45,.62,.70,.66,.5)[k]+(.30 if i%2 else -.05)*(1-k/6)) for k,(a,b) in enumerate(m)]+[onG(g*e[0],e[1],.3)];FRONT.append(Mass(P,w,.55,n=3,N0=60,prof=([0,.08,.3,.7,.9,1],[.75,.85,1,1,.7,.2]),soft=2,out=tuple(way(g*3,45)),groove=2.8,fan=.4,split=.8,short=(.9,1.),seed=400+i+10*(g<0)))
for g in(1,-1):      # thin locks on top of the front hair: they carry the flow from the part to the ear
    for i,(e0,m,w) in enumerate(((36,((18,37),(40,22),(60,8),(82,1),(104,-3)),.42),(42,((20,43.5),(43,29.5),(64,15),(86,6),(107,0)),.5),(48,((24,47),(47,34),(68,20),(90,11),(112,4)),.45))):FRONT.append(Mass([onG(g*.8,e0,.45)]+[onG(g*a,b,(.86,.98,1.02,.95,.6)[k]) for k,(a,b) in enumerate(m)],w,.34,n=1,N0=60,prof=([0,.12,.4,.75,1],[.3,.8,1,.8,.2]),soft=2,out=tuple(way(g*40,30)),groove=.6,fan=.5,split=.8,seed=440+i+10*(g<0)))
fr=hd[(n_[q_=='head'][:,1]<-.1)&(hd[:,1]<-3)];FT=cKDTree(fr[:,[0,2]])
def face(x,z,h):d,i=FT.query([x,z],6);w=1/(d+.05)**2;return V(x,(fr[i,1]*w).sum()/w.sum()-h,z)
pf=lambda X,Y:((X-373)/22.,EYE+(408-Y)/22.)
WISP=[]
for i,(q,w,h) in enumerate(((((330,185),(262,250),(228,325),(208,385),(160,418)),.42,(-.5,.75,.75,.7,.55)),(((334,190),(290,240),(268,290),(250,332)),.26,(-.5,.6,.6,.35)),(((412,186),(470,268),(500,340),(537,390),(590,420)),.42,(-.5,.75,.75,.7,.55)),(((408,190),(462,250),(482,296),(500,345)),.26,(-.5,.6,.6,.35)))):WISP.append(Mass([face(*pf(*a),b) for a,b in zip(q,h)],w*1.25,.30,n=1,N0=60,prof=([0,.15,.5,.8,.93,1],[.6,1,1,.8,.5,.1]),soft=2,out=(0,-1,.2),groove=.5,fan=.6,split=.8,seed=500+i))
# ---- small hairs on the real skin: hairline, before and behind the ear, nape
skin=Skin(hd[(hd[:,2]>121)&(hd[:,2]<144)],ax=-1.,ear=(-2.2,2.2,126.,135.4));lay_=skin.lay;EDGE=[];LINE=lambda a:np.interp(a,[4,13,23,33,43,53,62,71,78],[142.2,141.8,140.8,139.2,137.2,135.6,134.7,134.5,134.7])      # the hairline: way around, height
for g in(1,-1):
    for i,a in enumerate(np.arange(3,58,3.6)):
        t=LINE(a)+.35+J(.12);l=9+a*.07;EDGE.append(lay_([(g*(a-3),t-.30+J(.22),-.10),(g*(a+l*.35),t+.45,.12),(g*(a+l),t+1.0,.34),(g*(a+l*1.9),t+1.,.4)],.55,.22,root=.08,seed=600+i+40*(g<0)))      # the hairline: they grow back and out, never straight down
    for i,(a,z,t) in enumerate(((113,134.5,129.),(120,134.5,125.),(130,134,123.6),(142,134,122.8),(155,134,122.2),(170,134,122.))):EDGE.append(lay_([(g*(a-3),z+2,.2),(g*a,z-1.5,.8),(g*(a+2),(z+t)/2,.7),(g*(a+3),t,.1)],1.4,.5,seed=700+i+20*(g<0)))      # behind the ear and the nape
ALL=EDGE+UNDER+FRONT+CURT+LOOSE+WISP
LOOK=[[i%3*600,i//3*600,600,600,a,7,250,124] for i,a in enumerate((0,40,90,140,180,300))]+[[0,1200,600,600,12,6,95,139],[600,1200,600,600,72,4,100,135],[1200,1200,600,600,14,10,80,112]]
if __name__=='__main__':
    import trimesh;O=sys.argv[1]
    if len(sys.argv)<3:
        S=Sculpt(s,ALL,trim=trim,step=float(os.environ.get('STEP',.2)),line=line,base=.45);t=S.high();l=reduce(t,int(os.environ.get('TRIS',19000)),s);S.G=None;S.s=None
        for n,x in(('hi',(np.array(t.vertices),np.array(t.faces))),('lo',(np.array(l.vertices),np.array(l.faces))),('S',S)):pickle.dump(x,open(f'{O}_{n}.pkl','wb'))
    else:
        S=pickle.load(open(O+'_S.pkl','rb'));v,f=pickle.load(open(O+'_lo.pkl','rb'));SZ=int(os.environ.get('SIZE',2048));v,n,u,i=unwrap(trimesh.Trimesh(v,f,process=False),SZ);b=bake(S,v,n,u,i,SZ);paint(S,b,O,BLACK,.3,(104,112,126),.17,.05,hairs=.085);a=np.asarray(Image.open(O+'_c.png')).astype(float).copy();X=b['X'];d=np.degrees(np.arcsin(dr(X)[:,2]));k=.75*np.exp(-(X[:,0]/.075)**2)*(X[:,1]<-6)*sm((d-29)/3);c=a[b['m']];a[b['m']]=c+(np.array([158,112,84.])-c)*k[:,None];Image.fromarray(a.astype(np.uint8)).save(O+'_c.png')      # the part: a thin line of skin between the two sides, only in front of the band
        T=np.frombuffer(base64.b64decode(D['T']),np.uint16).reshape(-1,3);uv=np.frombuffer(base64.b64decode(D['uv']),np.float32).reshape(-1,2)
        ear=lambda X:(X[:,1]>-2.4)&(X[:,1]<2.2)&(X[:,2]>126)&(X[:,2]<135.4)&(abs(X[:,0])>8.6);HT=T[np.isin(q_,['head'])[T].all(1)];clean=scalp(Image.open(os.environ['SKIN']),v_,uv,HT,[Mass([(0,0,0),(0,0,1),(0,0,2)],.1)],(200,150,120),ear,above=lambda X,g:sm((X[:,1]+1.2)/.8)*(1-sm((X[:,2]-131)/1.5))*sm((X[:,2]-117)/2));scalp(clean,v_,uv,HT,      # the painted shadow of the old hair on the neck goes away first
            [q for q in EDGE if q.seed>=700 and q.seed%20>=2],(20,20,22),ear,rag=.05,soft=.6,above=lambda X,g:(X[:,1]<-1.5)*sm((X[:,2]-LINE(np.abs(np.degrees(np.arctan2(X[:,0],-(X[:,1]+1)))))-.05*g)/.5)).save(O+'_skin.png')
        k=np.isin(q_,['head','shirt','chest','arm_l','arm_r']);gl=np.zeros(len(T),bool);n_=n_.copy()
        for a,m,nme in D['grp']:
            if nme=='collar':gl[a//3:(a+m)//3]=1;t_=T[a//3:(a+m)//3].astype(int);c_=np.cross(v_[t_[:,1]]-v_[t_[:,0]],v_[t_[:,2]]-v_[t_[:,0]]);n_[np.unique(t_)]=0;[np.add.at(n_,t_[:,e_],c_) for e_ in range(3)];n_[np.unique(t_)]=nz(n_[np.unique(t_)])
        J_=lambda m:enc(m.astype(np.uint32));json.dump(dict(p=enc(v.astype(np.float32)),n=enc(n.astype(np.float32)),u=enc(u.astype(np.float32)),i=J_(i),hp=enc(v_.astype(np.float32)),hn=enc(n_.astype(np.float32)),hu=enc(uv),hi=J_(T[k[T].all(1)&~gl]),xp=enc(v_.astype(np.float32)),xn=enc(n_.astype(np.float32)),xu=enc(uv),xi=J_(T[gl]),look=LOOK,xc=0xe4e0d8,**(lambda z:dict(lp=enc(z['v']),li=enc(z['i']),lu=enc(z['u'])))(np.load(os.environ['ITEMS']+'/glass.npz'))),open(O+'.json','w'))
