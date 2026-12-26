"""goggles, strap and ribbons as clean quads: outlines from the sheet, depth from his original. Writes gear.pkl: name -> (V,F,part number per face)"""
import pickle,numpy as np
from clothi import *
from scipy.interpolate import CubicSpline,PchipInterpolator
z=np.load('old_parts.npz');OV=z['V'];GG=z['goggles'];RB=z['ribbons'];HV,HT=HD['V'],tri(HD['F'])
sx=lambda u:(np.array(u,float)-547.4)/24.1;sz_=lambda v:137.46-(np.array(v,float)-563)/24.1
OUT=[(592,262),(600,226),(640,199),(720,207),(800,235),(829,262),(831,365),(812,401),(778,406),(716,391),(640,361),(602,334)]
INN=[(635,264),(641,239),(662,234),(715,239),(768,258),(801,290),(802,345),(787,355),(752,349),(712,336),(664,318),(640,299)]
def loop(p,n,start=None):
    """closed soft outline, even points; the corners stay where the sheet has them"""
    p=np.c_[sx([a for a,_ in p]),sz_([b for _,b in p])];q=np.r_[p,p[:1]];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1)**.6)];c=CubicSpline(s,q,bc_type='periodic')(np.linspace(0,s[-1],600,False));d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[c,c[:1]],axis=0),axis=1))];t=np.linspace(0,d[-1],n,False);c=np.c_[np.interp(t,d,np.r_[c[:,0],c[0,0]]),np.interp(t,d,np.r_[c[:,1],c[0,1]])];return c
