"""Narda: hairband, glasses, necklace.  HERO=narda.json python3 items.py OUT
Places come from the old items of the hero, shapes and colors from the character sheet. Writes OUT/cloth (band, cord, stone) and OUT/metal (wire, pads, tips, glass)."""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../scripts'))
from propkit import *
from scipy.interpolate import PchipInterpolator as I_
O=sys.argv[1];pc=lambda x,y,q:np.stack([I_(x,np.array(y,float)[:,k])(q) for k in range(np.array(y).shape[1])],-1) if np.ndim(y[0]) else I_(x,y)(q)
# ================= hairband: a wide soft tube of white cotton, gathered behind the ears
A=[0,10,20,30,40,50,60,70,80,92]                                  # way from the top to the ear
FR=[(0,-10.1,145.0),(1.9,-10.0,144.85),(3.9,-9.4,144.3),(5.9,-8.4,143.2),(7.7,-7.1,141.5),(9.0,-5.6,139.6),(9.9,-3.9,137.7),(10.25,-2.0,135.7),(10.2,.2,133.7),(9.5,2.6,131.6)]      # front edge
BK=[(0,-3.0,149.3),(2.4,-2.9,149.05),(4.7,-2.4,147.9),(6.9,-1.7,146.2),(8.7,-.8,144.),(10.0,.2,141.4),(10.7,1.1,138.7),(10.8,1.9,136.3),(10.4,2.7,133.9),(9.6,3.9,131.9)]          # back edge
n=53;a=np.linspace(-92,92,n);s=np.sign(a+1e-9);F,B=(pc(A,E,np.abs(a)) for E in(FR,BK));F[:,0]*=s;B[:,0]*=s
C=(F+B)/2;W=np.linalg.norm(B-F,axis=1);mid=V(0,-1.,134.);T=nz(np.gradient(C,axis=0));X=nz(B-F);N=np.cross(T,X);N*=np.sign((N*(C-mid)).sum(1))[:,None]
m=29;u=np.linspace(0,1,m);tt=a/92;pin=sm((np.abs(tt)-.45)/.5)      # 1 where it is gathered
fold=np.zeros((n,m))
for c0,am,wd,ph,sl in((.20,.9,.085,.3,.05),(.41,1.,.10,1.9,-.07),(.63,.95,.095,3.1,.06),(.82,.8,.075,4.4,-.04)):
    c=c0+sl*np.sin(tt*2.4+ph)+.02*np.sin(tt*7+ph*2);k=(am*(.55+.45*np.cos(tt*3.1+ph)**2)*(1+.35*pin))[:,None];d=(u[None]-c[:,None])/wd;fold+=k*(np.exp(-d*d)-.85*np.exp(-((d-1.25)/.55)**2))      # a soft roll with a sharp valley on one side
bulge=.42*np.sin(np.pi*u)**.6;h=bulge[None]*(1-.2*pin)[:,None]+.17*fold*np.sin(np.pi*u)[None]**.35
top=F[:,None]+(B-F)[:,None]*u[None,:,None]+N[:,None]*h[...,None];bott=F[:,None]+(B-F)[:,None]*(.02+.96*u[::-1][None,:,None])+N[:,None]*(-.10+.55*bulge[::-1])[None,:,None]

