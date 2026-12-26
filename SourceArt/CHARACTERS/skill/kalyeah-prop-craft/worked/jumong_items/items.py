"""Jumong: bandana, wristband, three rubber rings, towel.  HERO=jumong.json python3 items.py OUT [gear|towel]
Places come from the old items of the hero (the hair sits on the old bandana, so the outside stays), shapes and colors from the character sheet.
Writes OUT/gear (bandana, wristband, rings) and OUT/towel (cloth and fringe) with bind.npz: where each point hangs on the net of the moving cloth"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../scripts'))
from propkit import *
from PIL import ImageDraw,ImageFont
import trimesh
O=sys.argv[1];do=sys.argv[2] if len(sys.argv)>2 else 'gear,towel';D=json.load(open(os.environ['HERO']));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);VV=dec(D['v'],np.float32).reshape(-1,3).astype(float);TT=dec(D['T'],np.uint16).reshape(-1,3).astype(int);pt=np.array(D['part'],object);H=lambda b:np.array(D['H'][D['names'].index(b)],float)
mesh=lambda n:trimesh.Trimesh(VV,TT[np.isin(pt[TT[:,0]],n if isinstance(n,list) else [n])],process=False)
def out(m,o,d,far=True):
    """how far the skin or cloth is from o in direction d"""
    I,r,_=m.ray.intersects_location(o,d,multiple_hits=True);t=((I-o[r])*d[r]).sum(1);z=np.full(len(o),np.nan)
    for a,b in zip(r,t):z[a]=b if np.isnan(z[a]) else (max if far else min)(z[a],b)
    return z
def fill(a,ax,s):
    """holes from the neighbours, then soft"""
    a=np.where(np.isnan(a),np.nanmedian(a,axis=ax,keepdims=True),a);return nd.gaussian_filter(a,s,mode=('wrap','nearest'))
if 'gear' in do:
    p=Prop(seed=8,size=2048);p.least=40
    # ================= bandana: a square cloth folded on the slant into a strip of four layers, each lip over the next, gathered to the knot
    c=V(0,-1.);w=mesh('band');q=w.vertices[np.unique(w.faces)];th=np.degrees(np.arctan2(q[:,0],-(q[:,1]+1)));strip=q[:,2]>140.6;n=75;A=np.linspace(-176,176,n);lo=np.array([q[strip&(np.abs((th-a+180)%360-180)<7)][:,2].min() for a in A]);hi=np.array([q[strip&(np.abs((th-a+180)%360-180)<7)][:,2].max() for a in A]);lo,hi=nd.gaussian_filter1d(lo,3),nd.gaussian_filter1d(hi,3)
    m=13;f=np.linspace(.08,.92,m);aa=np.radians(A);dr=np.stack([np.sin(aa),-np.cos(aa),0*aa],1);oo=np.array([[V(c[0],c[1],lo[i]+(hi[i]-lo[i])*k) for k in f] for i in range(n)]);R0=out(w,oo.reshape(-1,3),np.repeat(dr,m,0)).reshape(n,m);R0=fill(R0,1,(1.6,1.2))
    back=sm((np.abs(A)-120)/56);lay=3;t01=A/180;cut=np.array([0*t01,.20+.07*np.sin(aa*1.3+.6)+.10*back,.80-.09*np.sin(aa*1.7+.3)-.13*back,0*t01+1]).T
    prof=[(.0,.02,-1),(.004,.16,.3),(.05,.245,1),(.17,.235,.6),(.33,.195,.05),(.50,.225,.45),(.68,.165,.0),(.86,.13,.05),(.985,.045,-1)];col=[];fo=[];la=[];ed=[]
    for L in range(lay):
        for a,h,fm in prof:
            rip=.055*np.sin(a*9+aa*2.2+L*2)*np.sin(aa*3+L+1)*np.sin(np.pi*min(max(a,0),1));u=cut[:,L]+(cut[:,L+1]-cut[:,L])*a;hh=h*(1+.35*back)+.05*np.sin(aa*(5+L)+L*2)*a*(1-a)*4*(.4+back)+rip;u2=np.clip(u*(1-.14*back)+.07*back,0,1);z=lo+(hi-lo)*u2;r=np.array([np.interp(u2[i],f,R0[i]) for i in range(n)])-.17+hh
            r-=.22*np.maximum(0,u2-.93)/.07+.18*np.maximum(0,.05-u2)/.05;col.append(np.stack([c[0]+dr[:,0]*r,c[1]+dr[:,1]*r,z],1));fo.append((fm+rip*9).clip(-1,1));la.append(0*A+L);ed.append((A-(34 if L!=2 else 150))*.24*.8+u*(hi-lo)*.62-2.2)
    for u2 in(.93,.08):r=np.array([np.interp(u2,f,R0[i]) for i in range(n)])-.75;col.append(np.stack([c[0]+dr[:,0]*r,c[1]+dr[:,1]*r,lo+(hi-lo)*u2],1));fo.append(0*A-1);la.append(0*A);ed.append(0*A+9)
    G=np.stack(col+col[:1],1);mp=[np.stack(k+k[:1],1).astype(float) for k in(fo,la,ed)];pole=lambda g:np.concatenate([np.repeat(g[:1].mean(1,keepdims=True),g.shape[1],1),g,np.repeat(g[-1:].mean(1,keepdims=True),g.shape[1],1)]);dbl=lambda g:np.concatenate([g[:1],g,g[-1:]]);p.add('strip',pole(G),'bandana',maps=dict(fold=dbl(mp[0]),lay=dbl(mp[1]),bord_=dbl(mp[2])))
    # the knot: both ends come in as fat gathered rolls, one end goes over them
    def pleat(r,ry,k=22,gr=((-.45,.13),(.05,.16),(.55,.12))):
        P=ring(k,r,ry,2.5);x=P[:,0]/r;d=sum(a*np.exp(-((x-g)/.10)**2) for g,a in gr)*(P[:,1]>0);P[:,1]-=d*ry*1.9;return P,np.where(P[:,1]>0,.55-6*d,-.6)
    def roll(name,C,r,ry,sc,o,L):P,fm=pleat(r,ry);g=sweep(line(C,.42),P,o,np.interp(np.linspace(0,1,len(line(C,.42))),np.linspace(0,1,len(sc)),sc));p.add(name,g,'bandana',maps=dict(fold=np.repeat(fm[None],len(g),0),lay=np.zeros(g.shape[:2])+L,edge_=np.zeros(g.shape[:2])+9))
    yb=float(np.nanmax(R0[[0,-1]]))-1.;K=V(0,yb+.35,float((lo[0]+hi[0])/2)-.05)
    for s,L in((1,1),(-1,3)):roll('in'+'lr'[s<0],[K+V(s*3.5,-.75,.10),K+V(s*2.2,-.10,.10),K+V(s*1.1,.32,.03),K+V(s*.2,.25,-.05)],1.32,.50,[1.02,1.,.82,.62],(0,1,0),L)
    roll('over',[K+V(.35,-.45,1.35),K+V(.28,.55,1.12),K+V(.02,1.02,.1),K+V(-.22,.70,-.95),K+V(-.30,-.35,-1.35)],1.02,.36,[.78,.98,1.05,.98,.75],(0,1,0),2)
    for s,(X,Y,Z),W_,L in((1,(4.75,1.75,-6.9),1.35,1),(-1,(-4.55,1.6,-6.5),1.32,2),(1,(2.6,1.05,-6.0),1.15,3),(-1,(-2.7,1.1,-5.7),1.15,0)):      # two ends, each of double cloth: a long and a short tip
        long_=abs(X)>3.5;C=line([K+V(s*.15,.25,-.4),K+V(X*.30,Y*.55+.25*long_,Z*.24),K+V(X*.68,Y*.95,Z*.62),K+V(X,Y,Z)],.5);q=np.linspace(0,1,len(C));wd=np.interp(q,[0,.12,.45,.72,1],[.42,.62,1.,.78,.05])*W_;k=9;xs=np.linspace(-1,1,k);T_,B,N=frames(C,np.array([(s*.25*np.sin(a*2.2),1,.25*a) for a in q],float));g=[]
        for i in range(len(C)):
            pf=lambda sd:np.stack([xs,(.20*np.abs(xs)**1.5-.13*np.exp(-(xs/.22)**2)+.05*np.sin(xs*4+i*.5))*min(wd[i],1.)+sd*.055*np.sqrt(np.clip(1-xs**4,0,1))*min(1,wd[i]*3)],1)
            P=np.vstack([pf(1),pf(-1)[::-1][1:]]);g.append(C[i]+np.outer(P[:,0]*wd[i],B[i])+np.outer(P[:,1],N[i]))
        g=np.array(g);g[:,-1]=g[:,0];fm=np.r_[-.9*np.exp(-(xs/.25)**2)+.6*np.abs(xs)**2,0*xs[1:]-.5];ee=np.r_[(1-np.abs(xs)),0*xs[1:]+9];mm=[np.repeat(fm[None],len(g),0),np.zeros(g.shape[:2])+L,np.minimum(ee[None]*wd[:,None],9)];p.add(f'tail{"lr"[s<0]}{int(long_)}',pole(g),'bandana',maps=dict(fold=dbl(mm[0]),lay=dbl(mm[1]),edge_=dbl(mm[2])),density=1.05)
    # ================= wristband: a knitted tube of toweling, folded double, so both ends are fat rolls; one seam
    def arm(s):
        a,b=H('lowerarm_'+s),H('hand_'+s);ax=nz(b-a);u=nz(np.cross(ax,V(0,0,1)));v=np.cross(ax,u);return a,ax,u,v,mesh('arm_'+s)
    a,ax,u,v,am=arm('l');o_=VV[pt=='wrist'];t=(o_-a)@ax;t0,t1=t.min()+.1,t.max()-.1;n=39;k=np.linspace(0,2*np.pi,n);tt=np.linspace(t0-.2,t1+.2,9);dd=np.cos(k)[:,None]*u+np.sin(k)[:,None]*v;Ra=fill(out(am,(a+np.repeat(tt[None],n,0)[...,None]*ax).reshape(-1,3),np.repeat(dd,9,0),False).reshape(n,9)[:-1],0,(1.2,.8));Ra=np.vstack([Ra,Ra[:1]])
    sh=[(0.,.06,-1),(-.012,.20,-.1),(.012,.36,.5),(.075,.465,1),(.16,.45,.7),(.225,.375,-.55),(.29,.40,.1),(.42,.45,.45),(.58,.455,.45),(.71,.40,.1),(.775,.375,-.55),(.84,.45,.7),(.925,.465,1),(.988,.36,.5),(1.012,.20,-.1),(1.,.06,-1),(.75,-.06,-1),(.25,-.06,-1)]
    G=[];fo=[]
    for x,h,fm in sh:
        tk=t0+(t1-t0)*x;r=np.array([np.interp(tk,tt,Ra[i]) for i in range(n)]);seam=np.exp(-((k-2.2)/.045)**2);wr=.05*np.sin(k*3+.6)*np.sin(np.pi*np.clip(x*2.4,0,2.4))+.035*np.sin(k*5+x*5);hh=h+(wr-.10*seam)*(h>.3);bow=.10*np.sin(k*2+.4)*(x-.5)*2;G.append(a+(tk+bow)[:,None]*ax+dd*(r+hh)[:,None]);fo.append(fm-1.4*seam+wr*5*(h>.3))
    G=np.stack(G+G[:1],1);G[-1]=G[0];p.add('wristband',G,'terry',maps=dict(fold=np.stack(fo+fo[:1],1).clip(-1.2,1.2)),density=1.1)
    # ================= three soft rubber rings, loose, lying on each other. Order of the sheet from the elbow: blue, red, yellow
    a,ax,u,v,am=arm('r');o_=VV[pt=='bracelets'];tm=((o_-a)@ax).mean();n=43;k=np.linspace(0,2*np.pi,n);dd=np.cos(k)[:,None]*u+np.sin(k)[:,None]*v;tt=np.linspace(tm-2.6,tm+2.6,11);Ra=fill(out(am,(a+np.repeat(tt[None],n,0)[...,None]*ax).reshape(-1,3),np.repeat(dd,11,0),False).reshape(n,11)[:-1],0,(1.5,1));Ra=np.vstack([Ra,Ra[:1]]);gd=nz(V(0,0,-1)-ax*(V(0,0,-1)@ax));low=(dd@gd)
    for nm,off,ti,ph,sl,colr in(('blue',-.98,.20,.5,.10,(62,116,186)),('red',-.12,.30,2.2,.16,(186,52,50)),('yellow',.78,.26,3.7,.13,(228,184,58))):
        tk=tm+off+ti*np.cos(k-ph);r=np.array([np.interp(tk[i],tt,Ra[i]) for i in range(n)]);r=np.r_[r[:-1],r[0]];rs=nd.gaussian_filter1d(r[:-1],4,mode='wrap');rs=np.maximum(rs,r[:-1]);rs=nd.gaussian_filter1d(rs,1.5,mode='wrap');r=np.r_[rs,rs[0]]+.33+sl*(1+low)+.05*np.sin(k*2+ph)**2
        C=a+tk[:,None]*ax+dd*r[:,None];C[-1]=C[0];T_=nz(np.roll(C[:-1],-1,0)-np.roll(C[:-1],1,0));T_=np.vstack([T_,T_[:1]]);N=nz(dd-T_*(T_*dd).sum(1)[:,None]);B=np.cross(T_,N);f=ring(10,.30,.285,2.);p.add(nm,np.array([C[i]+np.outer(f[:,0],B[i])+np.outer(f[:,1],N[i]) for i in range(n)]),'silicone',base=colr)
    p.save(O+'/gear')
if 'towel' in do:
    # ================= towel: thin toweling, two rolled side hems, a flat woven end with red print, twisted threads
    w_,h_=D['tow']['w'],D['tow']['h'];i0=D['part'].index('towel');sr=dec(D['src'],np.int32)[i0:i0+(pt=='towel').sum()]-D['tow']['o'];E=np.zeros((h_,w_,3));E[sr//w_,sr%w_]=VV[i0:i0+len(sr)]
    S_=lambda r,k:np.stack([nd.map_coordinates(E[...,c],[r,k],order=3,mode='nearest') for c in range(3)],-1)
    def frame(r,k,e=.05):T_=S_(r+e,k)-S_(r-e,k);B=S_(r,k+e)-S_(r,k-e);N=nz(np.cross(T_,B));return N
    sd=-1 if frame(np.array([20.]),np.array([13.]))[0,1]<0 else 1
    u=np.r_[0,.18,.45,.80,1.08,1.35,np.linspace(2.2,w_-3.2,22),w_-2.35,w_-2.08,w_-1.80,w_-1.45,w_-1.18,w_-1.];xf=u-(w_-1)/2;cm=np.linalg.norm(np.diff(S_(np.full(200,14.),np.linspace(0,w_-1,200)),axis=0),axis=1).sum()/(w_-1);eg=np.minimum(u,w_-1-u)*cm      # cm to the side
    th=np.interp(eg,[0,.12,.45,.80,.98,1.2,2.2],[.02,.17,.24,.20,.07,.13,.15]);fm=np.interp(eg,[0,.4,.8,.98,1.2,2],[.1,.7,.3,-1.,-.1,.15]);v=np.r_[0,.5,np.linspace(1.2,h_-2,25),h_-1.6,h_-1.25,h_-1.];Gs=[];Ms=[];Bs=[]
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S_(np.linspace(0,h_-1,400),np.full(400,13.)),axis=0),axis=1))];ln=np.interp(v,np.linspace(0,h_-1,400),L);end=L[-1]-ln
    for i,r in enumerate(v):
        z=(0 if i in(0,len(v)-1) else 1);r_=np.full(len(u),r);S0,N=S_(r_,u),frame(r_,u)*sd;hem=.0*u;drape=np.sin(xf*.95+.5*np.sin(r*.22)+.4)*.6+np.sin(xf*1.75-.10*r+1.1)*.4;lift=.20*(.5+.5*drape)*sm(eg/2.2)*sm((r-5)/7)*(1-.55*sm((r-15)/7));o1=(lift+th*z);o2=(lift-th*z*.8);f=S0+N*o1[:,None];b=S0+N*o2[:,None];f[[0,-1]]=S0[[0,-1]];b[[0,-1]]=S0[[0,-1]];o1[[0,-1]]=0;o2[[0,-1]]=0;Gs.append(np.vstack([f,b[::-1][1:]]));Bs.append(np.stack([np.r_[u,u[::-1][1:]],np.full(2*len(u)-1,r),np.r_[o1,o2[::-1][1:]]],1));dk=drape*sm(eg/1.5)*sm((r-4)/6)*(1-.5*sm((r-15)/7));Ms.append(np.r_[fm+.75*dk,fm[::-1][1:]*.5-.2])
    G,Bd,Mf=np.array(Gs),np.array(Bs),np.array(Ms);Mf[-1]=-.6;Mf[-2]=np.minimum(Mf[-2],.2);front=np.r_[0*u+1,0*u[1:]-1];ec=np.repeat(end[:,None],G.shape[1],1);xc=np.r_[(u-(w_-1)/2)*cm,(u[::-1][1:]-(w_-1)/2)*cm]
    FN=os.environ.get('FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf');q=80;im=Image.new('L',(int(cm*(w_-1)*q),4*q),0);dr=ImageDraw.Draw(im);X0=0;txt='GOOD MORNING';tw=.86*cm*(w_-1);fs=ImageFont.truetype(FN,int(3.35*q));ws=[dr.textlength(a,font=fs) for a in txt];gap=.10*q;tot=sum(ws)+gap*(len(txt)-1);big=Image.new('L',(int(tot)+8,4*q),0);d2=ImageDraw.Draw(big);x=4
    for a,k in zip(txt,ws):d2.text((x,2*q),a,font=fs,fill=255,anchor='lm');x+=k+gap
    big=big.resize((int(tw*q),4*q),Image.LANCZOS);im.paste(big,((im.width-big.width)//2,0));TX=nd.gaussian_filter(np.asarray(im,float)/255,1.3)
    def printed(t,c,Hh,ro):
        e,x,s=t.ec_,t.xc_,t.front;lnk=lambda a,b:sm((e-a)/.05+.5)*sm((b-e)/.05+.5);side=np.abs(x);W2=cm*(w_-1)/2;ins=sm((W2-1.05-side)/.05+.5);k=(lnk(1.55,2.20)+lnk(2.55,2.80)+lnk(7.35,7.60)+lnk(7.95,8.60))*ins;yy=(4-(e-3.1))*q;xx=(x*TXS+W2)*q;tm=nd.map_coordinates(TX,[yy.clip(0,TX.shape[0]-1),xx.clip(0,TX.shape[1]-1)],order=1)*((e>3.1)&(e<7.1));a=field(t.X,.5,t.seed+9);wv=.5+.5*np.sin(t.al*2*np.pi/.09)*np.sin(t.ac*2*np.pi/.09);ink=np.clip(k+tm,0,1)*(.93-.10*wv-.05*sm((a-.4)/.8))
        ink=ink*np.where(s>0,1,.22);c=lay(c,V(150,32,38)*(1-.25*sm(-getattr(t,'fold')/.9))[...,None],ink);bl=(np.exp(-((W2-side-1.28)/.045)**2)+np.exp(-((W2-side-1.50)/.03)**2))*.55;c=lay(c,(92,122,168),bl*np.where(s>0,1,.3));st=np.exp(-((W2-side-.92)/.03)**2)*(np.sin(t.al*2*np.pi/.42)>-.2);c=lay(c,(232,228,218),.6*st);return c,Hh-.004*np.clip(k+tm,0,1),ro-10*ink
    p=Prop(seed=5,size=2048);p.least=26;xr=np.linspace(-1,1,5);TXS=-1 if sd*0+1 and (S_(np.array([14.]),np.array([w_-1.]))[0,0]>S_(np.array([14.]),np.array([0.]))[0,0]) else 1
    flat=np.interp(ec,[0,1.0,1.2,8.8,9.0,40],[1,1,1,1,0,0]);p.add('towel',G,'terry',maps=dict(fold=Mf,flat=flat,ec_=ec,xc_=np.repeat(xc[None],len(G),0),front=np.repeat(front[None],len(G),0)),paint=printed,base=(180,177,169),light=(203,201,194),loop=.20,spots=.25,ao=.0)
    rg=np.random.default_rng(3);nf=66;fb=[]
    for j in range(nf):
        c0=(j+.5)/nf*(w_-1);ll=1.75+rg.uniform(-.55,.35);wd=.25+rg.uniform(-.05,.06);lean=rg.normal(0,.30);rows=np.array([-.12,.1,.5*ll,.8*ll,ll]);wk=np.array([.9,1.05,.9,.62,.04])*wd;pr=ring(5,1.,.42);g=[];b_=[]
        for i,(l,wk_) in enumerate(zip(rows,wk)):
            s=pr[:,0]*wk_+lean*max(l,0)**1.6*.5;oo=pr[:,1]*wk_*.75+.05*np.sin(j*2.4+l*2);g.append(np.stack([s,oo,0*s+l],1))
        g=np.array(g);S0=S_(np.array([h_-1.]),np.array([c0]))[0];N=frame(np.array([h_-1.2]),np.array([c0]))[0]*sd;Bx=nz(S_(np.array([h_-1.]),np.array([c0+.1]))[0]-S_(np.array([h_-1.]),np.array([c0-.1]))[0]);T_=nz(S0-S_(np.array([h_-2.]),np.array([c0]))[0]);cap=np.concatenate([np.repeat(g[:1].mean(1,keepdims=True),6,1),g,np.repeat(g[-1:].mean(1,keepdims=True),6,1)]);W=S0+cap[...,:1]*Bx+cap[...,1:2]*N+cap[...,2:]*T_;p.add(f'f{j}',W,'cotton',base=(182,178,170),shade=(140,135,133),light=(203,200,193),ao=.35);fb.append(np.concatenate([np.full(cap.shape[:2]+(1,),c0),cap],-1))
    p.save(O+'/towel');j=json.load(open(O+'/towel/prop.json'));P=np.frombuffer(base64.b64decode(j['p']),np.float32).reshape(-1,3);own=np.array(j['own']);bd=np.zeros((len(P),4))
    for g_,q in enumerate(p.G):
        m=own==g_;tb=(Bd if g_==0 else fb[g_-1]);dd,ii=cKDTree(q['g'].reshape(-1,3)).query(P[m]);assert dd.max()<1e-3;a=tb.reshape(-1,tb.shape[-1])[ii];bd[m,:a.shape[1]]=a
    np.savez(O+'/towel/bind.npz',b=bd.astype(np.float32),fringe=own>0)
