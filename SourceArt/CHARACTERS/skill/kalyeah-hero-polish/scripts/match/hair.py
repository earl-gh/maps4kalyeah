# headband with a knot behind, a smooth cap and swept tapered locks. Everything rides on the head
from cloth import *
CH=np.array([0,1.2,144.]);AX=np.array([12.6,14.6,13.6])   # skull with thin hair on it
HV=HD['V'];HT=tri(HD['F'])
def skull():
    """smooth skull: his own skin where it exists, carried on over the open top"""
    az=np.arange(48)*2*np.pi/48;el=np.radians(np.arange(-30,91,7.5));R_=[]
    for e in el:
        d=np.c_[np.sin(az)*np.cos(e),-np.cos(az)*np.cos(e),0*az+np.sin(e)];r=ray(OV,HS_,np.repeat(CH[None],48,0),d,'far');R_.append(r)
    R_=np.array(R_);R_=np.where((R_>8)&(R_<19),R_,np.nan)
    E_=np.array([[1/np.sqrt((np.sin(a)*np.cos(e)/11.6)**2+(np.cos(a)*np.cos(e)/(15.2 if np.cos(a)>0 else 12.6))**2+(np.sin(e)/13.2)**2) for a in az] for e in el]);return az,el,R_,E_
HS_=np.load('old_parts.npz')['skin']
def surf(az,el,off=0):      # point on the hair ball, az 0 front, positive to the left of the hero
    c,s=np.cos(el),np.sin(el);d=np.stack([np.sin(az)*c,-np.cos(az)*c,s],-1);fr=np.cos(az)*c;b=np.where(fr>0,15.4,13.6);lo=np.clip(-s,0,1);ax=11.9-2.2*lo;b=b-np.where(fr<0,3.0,0)*lo;r=1/np.sqrt((d[...,0]/ax)**2+(d[...,1]/b)**2+(d[...,2]/13.4)**2);return CH+d*(r+off)[...,None]
def bandring():
    """the skin at the height of the band: 40 points"""
    n=40;a=np.arange(n)*2*np.pi/n;z=147.6*(.5+.5*np.cos(a))+143.6*(.5-.5*np.cos(a));o=np.c_[0*a,0*a+.8,z];d=np.c_[np.sin(a),-np.cos(a),0*a];h=ray(HV,HT,o,d,'near');e=1/np.sqrt((np.sin(a)/11.2)**2+(np.cos(a)/np.where(np.cos(a)>0,15.3,12.0))**2)
    h=np.where(np.isfinite(h)&(np.abs(h-e)<2.2),h,e);h=(h+h[(-np.arange(n))%n])/2;return a,o,d,lowpass(h,5)
RA=np.arange(0,360,20);RR_=np.array([18.1,17.4,15.8,14.5,13.8,13.8,12.9,12.3,12.3,12.3,12.6,12.9,13.1,13.8,14.4,15.4,16.7,17.8])
def bandr(a):return np.interp(np.degrees(a)%360,np.r_[RA,360],np.r_[RR_,RR_[0]])
def bandc(a):
    """middle height and half height of the folded bandana; it is drawn together towards the knot"""
    c=.5+.5*np.cos(a);w=np.abs((a-np.pi+np.pi)%(2*np.pi)-np.pi);g=np.exp(-((np.pi-w)/.42)**2);return np.interp(c,[0,.5,1],[142.7,144.6,148.45]),np.interp(c,[0,.5,1],[1.95,2.4,2.95])*(1-.36*g)
def foldz(a):
    """a square folded from corner to corner and over again: the two edges of the layers run at a slant, never level. -1 lower edge, 1 upper edge"""
    return -.24+.33*np.sin(a+.5)+.09*np.sin(3*a+1),.42-.27*np.sin(a+.1)+.08*np.sin(2*a+.4)