N=32
def eye():
    A=loop(OUT,N*20);B=loop(INN,N);m=B.mean(0);aA=np.arctan2(*(A-m).T[::-1])
    # each outer point is the one in the same direction as the inner one, then evened
    aB=np.arctan2(*(B-m).T[::-1]);o=np.array([np.abs(np.angle(np.exp(1j*(aA-x)))).argmin() for x in aB]);o=np.unwrap(o*2*np.pi/len(A))*len(A)/2/np.pi;f=np.fft.rfft(o-np.arange(N)*(o[-1]-o[0]+(o[1]-o[0]))/N if 0 else o-np.sign(o[5]-o[0])*np.arange(N)*len(A)/N);f[5:]=0;o=np.fft.irfft(f,N)+np.sign(o[5]-o[0])*np.arange(N)*len(A)/N;O=A[np.round(o).astype(int)%len(A)]
    # front plane of the goggles, measured on the original
    X,Zz=np.meshgrid(np.linspace(2.5,11,16),np.linspace(144.5,152,14));h=ray(OV,GG,np.c_[X.ravel(),0*X.ravel()-40,Zz.ravel()],np.tile([0,1.,0],(X.size,1)),'near')-40;g=np.isfinite(h);x,w=X.ravel()[g],Zz.ravel()[g]-148;M=lambda x,w:np.c_[1+0*x,x,w,x*x,w*w];k=M(x,w);co=np.linalg.lstsq(k,h[g],rcond=None)[0]
    for _ in range(4):r=h[g]-k@co;co=np.linalg.lstsq(k*(np.abs(r)<.9)[:,None],h[g]*(np.abs(r)<.9),rcond=None)[0]
    YF=lambda p:M(p[:,0],p[:,1]-148)@co-.35;print('front of the glass y',YF(np.array([[2,148],[6.5,148],[11.5,148.]])).round(1))
    n2=lambda P:(lambda t:nz(np.c_[t[:,1],-t[:,0]]))(np.roll(P,-1,0)-np.roll(P,1,0));nO=n2(O);nO*=np.sign((nO*(O-m)).sum());nB=n2(B);nB*=np.sign((nB*(B-m)).sum())
    on=lambda t,g:O+(B-O)*t+nO*g     # ring between outer 0 and inner 1
    rows=[]          # (outline, depth behind the front, part): 0 gasket 1 frame 2 lens
    back=lambda P,d:np.c_[P[:,0],YF(P)+d,P[:,1]]
    # gasket: from the forehead forward, a soft roll
    G=[(on(.30,0),4.6),(on(.12,.05),4.7),(on(0,.42),4.3),(on(0,.62),3.6),(on(0,.60),2.9),(on(0,.36),2.55),(on(0,.05),2.4),(on(.12,0),2.2)]
    R=[(on(.10,0),2.7),(on(0,.05),2.45),(on(0,.06),1.0),(on(0,.0),.35),(on(.14,0),.03),(on(.38,0),-.08),(on(.68,0),.0),(on(.90,0),.16),(B+nB*.02,.42),(B-nB*.03,.95)]
    L=[(B-nB*.03,.97),(B-nB*.30,.90)]
    V=[];F=[];P=[];o=0
    def rings(rr,part):
        nonlocal o;st=o
        for p,d in rr:V.append(back(p,d));o+=N
        for j in range(len(rr)-1):
            for i in range(N):F.append([st+j*N+i,st+j*N+(i+1)%N,st+(j+1)*N+(i+1)%N,st+(j+1)*N+i]);P.append(part)
    # gasket drops lower under the frame, as on the sheet
    low=lambda p,a:p+np.c_[0*p[:,0],-a*np.clip((m[1]+1-p[:,1])/4,0,1)];G=[(low(p,.55 if k<5 else .25),d) for k,(p,d) in enumerate(G)]
    rings(G,0);rings(R,1);rings(L,2)
    # lens: a grid of 8 x 8 inside the last ring, a little domed
    last=o-N;k=N//4;b=B-nB*.30;kk=int(np.argmin(b[:,0]-b[:,1]*.9));I=lambda i:(kk+i)%N;g=np.full((k+1,k+1),-1)
    for i in range(k):g[0,i]=last+I(i);g[i,k]=last+I(k+i);g[k,k-i]=last+I(2*k+i);g[k-i,0]=last+I(3*k+i)
    pos={int(j):b[j-last] for j in range(last,last+N)};q=np.zeros((k+1,k+1,2))
    for i in range(k+1):
        for j in range(k+1):
            if g[i,j]>=0:q[i,j]=pos[g[i,j]]
    T=np.linspace(0,1,k+1)
    for i in range(1,k):
        for j in range(1,k):q[i,j]=(1-T[i])*q[0,j]+T[i]*q[k,j]+(1-T[j])*q[i,0]+T[j]*q[i,k]-((1-T[i])*(1-T[j])*q[0,0]+(1-T[i])*T[j]*q[0,k]+T[i]*(1-T[j])*q[k,0]+T[i]*T[j]*q[k,k])
    for _ in range(12):q[1:-1,1:-1]=(q[:-2,1:-1]+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:])/4
    for i in range(1,k):
        for j in range(1,k):
            dm=min(1,np.linalg.norm(b-q[i,j],axis=1).min()/1.6);V.append(back(q[i,j][None],.90-.42*np.sin(dm*np.pi/2)));g[i,j]=o;o+=1
    for i in range(k):
        for j in range(k):F.append([g[i,j],g[i,j+1],g[i+1,j+1],g[i+1,j]]);P.append(2)
    return np.concatenate(V),np.array(F),np.array(P),YF
def turnout(V,F,P,c):
    """each part's faces look away from its own middle line"""
    return F