# nobody sees the inner side: a quarter of the net is enough
inn=bott[:,4:-1:4];G=np.concatenate([top,inn,top[:,:1]],1);fo=np.concatenate([fold,0*inn[...,0]-.6,fold[:,:1]],1);cap=lambda g:np.concatenate([np.repeat(g[:1].mean(1,keepdims=True),g.shape[1],1),g,np.repeat(g[-1:].mean(1,keepdims=True),g.shape[1],1)]);G=cap(G);fo=np.concatenate([fo[:1],fo,fo[-1:]])
p=Prop(seed=6,size=2048);p.add('band',G,'cotton',maps={'fold':np.clip(fo,-1,1.2)},density=1.);os.makedirs(O,exist_ok=True);np.save(O+'/band.npy',np.stack([bott[:,::-1],top]))
# ================= necklace: plaited brown rope, gray river stone, an X tie round it. The design of the hero stays, only shape and paint are new
R=[(0,5.35,119.6),(1.5,5.2,119.62),(2.8,4.75,119.55),(4.1,3.95,119.45),(4.95,2.1,118.95),(5.6,-.3,117.6),(5.5,-1.95,116.55),(4.4,-4.6,115.0),(2.75,-7.05,113.0),(1.1,-8.95,111.4),(.40,-9.75,110.72),(.12,-10.0,110.35)]
rope=dict(base=(150,106,62),lay_=.34)
def plait(name,P,wide,thick,r,turn=2.05,step=.36,den=1.):
    """three strands that really pass over each other: each swings side to side, and in and out twice as fast"""
    C=line(P,step);T,B,N=frames(C,nz(np.stack([C[:,0],C[:,1]-1.,1.2+0*C[:,0]],1)));s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]
    for k in range(3):a=2*np.pi*(s/turn+k/3);p.add(name+str(k),sweep(C+B*(wide*np.sin(a))[:,None]+N*(thick*np.sin(2*a))[:,None],ring(5,r*1.04,r*.94),N),'cord',density=den,tint=((1.,1.,1.),(.93,.92,.9),(1.07,1.06,1.03))[k],**rope)
full=[(-x,y,z) for x,y,z in R[:0:-1]]+R
plait('rope',full,.165,.085,.135)
SC=V(0,-10.38,107.75);tl=nz(V(0,.36,1.));fw=nz(V(0,-1.,.36));rt=V(1,0,0)
rng=np.random.default_rng(11);FL=[(nz(V(*d)),k) for d,k in(((.55,.9,.45),.93),((-.7,.75,.25),.95),((.1,1.,-.65),.93),((-.35,.8,.85),.94),((.9,.3,-.4),.955),((-.85,.2,-.5),.95),((.75,.15,.7),.96),((0,-1,0),.86))]
def stone(d,h=0.):
    """river stone: a flat egg with a few flats worn into it. d: direction (side, front, up)"""
    d=nz(np.asarray(d,float));q=np.abs(d/V(1.46,.80,1.72));r=(q**2.3).sum(-1)**(-1/2.3);r=r*(1-.05*d[...,2]+.025*np.sin(3*d[...,0]+1)*d[...,2]);E=d*r[...,None]/V(1.46,.80,1.72)
    m=np.ones(r.shape)
    for f,k in FL:c=(E@f)/k;m=np.minimum(m,1/np.maximum(1+.5*(np.log1p(np.exp((c-1)*22))/11),1))
    r=r*m+h;return SC+rt*(d[...,0]*r)[...,None]+fw*(d[...,1]*r)[...,None]+tl*(d[...,2]*r)[...,None]
e,q=np.meshgrid(np.linspace(0,np.pi,21),np.linspace(0,2*np.pi,31),indexing='ij');Gs=stone(np.stack([np.cos(q)*np.sin(e),np.sin(q)*np.sin(e),np.cos(e)],-1));Gs[:,-1]=Gs[:,0];p.add('stone',Gs,'river',density=1.8)
for n_,g in(('xa',1),('xb',-1)):      # two closed ties, one over the other where they cross in front
    k=np.linspace(0,2*np.pi,43);ax=nz(V(g*.80,0,.62));D=np.cos(k)[:,None]*V(0,1,0)+np.sin(k)[:,None]*ax;h=.055+(.13*np.exp(-(np.minimum(k,2*np.pi-k)/.24)**2)+.10*np.exp(-((k-np.pi)/.3)**2))*(g>0)
    L=stone(D,h[:,None][:,0]);L[-1]=L[0];T=nz(np.roll(L[:-1],-1,0)-np.roll(L[:-1],1,0));T=np.vstack([T,T[:1]]);o=nz(L-SC);N=nz(o-T*(T*o).sum(1)[:,None]);B=np.cross(T,N);f=ring(6,.128,.103);p.add(n_,np.array([L[a]+np.outer(f[:,0],B[a])+np.outer(f[:,1],N[a]) for a in range(len(L))]),'cord',density=1.7,base=(142,98,56),lay_=.26)
