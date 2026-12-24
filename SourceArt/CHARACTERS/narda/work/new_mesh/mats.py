# second paint pass: every material by its own rules. Flat planes close in value, wide broken light edges, colored depth, construction lines. No print, no painted sunlight, nothing under 45 or over 232
import numpy as np,collections
from scipy.spatial import cKDTree
from scipy import ndimage as nd
from geo import *
st=lambda a,b,x:(lambda c:c*c*(3-2*c))(np.clip((x-a)/(b-a),0,1))
col=lambda *a:np.array(a,float)
mix=lambda a,b,k:a*(1-np.asarray(k)[...,None])+b*np.asarray(k)[...,None]
def noise(P,seed,oct=2):
    r=np.random.default_rng(seed);o=np.zeros(len(P))
    for k in range(oct):
        for _ in range(7):d=nz(r.normal(size=P.shape[1])[None])[0];o+=np.sin(P@d*2.1*2**k*r.uniform(.6,1.4)+r.uniform(0,6.3)+.8*np.sin(P@nz(r.normal(size=P.shape[1])[None])[0]*1.3*2**k))*.55**k
    return np.clip(o/4.4,-1,1)
def planes(Q,n,seed,lv=4):
    # brush planes: big flat patches with crisp borders. Q already stretched so that a patch is round in it
    r=np.random.default_rng(seed);S=Q[r.integers(0,len(Q),n)];w=Q+.18*np.stack([noise(Q*1.3,seed+i,1) for i in range(Q.shape[1])],1);d,i=cKDTree(S).query(w,k=2);return r.integers(0,lv,n)[i[:,0]],d[:,1]-d[:,0]
def borders(V,F):
    c=collections.Counter(tuple(sorted((f[a],f[a-1]))) for f in F for a in range(len(f)));return np.array([e for e,k in c.items() if k==1])
def toline(P,V,E,step=.08):
    p=[];
    for a,b in E:n=max(int(np.linalg.norm(V[a]-V[b])/step),1);p.append(V[a]+(V[b]-V[a])*np.linspace(0,1,n,False)[:,None])
    p=np.concatenate(p);d,i=cKDTree(p).query(P);return d,p[i]
def concave(V,F):
    # plus in a valley, minus on a ridge, by size of the bump in cm
    nb=collections.defaultdict(set)
    for f in F:
        for a in range(len(f)):nb[f[a]].add(f[a-1]);nb[f[a-1]].add(f[a])
    T=np.array([t[:3] for t in F]+[[t[0],t[2],t[3]] for t in F if len(t)>3]);n=np.zeros_like(V);g=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for i in range(3):np.add.at(n,T[:,i],g)
    n=nz(n);h=np.zeros(len(V))
    for i,l in nb.items():
        l=set(l)|{y for x in l for y in nb[x]};l=list(l);h[i]=(V[l].mean(0)-V[i])@n[i]
    for _ in range(2):h=np.array([.5*h[i]+.5*np.mean([h[x] for x in nb[i]]) if i in nb else 0 for i in range(len(V))])
    return h
