# the crunch between the eyes while a hero aims with one eye shut. Run it LAST, after every bake of the cloth folds: it owns the blue of w2.png.
# python crunch.py HEROFOLDER facedump.json [check]     sizes follow the distance between the eyes, so one tool fits every hero
import json,sys,numpy as np
from PIL import Image
h,dump=sys.argv[1:3];chk='check' in sys.argv;d=json.load(open(dump));V=np.array(d['V']).reshape(-1,3);uv=np.array(d['uv']).reshape(-1,2);T=np.array(d['T']).reshape(-1,3)
g=d['grp'][0];T=T[:g[1]//3];ex,ey,ez=d['eyes']['l'];K=abs(ex)/4.05;P={'nrd':dict(up=0.,gain=.9,z=1.),'jum':dict(up=-.15,gain=.62,z=.80)}.get(h,dict(up=0.,gain=.9,z=1.));K*=P['z']
ball=np.zeros(len(V),bool);ball[[i for i in d['ball'] if i<len(V)]]=1
OPEN=.30;S=2048;f=h+'/site/w2.png';im=Image.open(f).convert('RGB');W=np.asarray(im.resize((S,S),Image.BICUBIC) if im.size[0]!=S else im).copy()
def crease(x,z):      # the drawing of Narda's first crunch: two upright folds, two short ones over the root of the nose
    x=x/K;z=(z-ez)/K+133.12-P['up'];c=0*x
    for s in(1,-1):
        cx=s*(.62+.10*(z-136)+.05*(z-136)**2);c=c-.85*np.exp(-((x-cx)/.25)**2)*np.exp(-((z-136.)/1.35)**4)+.35*np.exp(-((x-cx-s*.42)/.30)**2)*np.exp(-((z-136.)/1.5)**4)
    for zz,a in((133.75,.62),(133.05,.42)):c=c-a*np.exp(-((z-zz-.10*x*x)/.15)**2)*np.exp(-(x/1.15)**4)
    t=np.clip((x+.75)/1.5,0,1);return c*P['gain']*(OPEN+(1-OPEN)*t*t*(3-2*t))      # the shut left eye (x above 0) squeezes, the side of the open eye folds less
c=V[T];k=(abs(c[:,:,0]).min(1)<2.6*K)&(c[:,:,1].max(1)<ey-.2)&(c[:,:,2].max(1)>ez-1.5*K)&(c[:,:,2].min(1)<ez+5.6*K)&~ball[T].any(1);A=np.zeros((S,S));M=np.zeros((S,S),bool)
for t in T[k]:
    p=V[t];q=uv[t]%1;x=q[:,0]*S-.5;y=(1-q[:,1])*S-.5
    if np.ptp(x)>S/2 or np.ptp(y)>S/2:continue
    yy,xx=np.mgrid[int(max(y.min()-2,0)):int(min(y.max()+3,S)),int(max(x.min()-2,0)):int(min(x.max()+3,S))];D=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
    if abs(D)<1e-9 or not xx.size:continue
    b=((xx-x[0])*(y[2]-y[0])-(x[2]-x[0])*(yy-y[0]))/D;e=((x[1]-x[0])*(yy-y[0])-(xx-x[0])*(y[1]-y[0]))/D;a=1-b-e;L=np.minimum(np.minimum(a,b),e);pad=2/max(np.hypot(np.ptp(x),np.ptp(y)),2);m=(L>=0)|((L>=-pad)&~M[yy,xx])
    v=crease(a*p[0,0]+b*p[1,0]+e*p[2,0],a*p[0,2]+b*p[1,2]+e*p[2,2]);A[yy[m],xx[m]]=v[m];M[yy[m&(L>=0)],xx[m&(L>=0)]]=1
new=(127+np.clip(A,-1,1)*110).round().astype(np.uint8);cur=W[...,2].astype(int)
hit=A<-.25;stray=(abs(cur-127)>6)&(abs(A)<.02);ok=im.size[0]==S and hit.sum()>100 and abs(cur-new.astype(int)).max()<=2
print(h,'eye size',round(K,2),'crease pixels',int(hit.sum()),'| in the file now:','OK' if ok else 'MISSING OR OVERWRITTEN','| foreign pixels',int(stray.sum()))
if chk:sys.exit(0 if ok else 1)
W[...,2]=new;Image.fromarray(W).save(f,optimize=True);print('  written',f)
