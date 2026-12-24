# original print for her shirt: a Piko court, the hopping stone and a morning sun. Drawn by code, no outside art
import json,base64,numpy as np,math
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as nd
S=40;W,H=30,34;X0,Z1=-15,114   # cm window on the chest, S pixels a cm
def P(x,z):return((x-X0)*S,(Z1-z)*S)
art=Image.new('RGBA',(W*S,H*S),(0,0,0,0));d=ImageDraw.Draw(art)
G=(58,104,52);GD=(35,68,38);R=(200,52,44);Y=(244,178,56);YL=(252,214,120);C=(250,246,232);B=(96,66,46)
cx=.3
# sun with rays behind the court
c0=(cx,101.6);r=5.6
for i in range(13):
    a=math.radians(-4+i*188/12);w=math.radians(4.6);L=9.7 if i%2==0 else 8.5
    d.polygon([P(c0[0]+math.cos(a-w)*(r+.9),c0[1]+math.sin(a-w)*(r+.9)),P(c0[0]+math.cos(a)*L,c0[1]+math.sin(a)*L),P(c0[0]+math.cos(a+w)*(r+.9),c0[1]+math.sin(a+w)*(r+.9))],fill=Y+(255,))
x,z=P(*c0);d.ellipse([x-r*S,z-r*S,x+r*S,z+r*S],fill=Y+(255,));d.ellipse([x-(r-.8)*S,z-(r-.8)*S,x+(r-.8)*S,z+(r-.8)*S],fill=YL+(255,))
# the court lies on the ground and runs to the sun: rows by depth
zb,zt=91.6,104.2;wb,wt=6.9,3.5
def pt(u,v):
    k=v/(v+(1-v)*wb/wt*1.0) if v>0 else 0;k=v*1.0/(wb/wt-(wb/wt-1)*v) if v<1 else 1
    k=(v*wb/wt)/(1+(wb/wt-1)*v);h=wb+(wt-wb)*k;return P(cx+u*h,zb+(zt-zb)*k)
def quad(u0,u1,v0,v1,f):
    d.polygon([pt(u0,v0),pt(u1,v0),pt(u1,v1),pt(u0,v1)],fill=f+(255,))
rows=[(-.42,.42,1),(-.84,.84,2),(-.42,.42,1),(-.84,.84,2),(-.42,.42,1)];n=len(rows);m=.035
for pas in(0,1):
    v=0
    for i,(a,b,k) in enumerate(rows):
        v1=(i+1)/n
        if pas==0:quad(a-.09,b+.09,v-.02*(i==0),v1+.02,GD)
        else:
            for j in range(k):
                u0=a+(b-a)*j/k;u1=a+(b-a)*(j+1)/k;quad(u0+m,u1-m,v+.012,v1-.012,G if (i+j)%2==0 else C)
        v=v1
# the stone hops: a dotted arc and three landings
arc=[(-9.6,94.2),(-5.6,97.6),(-1.2,95.6)]
def hop(p,q,h,n0,r0):
    for i in range(1,n0):
        t=i/n0;x=p[0]+(q[0]-p[0])*t;z=p[1]+(q[1]-p[1])*t+4*h*t*(1-t);X,Zz=P(x,z);rr=r0*S;d.ellipse([X-rr,Zz-rr,X+rr,Zz+rr],fill=R+(255,))
sx,sz=8.3,97.4;hop((3.2,93.0),(sx-.5,sz-1.3),2.6,6,.36)
def blob(x,z,s,f):
    a=np.linspace(0,2*np.pi,60);rr=s*(1+.07*np.sin(3*a+.6)+.05*np.sin(5*a+2));d.polygon([P(x+math.cos(t)*q*1.18,z+math.sin(t)*q*.88) for t,q in zip(a,rr)],fill=f+(255,))
blob(sx,sz,2.15,GD);blob(sx,sz,1.8,R);blob(sx-.45,sz+.55,.55,(236,120,96))
# letters built from strokes
def stroke(ps,w,f):
    q=[P(*p) for p in ps];d.line(q,fill=f+(255,),width=int(w*S),joint='curve')
    for x,z in q:d.ellipse([x-w*S/2,z-w*S/2,x+w*S/2,z+w*S/2],fill=f+(255,))