# the drop: the rope ends run together, bound by three turns, then go over the top of the stone to the X behind
t0=stone(V(0,.05,1.));J0=V(0,-10.0,110.38);st_=line([J0+V(.0,.05,.25),J0*.5+t0*.5+fw*.12,t0+fw*.02,stone(V(0,-.55,.85),.07),stone(V(0,-1,.25),.08)],.12)
for g in(1,-1):p.add('drop'+'lr'[g<0],sweep(st_+rt*g*.13,ring(6,.153,.143),fw,np.interp(np.linspace(0,1,len(st_)),[0,.7,1],[1,1,.6])),'cord',density=1.5,**rope)
for a in range(3):
    c=J0+V(0,-.02,.05)-tl*.17*a;k=np.linspace(0,2*np.pi,19);L=c+np.cos(k)[:,None]*rt*(.33-.015*a)+np.sin(k)[:,None]*fw*.26+tl*(.03*np.sin(k+a))[:,None];o=nz(L-c);T=nz(np.roll(L[:-1],-1,0)-np.roll(L[:-1],1,0));T=np.vstack([T,T[:1]]);N=nz(o-T*(T*o).sum(1)[:,None]);B=np.cross(T,N);f=ring(5,.098,.088);p.add('bind'+str(a),np.array([L[b]+np.outer(f[:,0],B[b])+np.outer(f[:,1],N[b]) for b in range(len(L))]),'cord',density=1.6,base=(132,90,50),lay_=.24)
p.save(O+'/cloth')
# ================= glasses: silver wire, a narrow soft rectangle, pads, hinges, bent tips
q=Prop(seed=9,size=1024);q.least=40;ZC=132.55
def onlens(x,z):return V(x,-12.42+.028*(x-1.)**2+.004*(x-1.)**3-.10*(z-ZC),z)
def rect(w,h,n=72,pw=4.6):
    k=np.linspace(0,2*np.pi,n+1);c,s_=np.cos(k),np.sin(k);return np.sign(c)*np.abs(c)**(2/pw)*w,np.sign(s_)*np.abs(s_)**(2/pw)*h
CX,HW,HH=4.42,3.28,1.62
def outline(f=1.):
    x,z=rect(HW*f if f==1 else HW-f,HH if f==1 else HH-f);z=z*(1+.05*x/HW)-.10*(x/HW)*0;x=x*(1+.02*z);return np.array([onlens(CX+a_,ZC+b_) for a_,b_ in zip(x,z)])
C=outline();nl=nz(np.cross(C[18]-C[0],C[36]-C[0]));nl*=np.sign(-nl[1]);ce=C.mean(0)
def closed(C,prof,out):
    T=nz(np.roll(C[:-1],-1,0)-np.roll(C[:-1],1,0));T=np.vstack([T,T[:1]]);o=np.broadcast_to(out,C.shape);N=nz(o-T*(T*o).sum(1)[:,None]);B=np.cross(N,T);return np.array([C[i]+np.outer(prof[:,0],B[i])+np.outer(prof[:,1],N[i]) for i in range(len(C))])
