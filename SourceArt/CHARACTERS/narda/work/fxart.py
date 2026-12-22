# Draws Narda's effect sheet: one 1024 picture with everything her three skills need. Original art, chalk look.
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter as G
R=np.random.default_rng(11);SS=2;W=1024*SS
g0=G(R.random((W,W)),1.3);g0=(g0-g0.min())/np.ptp(g0);g1=G(R.random((W,W)),7);g1=(g1-g1.min())/np.ptp(g1);grain=np.clip((g0*.62+g1*.38-.36)/.13,0,1)
C=np.zeros((W,W,4));C[...,:3]=1
def wob(p,a):
    p=np.array(p,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(int(d[-1]/6),2);t=np.linspace(0,d[-1],n);q=np.c_[np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])];o=G(R.normal(0,1,(n,2)),(9,0),mode='nearest');o/=np.abs(o).max()+1e-6;return q+o*a
def layer(box):
    x,y,s=box;return Image.new('L',(s*SS,s*SS),0)
def put(box,m,col,chalk=1.,hard=.0):
    x,y,s=[v*SS for v in box];a=np.asarray(m,float)/255;gr=grain[y:y+s,x:x+s];e=G(a,2.2);a=np.clip(a*.35+e*.75,0,1)*(1-chalk+chalk*(.30+.70*gr));a=np.maximum(a,hard*np.asarray(m,float)/255);D=C[y:y+s,x:x+s];k=a[...,None];o=D[...,3:]*(1-k)+k;D[...,:3]=np.where(o>1e-4,(np.array(col)*k+D[...,:3]*D[...,3:]*(1-k))/np.maximum(o,1e-4),D[...,:3]);D[...,3:]=o
def line(m,pts,w,wb=3,close=False):
    d=ImageDraw.Draw(m);p=[(x*SS,y*SS) for x,y in pts];p=p+[p[0]] if close else p;q=wob(p,wb*SS);w=int(w*SS);d.line([tuple(v) for v in q],fill=255,width=w,joint='curve')
    for v in(q[0],q[-1]):d.ellipse([v[0]-w/2,v[1]-w/2,v[0]+w/2,v[1]+w/2],fill=255)
WH,YE,PK,BL=(1,.985,.94),(1,.83,.30),(1,.55,.62),(.50,.80,1)
# 1. piko court, 512 by 512 (used 1 wide by 2 long): three boxes, a crossed pair, the half moon
b=(0,0,512);X0,X1=136,376;f=layer(b);d=ImageDraw.Draw(f)
for i,(y,c) in enumerate(((416,YE),(336,BL),(256,PK))):
    f=layer(b);ImageDraw.Draw(f).rectangle([(X0+46)*SS,(y+5)*SS,(X1-46)*SS,(y+75)*SS],fill=150);put(b,f,c)
m=layer(b)
for y in(496,416,336,256):line(m,[(X0+40,y),(X1-40,y)],13)
line(m,[(X0+40,256),(X0+40,496)],13);line(m,[(X1-40,256),(X1-40,496)],13)
line(m,[(X0,256),(X0,128),(X1,128),(X1,256)],13,close=True);line(m,[(X0,256),(X1,128)],11);line(m,[(X0,128),(X1,256)],11)
a=np.linspace(np.pi,0,30);line(m,[(256+120*np.cos(t),128-104*np.sin(t)) for t in a],13);put(b,m,WH,.9)
m=layer(b)
line(m,[(248,440),(258,430),(258,476)],9,1);line(m,[(238,358),(250,348),(268,356),(262,374),(240,396),(272,396)],9,1);line(m,[(240,272),(266,270),(250,290),(268,302),(256,320),(238,314)],9,1)
s=[(256+(26 if i%2==0 else 11)*np.sin(i*np.pi/5),78-(26 if i%2==0 else 11)*np.cos(i*np.pi/5)) for i in range(10)];line(m,s,9,1,True);put(b,m,WH,.6,.4)
# 2. big chalk ring for the duel
b=(512,0,512);m=layer(b);T=np.linspace(0,2*np.pi,90)
for r,w in((238,11),(214,5)):line(m,[(256+r*np.cos(t),256+r*np.sin(t)) for t in T],w,4)
put(b,m,WH,.85)
for k in range(12):
    t=k*np.pi/6+.26;m=layer(b);line(m,[(256+r*np.cos(t),256+r*np.sin(t)) for r in(176,200)],13,1);put(b,m,(YE,PK,BL)[k%3],.8)