def run(C,hh,Z,B,nr):
    nm=[str(x) for x in B['parts']];P=Z['part'];pos=Z['pos'].astype(float);n=len(P);is_=lambda *a:np.isin(P,[nm.index(x) for x in a]);l=np.load('lod0.npz');VI=l['vi'];tv=VI[Z['T'][Z['t']]];w=Z['w'].astype(float);at=lambda A:(A[tv]*(w if A.ndim==1 else w[...,None])).sum(1);H=dict(zip([str(x) for x in B['names']],B['H']));Vb=B['V']
    fc=lambda p:[[int(a) for a in f if a>=0] for f in B['F'][B['FP']==nm.index(p)]];ro=np.full(n,.80)
    sv=Vb[np.unique(np.concatenate([np.array(f) for f in fc('shirt')]))]
    def ARM(p):
        o=np.full(len(p),30.)
        for q_,s_ in(('l',1),('r',-1)):
            A_,E_=H['upperarm_'+q_],H['lowerarm_'+q_];d_=nz((E_-A_)[None])[0];g=(sv[:,0]*s_>13.5)&(sv[:,2]>86);e=np.percentile((sv[g]-A_)@d_,97);k=p[:,0]*s_>0;o[k]=(p[k]-A_)@d_-e
        return o
    def SLV(p):      # way to the end of the sleeve, along the arm
        o=np.full(len(p),30.)
        for q_,s_ in(('l',1),('r',-1)):
            A_,E_=H['upperarm_'+q_],H['lowerarm_'+q_];d_=nz((E_-A_)[None])[0];g=lambda x:(x[:,0]*s_>13.5)&(x[:,2]>86);e=np.percentile((sv[g(sv)]-A_)@d_,97);k=(p[:,0]*s_>13.5)&(p[:,2]>70)&(np.abs(p[:,1]+1)<9);o[k]=e-(p[k]-A_)@d_
        return np.maximum(o,0)
    CV=np.zeros(len(Vb))
    for p in('shirt','skirt'):
        F=fc(p);u=np.unique(np.concatenate([np.array(f) for f in F]));m=np.full(len(Vb),-1);m[u]=np.arange(len(u));CV[u]=concave(Vb[u],[[m[a] for a in f] for f in F])
    # ---- skirt: woven plaid from the threads themselves, column and length of the cloth
    m=np.where(is_('skirt'))[0];o0=np.where(B['VP']==nm.index('skirt'))[0][0];G=Vb[B['VP']==nm.index('skirt')].reshape(-1,76,3);c_=np.arange(76)/76*2*np.pi;nR=len(G);A=np.zeros((len(Vb),2));A[o0:o0+nR*76]=np.tile(np.c_[np.cos(c_),np.sin(c_)],(nR,1));Lr=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2).mean(1))];Lr=Lr[-1]-Lr;LL=np.zeros(len(Vb));LL[o0:o0+nR*76]=np.repeat(Lr,76)
    q=at(A)[m];a=(np.arctan2(q[:,1],q[:,0])/(2*np.pi))%1;y=at(LL)[m];cv=at(CV)[m];per=np.interp(y,[0,58],[62,150]);NX=11;PY=10.2
    wob=.006*np.sin(y*.5+a*40);u=(a*NX+wob)%1;v=(y/PY+.18+.006*np.sin(a*70))%1;ew=.10*NX/per;ev=.10/PY      # a border is 0.1 cm soft
    band=lambda t,c,h,e:1-st(h-e,h+e,np.abs((t-c+.5)%1-.5))
    base=col(84,106,62);dark=col(56,75,50);deep=col(47,62,47);pale=col(146,158,102);lite=col(103,125,76)
    def sett(t,e):
        k=np.tile(base,(len(t),1));k=mix(k,lite,band(t,.76,.115,e));k=mix(k,dark,band(t,.24,.165,e));k=mix(k,deep,band(t,.24,.035,e));k=mix(k,pale,band(t,.52,.017,e));k=mix(k,pale,band(t,.585,.011,e)*.75);k=mix(k,dark,band(t,.95,.020,e));return k
    X,Y=sett(u,ew),sett(v,ev);c=.5*X+.5*Y;tw=np.sin((a*per+y)*2*np.pi/.42);c=c+(X-Y)*(.10*tw)[:,None]      # both threads show, one over the other
    pl,e=planes(np.c_[np.cos(a*2*np.pi)*6,np.sin(a*2*np.pi)*6,y*.13],260,31);c*=col(.965,.99,1.0,1.03)[pl][:,None];c*=(1+.035*noise(pos[m]*.16,32))[:,None]*col(1.02,1.,.96)**noise(pos[m]*.12,33)[:,None]
    val=st(.04,.42,cv);rid=st(.05,.45,-cv);c=mix(c,c*col(.62,.70,.78),val*.75);c=mix(c,c*1.10+col(14,13,4),rid*.75*(.55+.45*st(-.3,.3,noise(pos[m]*.5,34))))
    hem=Lr[1]-y;hem=np.where(y>Lr[1],0,hem);c=mix(c,c*col(.86,.88,.90),1-st(2.0,2.12,hem));dash=(a*per/.62)%1<.62;sl=(1-st(.05,.10,np.abs(hem-1.75)))*dash;c=mix(c,col(150,166,96),sl*.8);c=mix(c,c*.70,(1-st(.05,.16,np.abs(hem-2.12)))*.7);ed=(1-st(.22,.42,hem+.12*noise(pos[m]*1.4,35)));c=mix(c,c*1.18+col(26,26,12),ed*.8);c*=(1-.10*st(30,58,y))[:,None]
    top=1-st(0,7,y);c=mix(c,c*col(.66,.72,.80),top*.55);c=c*.86+c.mean(1)[:,None]*col(1.02,1.0,.92)*.14;C[m]=c;hh[m]=hh[m]+.012*tw+.02*sl-.03*(1-st(.05,.16,np.abs(hem-2.12)));ro[m]=.88
    # ---- shirt: thick plain cotton. Only how it is sewn: rib collar, seams, double stitch
    m=np.where(is_('shirt'))[0];p=pos[m];F=fc('shirt');E=borders(Vb,F);cz=Vb[E].mean(1);ec=E[(cz[:,2]>107)&(np.abs(cz[:,0])<11)];eh=E[(cz[:,2]<82)];es=E[(np.abs(cz[:,0])>17)&(cz[:,2]>82)];dc,qc=toline(p,Vb,ec);dh,qh=toline(p,Vb,eh);ds=np.full(len(p),30.);sleeve=SLV(p);ds=sleeve;cv=at(CV)[m]
    print('shirt borders: collar',len(ec),'hem',len(eh),'sleeves',len(es));c=np.tile(col(224,221,213),(len(m),1));ang=np.arctan2(p[:,0],-(p[:,1]+1.6));pl,e=planes(np.c_[p[:,0]*.22,p[:,1]*.22,p[:,2]*.075],170,41);c*=col(.972,.99,1.,1.014)[pl][:,None];dr=noise(p*.10,42);c*=1+dr[:,None]*col(.018,.004,-.022)
    val=st(.03,.30,cv);rid=st(.04,.32,-cv);c=mix(c,c*col(.80,.81,.88),val*.85);c=mix(c,c*1.025+col(5,4,1),rid*.8)
    c*=(1-.055*st(100,77,p[:,2]) if False else 1-.055*(1-st(77,100,p[:,2])))[:,None]
    def seam(c,h,d,s=1.):k=(1-st(.035,.13,np.abs(d)));li=(1-st(.05,.16,np.abs(d-.17)));c=mix(c,c*col(.70,.69,.74),k*.85*s);c=mix(c,c*1.03+4,li*.7*s);return c,h-.045*k*s+.02*li*s
    def stitch(c,h,d,t,at_,s=.8):k=(1-st(.045,.085,np.abs(d-at_)))*(((t/.40)%1)<.66);g=(1-st(.09,.24,np.abs(d-at_)));c=mix(c,c*col(.93,.925,.95),g*s);c=mix(c,c*col(.80,.79,.80),k*s);return c,h+.018*k-.02*g
    h=np.zeros(len(m));RB=1.55;t=np.arctan2(p[:,0],-(p[:,1]+.8))*7.2;inr=1-st(RB-.03,RB+.03,dc);rib=np.sin(t*2*np.pi/.36);c=mix(c,c*(.965+.035*rib[:,None]),inr);h+=.022*rib*inr;c,h=seam(c,h,dc-RB);c,h=stitch(c,h,dc,t,RB+.38);c=mix(c,c*1.03+4,(1-st(.05,.2,dc))*.8)
    armh=np.where(ds<29,11.2-ds,9.);on=np.ones(len(p));c0,h0=seam(c,h,armh);c=mix(c,c0,on);h=h+(h0-h)*on;c0,h0=stitch(c,h,-armh,p[:,2]+p[:,1],.36,.6);c=mix(c,c0,on);h=h+(h0-h)*on
    for d,t_ in((dh,ang*15),(ds,np.arctan2(p[:,1],p[:,2]-96)*6.5)):
        k=1-st(2.10,2.20,d);c=mix(c,c*col(.975,.972,.985),k);c0,h0=stitch(c,h,d,t_,1.75);c,h=stitch(c0,h0,d,t_+.2,2.12);c=mix(c,c*1.02+4,(1-st(.12,.45,d+.12*noise(p*1.1,43)))*.8);h=h-.02*(1-st(.03,.14,np.abs(d-2.35)))
    # the tight belt gathers the cloth: short soft folds that start at the rope and fade up and down, uneven like real ones
    rz_=p[:,2]-82.5;u_=ang*12.2;ga=np.sin(u_*2.05+1.1*np.sin(ang*3+.7)+.5*np.sin(ang*7))+.55*np.sin(u_*3.4+1.7*np.sin(ang*4+2));ga=np.clip(ga,-1.2,1.5);ln=1+.45*np.sin(ang*9+1.3*np.sin(ang*4));fa=np.where(rz_>0,np.exp(-(rz_/(3.4*ln))**1.3),np.exp(-(-rz_/(2.6*ln))**1.3));h+=.10*ga*fa;c=mix(c,c*col(.86,.865,.91),st(.15,1.1,-ga)*fa*.62);c=mix(c,c*1.02+3,st(.4,1.3,ga)*fa*.6);c=mix(c,c*col(.80,.80,.86),np.exp(-(rz_/.95)**2)*.55)
    we=np.sin((ang*15)*2*np.pi/.30)*np.sin(p[:,2]*2*np.pi/.30);h+=.004*we;C[m]=c;hh[m]=hh[m]*.4+h;ro[m]=.93
    # ---- headband: soft cotton with folds that run along it
    m=np.where(is_('band'))[0];p=pos[m];F=fc('band');E=borders(Vb,F);dd,_=toline(p,Vb,E);al=np.arctan2(p[:,0],p[:,2]-136);f=sum(np.sin(dd*k+q+1.3*np.sin(al*s+q))*g for k,q,s,g in((2.3,.4,2.,1.),(4.1,2.,3.,.6),(6.3,4.,2.4,.35)));c=np.tile(col(222,219,212),(len(m),1));c=mix(c,c*col(.84,.84,.90),st(.35,1.3,-f)*.8);c=mix(c,c*1.03+4,st(.5,1.4,f)*.8);c,h=stitch(c,np.zeros(len(m)),dd,al*13,.45);c=mix(c,c*col(.80,.79,.83),(1-st(.05,.22,dd))*.5);C[m]=c;hh[m]=.035*f+h;ro[m]=.92
    # ---- feet, slippers: skin is skin, rubber is rubber
    m=np.where(is_('leg')&(pos[:,2]<11))[0];x=C[m];bad=(x[:,1]>x[:,0]*.86)|(x.mean(1)<118);bad|=False
    good=m[~bad];gi=good[np.random.default_rng(1).permutation(len(good))[:40000]];up_=pos[gi][:,2]>2.2;gi=gi[up_] if up_.sum()>500 else gi
    # clean tone for the whole foot, old smears cannot shine through
    leg=np.where(is_('leg')&(pos[:,2]>12)&(pos[:,2]<24))[0];T0=np.median(C[leg],0);fz=1-st(8.5,12.,pos[m][:,2]);clean=T0*(1+.03*noise(pos[m]*.35,51)[:,None]*col(1,.6,.3));C[m]=mix(C[m],clean,np.maximum(fz,bad*1.))
    print('foot points with old green',bad.sum(),'of',len(m))
    sP=pos[is_('strap')];kd=cKDTree(sP[::7]) if len(sP) else None;d,_=kd.query(pos[m],distance_upper_bound=2);d=np.minimum(d,2);C[m]=mix(C[m],C[m]*col(.72,.58,.54),(1-st(.0,.55,d))*.55)
    m=np.where(is_('strap'))[0];p=pos[m];up=st(-.2,.6,nr[m][:,2]);c=np.tile(col(60,80,50),(len(m),1));c=mix(c,col(80,103,64),up*.75);c*=(1+.04*noise(p*.8,52))[:,None];E=borders(Vb,fc('strap'));C[m]=c;hh[m]=0;ro[m]=.70
    m=np.where(is_('sole_l','sole_r'))[0];p=pos[m];sd=1-st(.35,.75,np.abs(nr[m][:,2]));c=np.tile(col(56,76,48),(len(m),1));c=mix(c,col(72,94,60),st(.3,.8,nr[m][:,2]));c*=(1+.045*noise(p*.6,53))[:,None];c=mix(c,col(122,140,92),sd*(1-st(.10,.22,np.abs(p[:,2]-np.percentile(p[sd>.6][:,2],55) if (sd>.6).any() else p[:,2])))*.8)
    dots=np.sin(p[:,0]*2*np.pi/.55)*np.sin(p[:,1]*2*np.pi/.55);tp=st(.6,.9,nr[m][:,2]);c=mix(c,c*.90,st(.2,.6,dots)*tp);C[m]=c;hh[m]=.02*dots*tp;ro[m]=.72
    # ---- skin: warm and cool zones, thin skin over bone goes red, soft planes
    m=np.where(is_('arm_l','arm_r','leg','head')&~((pos[:,2]>43)&is_('leg')))[0];p=pos[m];c=C[m];limb=is_('arm_l','arm_r','leg')[m];neck=is_('head')[m]&(p[:,2]<119)
    k=np.zeros(len(m));gl=lambda b,r,off=(0,0,0):np.exp(-(np.linalg.norm(p-H[b]-np.array(off),axis=1)/r)**2)
    for q_ in'lr':
        s=1 if q_=='l' else -1
        for b,r,g,o in(('lowerarm_',2.6,.34,(0,2.6,0)),('calf_',4.0,.42,(0,-3.8,0)),('foot_',3.0,.35,(0,2.5,-1)),('hand_',2.4,.25,(0,0,0))):
            if b+q_ in H:k=np.maximum(k,g*gl(b+q_,r,o))
        for f in('index','middle','ring','pinky'):
            for j,g in(('01',.62),('02',.5),('03',.42)):k=np.maximum(k,g*gl(f'{f}_{j}_{q_}',.80))
        k=np.maximum(k,.55*gl('ball_'+q_,3.2,(0,-3,0)) if 'ball_'+q_ in H else 0)
    k*=limb;c=mix(c,c*col(1.01,.865,.84),k);under=st(.15,.8,-nr[m][:,2])*limb;c=mix(c,c*col(.965,.95,.965),under*.6);ov=st(.2,.8,nr[m][:,2])*limb*(1-k);c=mix(c,c*col(1.015,1.02,.985),ov*.7)
    pl,_=planes(p*.30,260,61);c=np.where((limb|neck)[:,None],c*col(.978,.993,1.,1.014)[pl][:,None],c);c=np.where(limb[:,None],c*(1+noise(p*.13,62)[:,None]*col(.012,-.006,-.02)),c)
    # soft shade where cloth covers the skin
    ush=is_('arm_l','arm_r')[m];dsl=np.maximum(ARM(p[ush]),0);w_=np.zeros(len(m));w_[ush]=1-st(0,2.4,dsl);c=mix(c,c*col(.74,.62,.62),w_*.40);C[m]=c;ro[m]=.56
    m=np.where(is_('head')&(pos[:,2]>121.6)&(pos[:,2]<125.4)&(np.abs(pos[:,0])<3.4)&(pos[:,1]<-8))[0];lip=(C[m][:,0]-C[m][:,1]>74);ro[m[lip]]=.36
    # scalp behind the ears is hair, never bare skin
    import locks as LK_
    m=np.where(is_('head')&(pos[:,1]>-.5)&(pos[:,2]>117)&(pos[:,2]<141))[0];p=pos[m];al=np.degrees(np.arctan2(p[:,0],p[:,1]+1));k=st(-.7,.6,p[:,2]-LK_.HL(al)-.9+.5*noise(p*1.4,71))*(1-st(66,74,np.abs(al)));C[m]=mix(C[m],np.tile(col(60,43,34),(len(m),1)),k);ro[m]=.6
    # ---- short inner shorts: black cotton with a sewn edge
    # ---- front hair: same colours as the locks behind the band
    m=np.where(is_('hair'))[0];p=pos[m];an=np.arctan2(p[:,0],p[:,2]-131);r=np.random.default_rng(9);w1=.25*np.sin(p[:,1]*.5+an*3)
    f=lambda lo,hi,k_:sum(np.sin((an+.05*w1)*a_*3.2+b_+.25*p[:,1]) for a_,b_ in zip(r.uniform(lo,hi,k_),r.uniform(0,6.3,k_)))/k_**.5
    big,mid,fine=f(4,9,5),f(16,30,8),f(45,80,9);t=np.clip(.46+.10*big+.07*mid+.07*fine,0,1);C[m]=col(44,31,25)*(1-t[:,None])+col(112,81,57)*t[:,None];hh[m]=.02*big+.02*mid+.008*fine;ro[m]=.56
    nail=np.zeros(n,bool);return np.clip(C,45,234),hh,ro