q.add('rim',closed(C,ring(7,.087,.097,2.4),nl),'silver',mirror=True)
xb=CX-HW;br=line([onlens(xb-.02,ZC+.28),onlens(xb-.18,ZC+.50)+V(0,-.10,0),V(.62,-12.78,ZC+.72),V(0,-12.92,ZC+.80),V(-.62,-12.78,ZC+.72),onlens(-1e-9+0,0)*0+V(-(xb-.18),onlens(xb-.18,ZC+.5)[1]-.10,ZC+.50),V(-(xb-.02),onlens(xb-.02,ZC+.28)[1],ZC+.28)],.10);q.add('bridge',sweep(br,ring(7,.095,.095,2.2),(0,-1,.2),np.interp(np.linspace(0,1,len(br)),[0,.08,.2,.5,.8,.92,1],[.8,1.25,1.,1.12,1.,1.25,.8])),'silver')
xo=CX+HW;e0=onlens(xo-.02,ZC+.55);hx=V(8.35,-10.55,ZC+.70);en=line([e0,e0+V(.32,.04,.05),V(8.18,-11.15,ZC+.66),hx],.10);q.add('end',sweep(en,ring(7,.13,.10,3.),(.4,-1,0),np.interp(np.linspace(0,1,len(en)),[0,.3,1],[.8,1.1,1.])),'silver',mirror=True)
q.add('hinge',sweep(line([hx+V(-.02,.10,-.22),hx+V(-.02,.10,.22)],.11),ring(8,.12,.12),(0,-1,0)),'silver',mirror=True)
te=line([hx+V(0,.08,0),V(8.62,-8.2,ZC+.80),V(8.98,-5.4,ZC+.95),V(9.12,-3.2,ZC+1.10),V(9.16,-2.2,ZC+1.16)],.35);q.add('temple',sweep(te,ring(7,.13,.065,3.2),(1,0,0)),'silver',mirror=True)
ti=line([V(9.14,-2.6,ZC+1.13),V(9.15,-1.6,ZC+1.16),V(9.02,-.7,ZC+1.02),V(8.78,.1,ZC+.45),V(8.55,.6,ZC-.55)],.2)
q.add('tip',sweep(ti,ring(7,.155,.105,2.6),(1,0,.1),np.interp(np.linspace(0,1,len(ti)),[0,.08,.8,1],[.75,1.,1.05,.7])),'silver',mirror=True,tint=(.24,.25,.28))
pa=line([onlens(xb+.02,ZC+.02),V(1.02,-12.02,ZC+.05),V(.96,-11.86,ZC-.15)],.08);q.add('padarm',sweep(pa,ring(5,.042,.042),(0,-1,0)),'silver',mirror=True)
pd=line([V(.80,-12.05,ZC+.18),V(.93,-12.02,ZC-.10),V(1.06,-11.98,ZC-.42)],.08);q.add('pad',sweep(pd,ring(8,.17,.05,2.2),(-.82,-.55,.1),np.sin(np.linspace(.25,np.pi-.25,len(pd)))**.6),'silver',mirror=True,tint=(1.12,1.1,1.04))
q.save(O+'/metal')
# the glass: a closed body with a front, a back and a clear edge
i_=outline(.05);v,I,U=[],[],[];cp=i_[:-1].mean(0);k=len(i_)-1
for sd in(1,-1):
    b0=len(v);v.append(cp+nl*(.10 if sd>0 else -.05));U.append((.5,.5))
    for f in(.5,.86,1.):
        for a_ in i_[:-1]:x=cp+(a_-cp)*f;v.append(x+nl*((.10-.05*f*f) if sd>0 else (-.05-.0*f)));U.append((.5+(a_[0]-cp[0])/HW/2*f,.5+(a_[2]-cp[2])/HH/2*f))
    for j in range(k):
        j2=(j+1)%k;I.append([b0,b0+1+j,b0+1+j2][::-sd])
        for r_ in(0,1):x,y=b0+1+r_*k,b0+1+(r_+1)*k;I+=[[x+j,y+j,y+j2][::-sd],[x+j,y+j2,x+j2][::-sd]]
b1=len(v)//2
for j in range(k):j2=(j+1)%k;x,y=1+2*k,b1+1+2*k;I+=[[x+j,y+j,y+j2],[x+j,y+j2,x+j2]]
v=np.array(v);I=np.array(I);v2=v*V(-1,1,1);np.savez(O+'/glass.npz',v=np.vstack([v,v2]).astype('f4'),i=np.vstack([I,I[:,::-1]+len(v)]).astype('u4'),u=np.vstack([U,U]).astype('f4'))