m=layer(b);line(m,[(76,256),(436,256)],6);put(b,m,WH,.9)
# 3. rock, paper, scissors, drawn like stickers with a dark edge so they read on any map
def hand(b,kind,col):
    cap=[]                                                        # x0,y0,x1,y1,radius on a 200 card
    if kind=='rock':cap=[(72,104,128,104,34),(70,80,70,92,15),(90,74,90,90,15),(110,74,110,90,15),(130,80,130,94,14),(66,118,104,122,13),(84,140,116,150,26)]
    if kind=='paper':cap=[(82,116,120,116,30),(68,98,56,52,11),(88,90,84,34,11),(108,90,112,34,11),(126,98,140,50,11),(72,126,40,100,11),(88,146,114,154,24)]
    if kind=='scissors':cap=[(82,118,118,118,30),(84,98,62,36,12),(108,96,134,38,12),(124,106,122,116,13),(72,122,108,128,12),(88,146,114,154,24)]
    m=layer(b);d=ImageDraw.Draw(m);s=b[2]/200*SS
    def draw(g,ex):
        d=ImageDraw.Draw(g)
        for x0,y0,x1,y1,r in cap:
            r=r+ex;v=np.array([y0-y1,x1-x0],float);n=np.linalg.norm(v);v=v/n*r if n else v
            for x,y in((x0,y0),(x1,y1)):d.ellipse([(x-r)*s,(y-r)*s,(x+r)*s,(y+r)*s],fill=255)
            if n:d.polygon([((x0+v[0])*s,(y0+v[1])*s),((x1+v[0])*s,(y1+v[1])*s),((x1-v[0])*s,(y1-v[1])*s),((x0-v[0])*s,(y0-v[1])*s)],fill=255)
        return g
    put(b,draw(layer(b),9),(.16,.12,.20),0,1);put(b,draw(layer(b),5),WH,0,1);put(b,draw(layer(b),0),col,.25,.8)
    e=layer(b);L=dict(rock=[((80,76),(80,98)),((100,74),(100,96)),((120,78),(120,98)),((62,130),(112,133))],paper=[((72,118),(104,108)),((104,108),(132,112)),((84,134),(122,126))],scissors=[((94,104),(98,92)),((66,134),(112,140)),((114,102),(114,118))])[kind]
    for p,q in L:line(e,[(p[0]*b[2]/200,p[1]*b[2]/200),(q[0]*b[2]/200,q[1]*b[2]/200)],4*b[2]/200,.5)
    put(b,e,(.16,.12,.20),.1)
hand((0,512,256),'rock',YE);hand((256,512,256),'paper',BL);hand((512,512,256),'scissors',PK)
# 4. pop star, with soft middle
b=(768,512,256);m=layer(b);P=[(128+r*np.sin(i*np.pi/8),128-r*np.cos(i*np.pi/8)) for i in range(16) for r in[(122 if i%4==0 else 92) if i%2==0 else 46]];ImageDraw.Draw(m).polygon([(x*SS,y*SS) for x,y in P],fill=255);put(b,m,YE,.15,.6)
m=layer(b);P=[(128+(x-128)*.66,128+(y-128)*.66) for x,y in P];ImageDraw.Draw(m).polygon([(x*SS,y*SS) for x,y in P],fill=255);put(b,m,(1,1,.96),0,1)
# 5. chalk puff, 6. small star, 7. chalk dash, 8. flag
def soft(b,f,col):
    x,y,s=[v*SS for v in b];yy,xx=np.mgrid[0:s,0:s]/s*2-1;a=f(xx,yy).clip(0,1);C[y:y+s,x:x+s,:3]=col;C[y:y+s,x:x+s,3]=a
soft((0,768,256),lambda x,y:np.clip(1.25-1.5*np.sqrt((x**2+y**2))-.55*(g1[:512,:512]-.5)*2,0,1)*(.55+.45*grain[:512,:512]),WH)
b=(256,768,256);m=layer(b);P=[(128+(110 if i%2==0 else 48)*np.sin(i*np.pi/5),134-(110 if i%2==0 else 48)*np.cos(i*np.pi/5)) for i in range(10)];ImageDraw.Draw(m).polygon([(x*SS,y*SS) for x,y in P],fill=255);put(b,m.filter(ImageFilter.GaussianBlur(3)),YE,.35,.55);line(m:=layer(b),P,9,1,True);put(b,m,WH,.3,.6)
soft((512,768,256),lambda x,y:np.clip(1.15-(abs(y)/(.62*(1-np.clip(x,-1,1)*.0)))**2.2,0,1)*np.clip((x+1)/1.5,0,1)**1.3*(.5+.5*grain[512:1024,:512]),WH)
b=(768,768,256);m=layer(b);ImageDraw.Draw(m).polygon([(v*SS,w*SS) for v,w in((14,18),(242,18),(128,236))],fill=255);put(b,m,WH,.12,.8)
im=Image.fromarray((C.clip(0,1)*255).astype('uint8')).resize((1024,1024),Image.LANCZOS);im.save('../fx/T_FX_Narda_Sheet.png')
bg=Image.new('RGBA',(1024,1024),(96,104,110,255));bg.alpha_composite(im);bg.convert('RGB').resize((900,900)).save('../out/fxsheet.jpg')