BN,BR=84,20      # points round and up
def band():
    n=BN;a=np.arange(n)*2*np.pi/n;d=np.c_[np.sin(a),-np.cos(a),0*a];zc,hf=bandc(a);o=np.c_[0*a,0*a+.8,zc];h=lowpass(bandr(a),6)+.10;g=np.exp(-(((a-np.pi))/.40)**2);s1,s2=foldz(a);V=[]
    row=[(-1+0*a,-2.1),(-1+0*a,.0),(-.97+0*a,.22),(-.86+0*a,.37),(s1*.5-.5,.27),(s1-.13,.36),(s1-.03,.38),(s1+.015,.26),(s1+.03,.08),(s1+.10,.08),((s1+s2)/2,.20),(s2-.13,.30),(s2-.03,.32),(s2+.015,.20),(s2+.03,.04),(s2+.10,.04),((s2+1)/2+.02,.15),(.93+0*a,.12),(1+0*a,-.05),(1+0*a,-1.2)]
    for r,(z,off) in enumerate(row):
        w=.10*np.sin(5*a+z*2.2)+.07*np.sin(11*a+z*4+1)+g*(.42+.20*np.sin(z*8.5+np.abs(a-np.pi)*3));sl=.06*np.sin(4*a+.7)+.04*np.sin(9*a+2);V+=list(o+d*(h+off+w*(off>-.5))[:,None]+np.array([0,0,1.])*((z+sl*(abs(np.mean(z))>.9))*hf)[:,None])
    F=np.array([[r*n+j,r*n+(j+1)%n,(r+1)*n+(j+1)%n,(r+1)*n+j] for r in range(BR-1) for j in range(n)]);V=np.array(V);F=orient(V,F,lambda c:(c-CH)*[1,1,0]);i=n//2;k=o[i]+d[i]*(h[i]+.95);VV=[V];FF=[F];nn=len(V)
    # knot: a round lump of cloth, one turn of the cloth goes over it at a slant
    m,L_=14,8;t=np.arange(m)*2*np.pi/m;K=[]
    for q in np.linspace(.32,np.pi-.32,L_):
        x=-np.cos(q);r=np.sin(q)**.8;u=np.sin(t)*r;y=np.cos(t)*r;w=x*.55+u*.83;tu=1+.20*np.exp(-(w/.42)**2)-.10*np.exp(-((np.abs(w)-.62)/.16)**2)*(y>-.3);K+=list(k+np.c_[(x+0*t)*1.95*tu,y*1.15*tu,u*1.6*tu])
    f=[[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(L_-1) for j in range(m)];N=(L_-1)*m;K+=[k+[-1.95,0,0],k+[1.95,0,0]];c0=L_*m
    for j in range(0,m,2):f+=[[c0,j,j+1,(j+2)%m],[c0+1,N+j,N+j+1,N+(j+2)%m]]
    K=np.array(K);f=orient(K,np.array(f),lambda c:c-k);VV.append(K);FF.append(f+nn);nn+=len(K);tails=[]
    # the two corners of the square: short leaves that hang out in a V, each with a second layer under it
    for s,L,b,dy,ws in((1,6.9,4.1,.55,1.),(-1,6.3,-4.3,.55,1.),(1,5.4,4.9,.15,.86),(-1,5.5,-3.0,.15,.86)):
        R_=10;q=np.linspace(0,1,R_);c=k+np.c_[.7*s+b*q**.95,dy+1.25*np.sin(q*2.3),-.6-L*q];w=np.interp(q,[0,.12,.35,.58,.8,1],[.55,.8,1.45,1.6,.95,.07])*ws;T_=nz(np.gradient(c,axis=0));wd=nz(np.cross(T_,[0,1.,0])+np.c_[0*q,.45*np.sin(q*3+s),0*q]);nr=nz(np.cross(wd,T_));nr*=np.sign((nr[:,1:2]).mean());S=[];ri=np.interp(q,[0,.3,1],[.5,.34,.06])
        for i in range(R_):
            for u,e in((-1,0),(-.5,.10),(0,1.),(.5,.10),(1,0),(.5,-.12),(0,.25),(-.5,-.12)):S.append(c[i]+wd[i]*u*w[i]+nr[i]*(e if abs(u)>.4 else e*ri[i]))
        S=np.array(S);f=[[i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j] for i in range(R_-1) for j in range(8)];e=(R_-1)*8;f=np.array(f+[[e,e+1,e+6,e+7],[e+1,e+2,e+5,e+6],[e+2,e+3,e+4,e+5]][:0]+[[e+0,e+1,e+7,-1][:3]+[e+7]][:0]);f=orient(S,f,lambda x:x-c[cKDTree(c).query(x)[1]]);VV.append(S);FF.append(f+nn);tails.append((nn,len(S)));nn+=len(S)
    return np.concatenate(VV),np.concatenate(FF),tails
def cap():
    """the hair close to the head: closed shell from the crown to the band and on to the nape"""
    n=40;a,o,d,h=bandring();V=[];rows=11
    for r in range(1,rows+1):
        e=np.pi/2*(1-r/rows)+.22*r/rows;t=(r/rows)**1;P=surf(a,np.full(n,e),0.0);b=o+d*(h+.35)[:,None]+np.array([0,0,1.2]);k=sm((r-6)/5.);V+=list(P*(1-k)+b*k)
    top=len(V);V.append(surf(np.array(0.),np.array(np.pi/2)));F=[[(r)*n+j,(r)*n+(j+1)%n,(r+1)*n+(j+1)%n,(r+1)*n+j] for r in range(rows-1) for j in range(n)]+[[top,j,j+1,(j+2)%n] for j in range(0,n,2)]
    # nape shell under the band, from ear to ear behind
    m=21;aa=np.radians(np.linspace(98,262,m));q0=len(V);Z_=[144.,141.5,139,136.5,134,131.5,129.4];
    for z in Z_:
        rr=ray(HV,HT,np.c_[0*aa,0*aa+.5,0*aa+z],np.c_[np.sin(aa),-np.cos(aa),0*aa],'near');e=np.interp(z,[129,134,138,144],[7.2,9.0,10.6,11.6])*(1+.02*0*aa);rr=np.where(np.isfinite(rr)&(rr<13.5),rr,e);rr=np.minimum(rr,e*1.12)+.45+.5*np.interp(z,[129,134],[0,1]);V+=list(np.c_[np.sin(aa)*rr,.5-np.cos(aa)*rr,0*aa+z+.9*np.abs(np.cos(aa*1))*0])
    F+=[[q0+r*m+j,q0+r*m+j+1,q0+(r+1)*m+j+1,q0+(r+1)*m+j] for r in range(len(Z_)-1) for j in range(m-1)];V=np.array(V);F=orient(V,np.array(F),lambda c:c-CH*[1,1,0]-np.c_[0*c[:,0],0*c[:,0],np.where(c[:,2]>147,140,c[:,2])]);return V,F
SEC=((-1,0),(-.62,.62),(0,1),(.62,.62),(1,0),(.55,-.34),(0,-.42),(-.55,-.34))
def lock(C,N,w,t,tw=0):
    """one lock: middle line C, outside direction N, half width w, thickness t. Broad in the middle, sharp at the tip"""
    n=len(C);T=nz(np.gradient(C,axis=0));N=nz(N-T*(N*T).sum(1)[:,None]);B=np.cross(T,N);c,s=np.cos(tw),np.sin(tw);c=np.broadcast_to(c,n)[:,None];s=np.broadcast_to(s,n)[:,None];N,B=N*c+B*s,B*c-N*s;V=[]
    for i in range(n):V+=[C[i]+B[i]*u*w[i]+N[i]*e*t[i] for u,e in SEC]
    k=8;F=[[i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j] for i in range(n-1) for j in range(k)];V=np.array(V);return V,orient(V,np.array(F),lambda x:x-C[cKDTree(C).query(x)[1]])
def curve(P,m):P=np.array(P,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];return CubicSpline(s/s[-1],P)(np.linspace(0,1,m))
D=np.radians
def locks():
    """list of locks: angle round the head and height at root, middle and tip; how far it stands off; half width; thickness"""
    rg=np.random.default_rng(4);L=[]
    def arc(a0,e0,a1,e1,l0,l1,l2,w,t,m=9,sw=0,a2=None):
        q=np.linspace(0,1,m);a=D(a0+(a1-a0)*q**.9)+D(sw)*np.sin(q*np.pi);e=D(e0+(e1-e0)*q);off=l0+(l1-l0)*np.sin(np.minimum(q*1.25,1)*np.pi/2)+(l2-l1)*q**2.2;C=surf(a,e,off);N=C-CH;wd=np.interp(q,[0,.18,.45,.75,.93,1],[.62,.95,1,.66,.22,.03])*w;th=np.interp(q,[0,.3,.6,.9,1],[.8,1,.85,.3,.03])*t;L.append(lock(C,N,wd,th,D(rg.uniform(-9,9))))
    # crown: whorl behind the middle, three layers, each hides the roots of the one below. Big and small locks change, no even row
    bk=lambda a:.5-.5*np.cos(D(a))      # 0 in front, 1 behind
    for k,a in enumerate(np.arange(62,300,14.5)):arc(a*.92+14,58,a+rg.uniform(-6,6),9-9*bk(a)+rg.uniform(-5,4),.0,1.1,1.5+rg.uniform(0,1.6),(3.6,2.5,3.1)[k%3],1.4,9,rg.uniform(-10,10))
    for k,a in enumerate(np.arange(58,304,18.5)):arc(a,72,a+rg.uniform(-10,14),22-8*bk(a)+rg.uniform(-7,5),.4,1.9,2.6+rg.uniform(0,1.9),(4.0,2.7)[k%2],1.6,9,rg.uniform(-12,12))
    for k,a in enumerate(np.arange(70,300,27)):arc(a,86,a+rg.uniform(-10,16),39+rg.uniform(-8,6),1.0,2.8,3.9+rg.uniform(0,1.8),(4.0,3.0)[k%2],1.7,9,rg.uniform(-14,14))
    # front: swept to his right, over the band; the parting sits left of the middle
    for a0,a1,e1,l,w in((40,74,2,2.3,3.0),(34,60,7,2.6,3.5),(24,46,2,2.7,3.0),(18,33,9,2.7,3.0),(14,20,13,2.7,2.8)):arc(a0+6,72,a1,e1,.4,2.1,l,w,1.4,10,7)
    for a0,a1,e1,l,w in((12,4,12,2.9,2.9),(8,-9,5,3.1,3.0),(0,-24,8,3.1,3.3),(-8,-38,0,2.8,3.2),(-22,-54,4,2.5,3.5),(-36,-74,0,2.3,3.2)):arc(a0+6,74,a1,e1,.4,2.2,l,w,1.5,10,-8)
    for a0,a1,e1,l,w in((16,-18,24,4.2,3.3),(4,-44,20,4.2,3.6),(-20,-72,22,3.9,3.7),(30,72,24,3.9,3.6),(24,42,26,4.1,3.1)):arc(a0+8,86,a1,e1,1.0,3.0,l,w,1.6,10,-6)
    # top: a few short ones that stand up
    for a0,a1,e1 in((180,150,48),(200,214,46),(90,112,50),(-60,-94,48),(20,-14,50)):arc(a0,88,a1,e1,1.2,3.1,4.6,3.2,1.5,9,8)
    # sideburns before the ears, from under the band
    for s in(1,-1):
        for x,y,z0,z1,w in((10.9,-6.9,146.5,137.6,1.05),(11.3,-5.4,146.5,139.0,1.0)):C=curve([[s*x,y,z0],[s*(x+.15),y+.1,(z0+z1)/2+.6],[s*(x-.35),y-.5,z1]],7);q=np.linspace(0,1,7);L.append(lock(C,np.tile([s*1.,-.25,0],(7,1)),np.interp(q,[0,.5,1],[1,.8,.03])*w,np.interp(q,[0,.5,1],[.5,.45,.03])))
    # back of the head and nape, three layers from the top one down to the neck
    for z0,z1,off,w,st,n in((139.5,126.2,.9,2.3,0,10),(143.0,130.6,1.6,2.6,.5,10),(145.2,135.8,2.2,2.8,0,9)):
        for k in range(n):
            a=D(104+(256-104)*(k+st)/(n-1+st*2) if st else 104+(256-104)*k/(n-1));dz=rg.uniform(-1.2,1.2);q=np.linspace(0,1,8);z=z0+(z1+dz-z0)*q;r=np.interp(z,[124,129,134,138,146],[7.6,7.9,9.6,11.0,12.2])+off*np.sin(np.minimum(q*1.6,1)*np.pi/2)+(.9+rg.uniform(0,.9))*q**3;b=a+D(rg.uniform(-7,7))*q**1.5;C=np.c_[np.sin(b)*r*.98,.6-np.cos(b)*r,z];wd=np.interp(q,[0,.2,.5,.8,1],[.75,1,.95,.5,.03])*w;th=np.interp(q,[0,.4,.8,1],[.7,1,.5,.03])*1.05;L.append(lock(C,C-np.c_[0*z,0*z+.6,z+1],wd,th,D(rg.uniform(-10,10))))
    return L
if __name__=='__main__':
    from mj import out
    import pickle
    Q_=pickle.load(open('parts.pkl','rb'));P=Q_['P'];V1,F1,tl=band();V2,F2=cap();z=np.load('hairq.npz');HQ,HF=z['V'],z['Q'];HTq=tri(HF)
    # the cap stays under his hair
    c=V2-CH;r=np.linalg.norm(c,axis=1);d=c/r[:,None];hit=ray(HQ,HTq,np.repeat(CH[None],len(V2),0),d,'near');r=np.where(np.isfinite(hit)&(hit>6),np.minimum(r,hit-.45),r*.97);nb_=nbr(F2,len(V2))
    for _ in range(3):r=np.minimum(r,.5*r+.5*(nb_@r))
    V2=CH+d*r[:,None];L=[(HQ,HF)]
    o=0;VV=[];FF=[];C=[]
    pickle.dump(dict(band=(V1,F1,tl),cap=(V2,F2),locks=L),open('hair.pkl','wb'))
    hf=P['head'][1];hz=np.where(hf>=0,P['head'][0][:,2][hf],999).min(1);hy=np.where(hf>=0,P['head'][0][:,1][hf],0).mean(1);kf=hz<148.3-2.0*sm((hy+12)/12);Q_['FI']['head']=np.where(BS['FP']==pn.index('head'))[0][kf];hf=hf[kf];P['head']=(P['head'][0],hf)+tuple(P['head'][2:]);pickle.dump(Q_,open('parts2.pkl','wb'))
    R_=[(P['head'][0],P['head'][1],(.80,.55,.40)),(P['chest'][0],P['chest'][1],(.80,.55,.40)),(P['tank'][0],P['tank'][1],(.33,.34,.36)),(P['towel'][0],P['towel'][1],(.95,.94,.9)),(V1,F1,(.35,.37,.6)),(V2,F2,(.2,.18,.18))]+[(a,b,(.27,.24,.24)) for a,b in L]
    for v,f,c in R_:VV.append(v);FF.append(np.where(f>=0,f+o,-1));C.append(np.tile(c,(len(v),1)));o+=len(v)
    out('h.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C));print('hair points',sum(len(l[0]) for l in L)+len(V2),'quads',(HF[:,3]>=0).sum())
