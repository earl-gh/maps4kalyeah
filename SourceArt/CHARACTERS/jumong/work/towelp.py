# the Good Morning towel: terry cloth. Rows of cotton loops, a flat woven band that carries letters and stripes, stitched side hems. The picture is 26 cm wide and 26 cm high, the fringe hangs from its lower edge
import numpy as np,glob,sys
from PIL import Image,ImageDraw,ImageFont
import scipy.ndimage as nd
Q=2048;cm=Q/26.;rg=np.random.default_rng(5);sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
yy,xx=np.mgrid[0:Q,0:Q].astype(np.float32);X=xx/cm;Z=(Q-1-yy)/cm
def noi(s,seed):
    n=nd.gaussian_filter(np.random.default_rng(seed).random((Q//4,Q//4)),s*cm/4,mode='wrap');n=(n-n.mean())/n.std();return nd.zoom(n,4,order=1).astype(np.float32)
# --- loops: every loop is a small soft arch of yarn, brushed a little to its own side
def loops(w,h,seed,jit):
    nx=int(26/w)+3;nz=int(26/h)+3;r=np.random.default_rng(seed);ox=r.uniform(-jit,jit,(nz,nx))*w;oz=r.uniform(-jit,jit,(nz,nx))*h;an=r.normal(0,.20,(nz,nx))+.16*np.sin(np.arange(nx)*.21+np.arange(nz)[:,None]*.13);sz=r.uniform(.93,1.12,(nz,nx));to=r.normal(0,1,(nz,nx))
    H=np.full((Q,Q),-1.,np.float32);T=np.zeros((Q,Q),np.float32);CX=np.zeros((Q,Q),np.float32);CZ=np.zeros((Q,Q),np.float32);r0=np.floor(Z/h).astype(int)
    for dr in(-1,0,1,2):
        r_=np.clip(r0+dr,0,nz-1);sh=(r_&1)*.5*w;c0=np.floor((X-sh)/w).astype(int)
        for dc in(-1,0,1,2):
            c_=np.clip(c0+dc,0,nx-1);x0=c_*w+sh+ox[r_,c_];z0=r_*h+oz[r_,c_];a=an[r_,c_];s=sz[r_,c_];dx=X-x0;dz=Z-z0;p=(dx*np.cos(a)+dz*np.sin(a))/(w*.62*s);q=(-dx*np.sin(a)+dz*np.cos(a))/(h*1.02*s);d=p*p+q*q
            # round yarn, with the dent between its two legs and a tip that hangs over the row below
            v=np.sqrt(np.clip(1-d,0,1))*(1-.28*np.exp(-(p/.26)**2)*sm((q+.8)/.9))+.18*sm(-q)*(d<1)+.06*to[r_,c_]*(d<1);v=np.where(d<1,v,-1.);k=v>H;H=np.where(k,v,H);T=np.where(k,to[r_,c_],T);CX=np.where(k,x0,CX);CZ=np.where(k,z0,CZ)
    return np.clip(H,0,1.3),T,CX,CZ
LW,LH=.40,.36;H,T,CX,CZ=loops(LW,LH,3,.09);H=nd.gaussian_filter(H,3.0)
# --- letters and stripes
def pic():
    m=Image.new('L',(Q,Q),0);d=ImageDraw.Draw(m)
    for z,h in((1.55,.62),(2.55,.17),(6.35,.17),(6.90,.62)):d.rectangle([0,Q-(z+h)*cm,Q,Q-z*cm],fill=255)
    f=sorted(glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf',recursive=True))[0];ft=ImageFont.truetype(f,300);tx='GOOD MORNING';w=0;L=[];sp=26
    for c in tx:
        b=ft.getbbox(c);a=ft.getlength(c) if c==' ' else b[2]-b[0];L.append((c,w,b));w+=(a*.62 if c==' ' else a)+sp
    t=Image.new('L',(int(w+40),400),0);e=ImageDraw.Draw(t)
    for c,x,b in L:
        if c!=' ':e.text((20+x-b[0],40),c,font=ft,fill=255)
    bb=t.getbbox();t=t.crop(bb);t=np.asarray(t.resize((int(Q*.84),int(2.45*cm)),Image.LANCZOS)).astype(float)/255;t=np.pad(t,30);t=sm((nd.gaussian_filter(t,7)-.40)/.2)      # round corners, a little fat, as woven letters are
    a=np.asarray(m).astype(float)/255;y=int(Q-(3.28+2.45)*cm)-30;x=(Q-t.shape[1])//2;a=a.copy();a[y:y+t.shape[0],x:x+t.shape[1]]=np.maximum(a[y:y+t.shape[0],x:x+t.shape[1]],t);return a
RD=pic()
# thin blue lines down both long sides, as on the towels sold in the shops
ed=np.minimum(X,26-X);BL=sm((.075-np.abs(ed-.80))/.03)+sm((.075-np.abs(ed-1.08))/.03)
band=sm((Z-1.05)/.10)*(1-sm((Z-7.95)/.10));hem=1-sm((ed-1.32)/.08);flat=np.clip(np.maximum(band,hem),0,1)
# yarn colors do not end in a sharp line: threads of the weave reach over by one place
th=.085;ix=np.floor(X/th);iz=np.floor(Z/th);wv=((ix+iz)%2)
wob=lambda A,sx,sz:nd.map_coordinates(A,[np.clip(yy+sz*cm,0,Q-1),np.clip(xx+sx*cm,0,Q-1)],order=1)
r1=np.random.default_rng(8).uniform(-1,1,(int(26/th)+3,int(26/th)+3));RDw=wob(RD,(r1[iz.astype(int),ix.astype(int)]*.014),(r1.T[iz.astype(int),ix.astype(int)]*.014));RDw=nd.gaussian_filter(RDw,1.1)
BLw=wob(BL,r1[iz.astype(int),ix.astype(int)]*.016,0*X);BLw=nd.gaussian_filter(BLw,1.2)
# --- height in cm
cl1,cl2=noi(.9,21),noi(2.6,22);pile=.10*H*(1+.10*cl1+.08*cl2)+.018*cl1+.040*cl2
px=np.abs(np.sin(X*np.pi/th));pz=np.abs(np.sin(Z*np.pi/th));weave=.010*np.where(wv>0,px**.7*(.5+.5*pz),pz**.7*(.5+.5*px));fl=-.020+weave+.018*RDw+.012*cl2
st=np.exp(-((ed-.46)/.05)**2)*sm((np.sin(Z*np.pi/.26)+.15)/.3);fl=fl+hem*(.030*np.sin(np.clip(ed/.55,0,1)*np.pi))+.020*st*hem
hh=pile*(1-flat)+fl*flat
# --- color, painted: deep warm gray between the loops, cream on the loops, light only on the tips
C0=np.array([124,115,108.]);C1=np.array([183,174,158.]);C2=np.array([212,205,189.])
t=np.clip(H,0,1);col=C0+(C1-C0)*sm((t-.18)/.60)[...,None];col=col+(C2-col)*(sm((t-.70)/.40)*.9)[...,None];col*=(1+.012*T+.018*cl1+.022*cl2)[...,None]
fw=(np.array([188,180,164.])*(1+.07*(weave/.010-.55)+.015*cl2+.02*r1[iz.astype(int),ix.astype(int)])[...,None]);fw*=(1-.22*st*hem)[...,None]
ao=np.exp(-((np.minimum(np.abs(Z-1.05),np.abs(Z-7.95)))/.16)**2)*.20*(1-hem);co=col*(1-flat[...,None])+fw*flat[...,None];co*=(1-ao*flat)[...,None]
red=np.array([158,42,44.]);blue=np.array([66,92,140.]);fade=np.clip(.90+.035*cl1-.10*(1-weave/.010)*.6,.62,.97);rs=red*(1+.10*(weave/.010-.5)+.03*cl2)[...,None]
a=(RDw*fade*(1-sm((.62-ed)/.05)))[...,None];co=co*(1-a)+rs*a;a=(np.clip(BLw,0,1)*.85*(1-.0*band)*(1-RDw))[...,None];co=co*(1-a)+blue*a
# used cotton: a little gray and warm towards the hem and where it lies on the neck
g=.05*np.sin(X/26*np.pi*6.2+2+.25*cl2)*sm((22-Z)/8)+sm((3.-Z)/3)*.06+sm((Z-19)/6)*.05+.02*np.clip(cl2,0,2);co=co*(1-g[...,None]*np.array([.7,1.,1.35]))
O=lambda a:Image.fromarray(a.clip(0,255).round().astype(np.uint8))
O(co).save('site/t.png');gy,gx=np.gradient(nd.gaussian_filter(hh,.8)*cm);k=1.2;N=np.stack([-gx*k,gy*k,np.ones_like(gx)],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);O((N+1)*127.5).save('site/tn.png');print('towel painted')