def box(C,B,Nn,w,t,cols=4,ends=True):
    """flat band with round edges: middle line, width direction, outside direction. rows along the band"""
    n=len(C);prof=[(u,1.) for u in np.linspace(-.92,.92,cols+1)]+[(1.,0)]+[(u,-1.) for u in np.linspace(.92,-.92,cols+1)]+[(-1.,0)];m=len(prof);V=np.concatenate([C[i]+np.array([B[i]*a*w[i]+Nn[i]*b*t[i] for a,b in prof]) for i in range(n)]);F=[[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(n-1) for j in range(m)];return V,np.array(F),m
def flipout(V,F,C):p=V[F];n=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);c=p.mean(1);k=C[np.linalg.norm(c[:,None]-C[None],axis=2).argmin(1)];return F if ((c-k)*n).sum()>0 else F[:,::-1]
def mirror(V,F):return V*[-1,1,1],F[:,::-1]
def ribbon():
    """soft ribbon that hangs from under the strap; one net, cut in two points at the end"""
    p=OV[np.unique(RB)];p=p[p[:,0]>0];zz=np.linspace(144.6,121.5,17);c=np.array([p[np.abs(p[:,2]-a)<1.6][:,:2].mean(0) for a in zz]);k=np.exp(-((zz[:,None]-zz[None])/2.5)**2/2);k/=k.sum(1,keepdims=True);c=k@c;C=np.c_[c,zz];B=nz(np.array([.72,.69,0]));B=np.tile(B,(len(zz),1));Nn=np.tile(nz(np.array([.69,-.72,0])),(len(zz),1));w=np.interp(zz,[121,126,138,145],[1.75,1.6,1.32,1.2]);cols=6;t=np.interp(zz,[121,142,145],[.31,.31,.20])
    C[:,0]+=.10*np.sin(zz*.55);C[:,1]+=.14*np.sin(zz*.42+1)
    V,F,m=box(C,B,Nn,w,t,cols);V=list(V);F=[list(f) for f in F];last=(len(zz)-1)*m
    # two points: inner one long, outer one short
    c0=C[-1];b=B[0];nn=Nn[0];pr=np.linspace(-.92,.92,cols+1)*w[-1];tails=[]
    for side,(a0,a1,L,lean) in enumerate(((0,cols//2,5.0,.55),(cols//2,cols,3.0,.35))):
        top=[last+a for a in range(a0,a1+1)];bot=[last+cols+2+(cols-a) for a in range(a0,a1+1)];rr=5;prev=(top,bot);ed=last+2*cols+3 if side==0 else last+cols+1;pe=ed;pin=None
        mid=(pr[a0]+pr[a1])/2;hw=(pr[a1]-pr[a0])/2;end=mid+(-.8 if side==0 else .5)*hw
        for r in range(1,rr+1):
            q=r/rr;ww=max(hw*(1-q**1.25),.07);cc=mid+(end-mid)*q;zp=-L*q-(0 if side else .0);n0=len(V);u=np.linspace(-1,1,a1-a0+1)
            for x in u:V.append(c0+b*(cc+x*ww)+nn*.31*(1-.45*q)+[0,0,zp+.0*x])
            for x in u:V.append(c0+b*(cc+x*ww)-nn*.31*(1-.45*q)+[0,0,zp])
            V.append(c0+b*(cc+(-1 if side==0 else 1)*(ww*1.08))+[0,0,zp]);V.append(c0+b*(cc+(1 if side==0 else -1)*(ww*1.03))+[0,0,zp]);h=a1-a0+1;T=list(range(n0,n0+h));Bt=list(range(n0+h,n0+2*h));e=n0+2*h;i_=e+1
            for x in range(h-1):F.append([prev[0][x],prev[0][x+1],T[x+1],T[x]]);F.append([prev[1][x+1],prev[1][x],Bt[x],Bt[x+1]])
            oi,ii=(0,h-1) if side==0 else (h-1,0);F.append([prev[0][oi],pe,e,T[oi]][::1 if side else -1][::-1]);F.append([pe,prev[1][oi],Bt[oi],e][::1 if side else -1][::-1])
            if pin is None:F.append([prev[0][ii],T[ii],i_,-1]);F.append([prev[1][ii],i_,Bt[ii],-1]);F.append([prev[0][ii],i_,prev[1][ii],-1])
            else:F.append([prev[0][ii],T[ii],i_,pin]);F.append([pin,i_,Bt[ii],prev[1][ii]])
            prev=(T,Bt);pe=e;pin=i_
        T,Bt=prev;F+=[[T[x],T[x+1],Bt[x+1],Bt[x]] for x in range(len(T)-1)];F+=[[T[0],pe if side==0 else pin,Bt[0],-1],[T[-1],pin if side==0 else pe,Bt[-1],-1]]
    F+=[[a,a+1,2*cols+2-a,2*cols+3-a] for a in range(0)]
    V=np.array(V);F=np.array(F)
    # one side out: neighbours agree
    return V,orient_all(V,F),C
def orient_all(V,F):
    """faces agree with their neighbours, and look outside"""
    import collections;ed=collections.defaultdict(list);fs=[[int(i) for i in f if i>=0] for f in F]
    for k,f in enumerate(fs):
        for a,b in zip(f,f[1:]+f[:1]):ed[(min(a,b),max(a,b))].append((k,a<b))
    seen={0};st=[0];flip={0:False}
    while st:
        k=st.pop();f=fs[k]
        for a,b in zip(f,f[1:]+f[:1]):
            d=a<b
            for j,e in ed[(min(a,b),max(a,b))]:
                if j not in seen:seen.add(j);flip[j]=flip[k]^(e==d);st.append(j)
    fs=[f[::-1] if flip.get(k) else f for k,f in enumerate(fs)];vol=sum(np.dot(V[f[0]],np.cross(V[f[i]],V[f[i+1]])) for f in fs for i in range(1,len(f)-1));fs=[f[::-1] for f in fs] if vol<0 else fs;return np.array([f+[-1]*(4-len(f)) for f in fs])
def build():
    V,F,P,YF=eye();F=orient_all(V,F[P==0]) if 0 else F;parts={}
    # each part apart: gasket and frame look away from the glass middle
    for k,nm in enumerate(('gasket','frame','lens')):
        f=F[P==k];u=np.unique(f);r=np.full(len(V),-1);r[u]=np.arange(len(u));v=V[u];f=r[f]
        if k==2:p=v[f];n=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);f=f if n[:,1].sum()<0 else f[:,::-1]
        else:
            # the front of the frame looks forward, the outside of the gasket outward
            p=v[f];n=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);c=p.mean(1)-v.mean(0);f=f if (n*c).sum()*(1) >0 else f[:,::-1]
        m=mirror(v,f);parts[nm]=(np.r_[v,m[0]],np.r_[f,m[1]+len(v)])
    # bridge between the two glasses
    x=np.linspace(-2.5,2.5,9);y=np.array([-16.9+.028*a*a for a in x]);C=np.c_[x,y+0.0,150.05-.03*x*x];yf=YF(np.array([[2.0,149.7]]))[0];C[:,1]+=yf+1.9-C[-2,1];B=np.tile([0,0,1.],(9,1));Nn=np.tile([0,-1.,0],(9,1));v,f,_=box(C,B,Nn,1.25+.02*x*x,np.full(9,.55),4);parts['bridge']=(v,flipout(v,f,C))
    # strap: out of the gasket, over the temple, under the hair
    p=OV[np.unique(z['strap'])];p=p[p[:,0]>0];a=np.array([[11.3,-11.0,147.5],[12.45,-9.8,147.1],[12.95,-7.6,146.2],[13.0,-5,145.0],[12.6,-2.2,143.8],[11.4,.8,142.8]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];C=CubicSpline(s,a)(np.linspace(0,s[-1],15));T=nz(np.gradient(C,axis=0));Nn=nz(np.c_[C[:,0],np.minimum(C[:,1]*.25,0),0*C[:,0]]);Nn=nz(Nn-T*(T*Nn).sum(1)[:,None]);B=np.cross(Nn,T);w=np.interp(np.linspace(0,1,15),[0,.12,.3,1],[1.9,1.85,1.55,1.4]);v,f,_=box(C,B,Nn,w,np.full(15,.24),4);f=flipout(v,f,C);m=mirror(v,f);parts['strap_g']=(np.r_[v,m[0]],np.r_[f,m[1]+len(v)])
    v,f,C=ribbon();m=(v*[-1,1,1],np.array([[int(i) for i in g if i>=0][::-1]+[-1]*(g<0).sum() for g in f]));parts['ribbon']=(np.r_[v,m[0]],np.r_[f,np.where(m[1]>=0,m[1]+len(v),-1)])
    return parts
COL=dict(gasket=(.16,.12,.17),frame=(.62,.07,.09),lens=(.12,.5,.72),bridge=(.16,.12,.17),strap_g=(.16,.12,.17),ribbon=(.85,.25,.04),hair=(.17,.085,.055))
if __name__=='__main__':
    G=build();pickle.dump(G,open('gear.pkl','wb'));pickle.dump(dict(P=G),open('gq.pkl','wb'))
    from mj import out
    h=np.load('hairq.npz');VV=[HV,h['V']];FF=[HD['F'],np.where(h['Q']>=0,h['Q']+len(HV),-1)];C=[np.tile([.72,.42,.26],(len(HV),1)),np.tile(COL['hair'],(len(h['V']),1))];o=len(HV)+len(h['V'])
    for k,(v,f) in G.items():VV.append(v);FF.append(np.where(f>=0,f+o,-1));C.append(np.tile(COL[k],(len(v),1)));o+=len(v)
    out('gx.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C))