bz,hz=85.9,4.0
def letter(ch,x):
    t=bz+hz;mi=bz+hz*.46
    a=np.linspace(np.pi/2,-np.pi/2,16);bowl=[(x+1.2+math.cos(k)*1.05,(t+mi)/2+math.sin(k)*(t-mi)/2) for k in a]
    if ch=='P':return[[(x,bz),(x,t)],[(x,t)]+bowl+[(x,mi)]]
    if ch=='I':return[[(x,bz),(x,t)]]
    if ch=='K':return[[(x,bz),(x,t)],[(x+2.3,t),(x+.1,mi+.05)],[(x+.8,mi+.6),(x+2.4,bz)]]
    if ch=='O':
        k=np.linspace(0,2*np.pi,40);return[[(x+1.55+math.cos(q)*1.55,bz+hz/2+math.sin(q)*hz/2) for q in k]]
for w,f in((1.75,GD),(1.05,C)):
    for ch,x in(('P',-6.1),('I',-1.9),('K',.4),('O',4.4)):
        for s in letter(ch,x+.05):stroke(s,w,f)
A=np.array(art).astype(float)
# a printed feel: tiny holes of the weave, soft edge
rng=np.random.default_rng(4);nz=nd.gaussian_filter(rng.random(A.shape[:2]),2.2);nz=(nz-nz.min())/np.ptp(nz);A[...,3]*=np.where(nz<.27,.55,.96);A[...,3]=nd.gaussian_filter(A[...,3],1.2)
Image.fromarray(A.astype(np.uint8)).save('print.png')
T=np.load('shirt_tex.npz');pos,cov,nr=T['pos'],T['cov'],T['nr'];im=np.array(Image.open('site/a_old.png').convert('RGB')).astype(float)
hs=im.max(2)-im.min(2);x,y,z=pos[...,0],pos[...,1],pos[...,2]
zone=cov&(y<-2)&(z>80)&(z<113)&(np.abs(x)<17.5)&(np.abs(x)<12.6+np.clip((100-z)*.4,0,5));bad=zone&((hs>14)|(im.mean(2)<205));bad=nd.binary_dilation(bad,iterations=3)&zone
# clean white cloth: the light tone of the cloth around it, from points near in space
ok=cov&~zone&(hs<14)&(im.mean(2)>205)&(z>78);from scipy.spatial import cKDTree
I=np.argwhere(ok);I=I[rng.choice(len(I),30000,replace=False)];kt=cKDTree(pos[I[:,0],I[:,1]]);J=np.argwhere(zone);D,K=kt.query(pos[J[:,0],J[:,1]],k=60);w=1/(D+2)**2;col=im[I[:,0],I[:,1]][K];cl=(col*w[...,None]).sum(1)/w.sum(1)[:,None]
o=im.copy();o[J[:,0],J[:,1]]=cl+rng.normal(0,1.1,(len(J),1))
# print on the front
px=((x-X0)*S);pz=((Z1-z)*S);f=cov&(nr[...,1]<-.05)&(y<-1)&(px>0)&(px<W*S-1)&(pz>0)&(pz<H*S-1)
Af=nd.gaussian_filter(A,(1.2,1.2,0));pr=A.copy();pr[...,:3]*=A[...,3:]/255;smp=[nd.map_coordinates(nd.gaussian_filter(pr[...,c],1.6),[pz[f],px[f]],order=1) for c in range(4)];al=smp[3]/255
base=o[f];light=(base.mean(1)/base.mean()).clip(.85,1.08)
for c in range(3):o[...,c][f]=base[:,c]*(1-al)+smp[c]*light
# the padding beside the islands takes the new colour of its nearest cloth point
allc=np.load('all_cov.npy');pad=~allc;dd,ii=nd.distance_transform_edt(~cov,return_indices=True);da,ia=nd.distance_transform_edt(~allc,return_indices=True);m=pad&(dd<14)&(dd<=da+.01);o[m]=o[ii[0][m],ii[1][m]]
Image.fromarray(o.clip(0,255).astype(np.uint8)).save('a_new.png')
fr=cov&(nr[...,1]<-.1);q=12;v=np.full((60*q,50*q,3),90,np.uint8);p=pos[fr];i=((p[:,0]+25)*q).astype(int);k=((125-p[:,2])*q).astype(int);g=(i>=0)&(i<50*q)&(k>=0)&(k<60*q);v[k[g],i[g]]=o.clip(0,255).astype(np.uint8)[fr][g];Image.fromarray(v).save('sh1.png')
