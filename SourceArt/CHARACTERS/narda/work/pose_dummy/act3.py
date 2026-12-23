# Only the action, then back to ready. Eyes stay on the target, the other hand balances, fingers open on the exact release frame.
import act2
from act2 import *
from scipy.optimize import least_squares
act2.LAG.update(pel=0,hip=0,back=.7,look=.2,sh=.8,up=1.2,an=1.7);act2.DMP.update(pel=.9,hip=.85,back=.82,look=.95,sh=.85,up=.80,an=.84)
GRIP=(.62,.66,.70,.74,.75,0);PINCH=(.50,.55,.85,.92,.62,0);REST_=(.22,.28,.36,.42,.15,.4);OPEN=(.02,.05,.10,.15,.05,.9);FLK=(.12,.86,.35,.42,.72,.2);FLK2=(.10,.02,.25,.35,.15,.4);FIST=(1,1,1,1,.95,0);SCIS=(.0,.0,1,1,.95,1.5)
READY=dict(pel=(-1,0,-6),hip=(6,0,-16),back=(6,0,8),look=(0,0,0),arm_l=((.42,.55,-.80),(.8,-.6,-.2),72,5,0,GRIP),arm_r=((-.45,-.05,-1),(-.6,-1,0),62,15,8,REST_),leg_l=(9,12,0,0,4,8),leg_r=(-12,-9,0,6,-34,-26))
def V_(b,**k):o=dict(b);o.update(k);return o
# toss of the marker: arm swings back low, weight steps on the front foot, arm swings up and the hand opens
TA=V_(READY,pel=(-5,-6,-11),hip=(12,-3,-30),back=(12,-4,-16),arm_l=((.45,.85,-.55),(.9,-.2,-.6),50,5,0,GRIP),arm_r=((-.42,-.95,-.55),(-.3,.2,-1),14,-50,10,PINCH),leg_l=(9,14,0,0,2,6),leg_r=(-12,-9,0,4,-40,-32))
TB=V_(READY,pel=(1,12,-13),hip=(14,2,4),back=(10,2,12),arm_l=((.62,.05,-.90),(.7,-1,0),62,5,0,GRIP),arm_r=((-.24,1,.22),(-.5,0,-1),12,-60,-12,PINCH),leg_l=(9,30,0,0,0,4),leg_r=(-12,-9,0,34,-24,-14))
# flick of the spark: hand up beside the face where the player sees it, middle finger loaded on the thumb, short punch of the forearm, finger snaps open
FA=V_(READY,pel=(-2,-2,-7),hip=(6,-1,-24),back=(6,-2,-10),arm_l=((.45,.45,-.85),(.8,-.6,-.2),76,5,0,GRIP),arm_r=((-.95,.42,-.12),(-.35,-.3,-1),112,30,-18,FLK),sh_r=6)
FB=V_(READY,pel=(-3,5,-9),hip=(9,-2,-8),back=(8,-3,2),arm_l=((.52,.25,-.90),(.8,-.8,-.1),72,5,0,GRIP),arm_r=((-.52,1,.16),(-.5,-.1,-1),26,40,18,FLK),sh_r=6,leg_l=(9,20,0,0,2,6),leg_r=(-12,-9,0,20,-30,-20))
# calling out: fist loads beside the shoulder, then drives straight at the enemy and stops
DA=V_(READY,pel=(-4,-5,-9),hip=(6,-2,-34),back=(4,-3,-18),arm_l=((.40,.80,-.60),(.8,-.3,-.5),58,5,0,GRIP),arm_r=((-.85,-.40,-.25),(-.4,-.6,-.6),122,40,0,FIST),sh_r=6,leg_l=(9,14,0,0,2,6),leg_r=(-13,-10,0,4,-42,-34))
DB=V_(READY,pel=(1,12,-14),hip=(12,0,8),back=(9,0,16),arm_l=((.62,-.15,-.85),(.7,-1,0),84,5,0,GRIP),arm_r=((-.62,1,.14),(-.6,0,-.8),8,72,0,FIST),sh_r=4,leg_l=(9,32,0,0,0,4),leg_r=(-13,-10,0,34,-26,-14))
# the round: fist bounces twice, on the third beat the hand shows the choice
RU=V_(READY,hip=(5,0,-10),back=(4,0,2),pel=(-1,2,-6),arm_r=((-.95,.45,-.42),(-.5,-.5,-.7),104,40,-14,FIST));RD=V_(READY,hip=(8,0,-6),back=(8,0,4),pel=(-1,3,-9),arm_r=((-.90,.62,-.60),(-.5,-.5,-.7),64,40,14,FIST));RP=V_(READY,hip=(10,0,2),back=(9,0,10),pel=(0,9,-12),arm_r=((-.72,1,.10),(-.6,-.1,-.8),16,70,-34,FIST),leg_l=(9,24,0,0,0,4),leg_r=(-12,-9,0,24,-28,-18))
def reach(p,q,tgt,bow):
    """arm angles that put the hand joint on a point, measured from the chest"""
    p=dict(p);o=p['arm_'+q]
    def f(x):p['arm_'+q]=(x[:3],bow,x[3],*o[3:]);c=controls(p);_,P,_=solve(c);return np.r_[(P['hand_'+q]-tgt(P))/3,(np.linalg.norm(x[:3])-1)]
    r=least_squares(f,np.r_[nz(o[0]),o[2]],x_scale=(1,1,1,60),diff_step=1e-3,max_nfev=40);p['arm_'+q]=(tuple(r.x[:3]),bow,float(np.clip(r.x[3],3,140)),*o[3:]);return p,float(np.abs(r.fun[:3]).max()*3)
def sling_poses():
    b=V_(READY,pel=(-1,2,-8),hip=(3,0,-46),back=(2,0,-14),look=(2,0,0),leg_l=(8,16,0,0,-4,2),leg_r=(-11,-12,0,4,-58,-46),arm_l=((.1,1,.05),(1,0,-.5),6,8,0,GRIP),arm_r=((-.7,.2,.05),(-1,-.6,.1),130,70,0,PINCH),sh_l=2,sh_r=4)
    L=lambda P:P['head']+np.array([1.,-50,-1.]);b,e1=reach(b,'l',L,(1,0,-.5));N_=lambda P:P['hand_l']+np.array([-6,14,-1.]);n,e0=reach(b,'r',N_,(-1,-.1,-.7));D,e2=reach(b,'r',lambda P:P['head']+np.array([-11,3.,-4.]),(-1,-.5,.12));print('hands miss their points by cm',round(e0,1),round(e1,1),round(e2,1))
    R_=V_(D,back=(0,0,-18));a=list(R_['arm_r']);a[0]=tuple(nz(np.array(a[0])/np.linalg.norm(a[0])+np.array([-.25,-.30,0])));a[2]-=12;a[5]=OPEN;R_['arm_r']=tuple(a);return n,D,R_
J1=V_(READY,pel=(-1,2,-24),hip=(26,0,-10),back=(16,0,4),look=(-6,0,0),arm_l=((.5,-.35,-.9),(.6,-1,0),40,5,0,GRIP),arm_r=((-.5,-.5,-.9),(-.6,-1,0),36,10,5,REST_))
J2=V_(READY,pel=(0,3,3),hip=(4,0,-6),back=(-4,0,2),arm_l=((.55,.7,.25),(.8,0,-.8),62,5,0,GRIP),arm_r=((-.60,.6,.15),(-.8,0,-.8),66,10,0,REST_),leg_l=(9,6,2,48,2,4),leg_r=(-10,-6,0,52,-14,-8))
J3=V_(READY,pel=(0,2,-6),hip=(12,0,-8),back=(12,0,4),arm_l=((.70,.55,-.35),(.8,-.3,-.8),64,5,0,GRIP),arm_r=((-.85,.25,-.25),(-.6,-.6,-.6),54,10,0,OPEN),leg_l=(10,17,19,14,2,8),leg_r=(-10,-11,13,52,-10,-10))
J4=V_(READY,pel=(0,0,-1),hip=(6,0,-10),back=(8,0,4),look=(6,0,0),arm_l=((.85,.35,-.05),(.6,-.6,-.6),50,5,0,GRIP),arm_r=((-1,.15,.05),(-.4,-.6,-.6),40,10,0,OPEN),leg_l=(9,8,3,24,4,8),leg_r=(-11,-8,1,34,-22,-16))
J5=V_(READY,pel=(-1,2,-23),hip=(22,0,-14),back=(14,0,6),look=(-4,0,0),arm_l=((.75,.45,-.70),(.7,-.6,-.4),58,5,0,GRIP),arm_r=((-.75,.10,-.75),(-.6,-.8,0),44,10,0,REST_))
S1=V_(READY,pel=(0,4,-20),hip=(18,0,-20),back=(14,0,4),leg_l=(8,26,0,-8,2,4),leg_r=(-12,-10,0,26,-26,-18))
S2=V_(READY,pel=(-3,-10,-47),hip=(-26,-8,-24),back=(20,6,14),look=(4,0,0),arm_l=((.35,.95,-.12),(1,0,-.6),46,5,0,GRIP),arm_r=((-.62,-.70,-.62),(-.6,-1,.1),16,-10,-40,OPEN),leg_l=(6,66,3,-34,-4,4),leg_r=(-15,14,1,30,-40,-66))
I2=V_(READY,pel=(0,.5,-6.8),hip=(6,1,-15),back=(8,-1,8))
def clips():
    n,D,R_=sling_poses()
    return dict(
     toss=dict(name='HOPSCOTCH BLINK: toss the marker',n=34,seq=[(READY,0,5,4),(TA,1,5,4),(TB,8,7.5,4),(READY,17,4.2,6)],fr=[(0,REST_),(2,PINCH),(11,PINCH),(12.5,OPEN),(17,OPEN),(23,REST_)],rel=11,kind='stone'),
     flick=dict(name="BLINDMAN'S FLICK: flick the spark",n=32,seq=[(READY,0,5,4),(FA,1,5.5,4),(FB,9,8,4),(READY,17,4.4,6)],fr=[(0,REST_),(4,FLK),(11,FLK),(12,FLK2),(17,FLK2),(23,REST_)],rel=11,kind='spark'),
     duel=dict(name='ROCK PAPER DUEL: call out the enemy',n=36,seq=[(READY,0,5,4),(DA,1,5,4),(DB,9,8.5,4),(READY,20,4.2,6)],fr=[(0,REST_),(4,FIST),(22,FIST),(28,REST_)],rel=99,kind=''),
     round=dict(name='ROCK PAPER DUEL: bato, bato, pik!',n=46,seq=[(READY,0,5,4),(RU,1,6,4),(RD,6,7.5,3),(RU,11,6.5,3),(RD,16,7.5,3),(RU,21,6.5,3),(RP,26,8.5,4),(READY,37,4.2,6)],fr=[(0,REST_),(3,FIST),(27,FIST),(29,SCIS),(38,SCIS),(43,REST_)],rel=99,kind=''),
     sling=dict(name='SLINGSHOT: draw, hold, release',n=44,seq=[(READY,0,5,4),(n,1,5.5,5),(D,8,4.5,3),(R_,24,9,3),(READY,31,4.2,6)],fr=[(0,REST_),(4,PINCH),(24,PINCH),(25,OPEN),(30,OPEN),(37,REST_)],rel=24,kind='sling'),
     idle=dict(name='READY STANCE',n=40,seq=[(READY,0,5,4),(I2,1,.5,4),(READY,20,.5,4)],fr=[(0,REST_),(40,REST_)],rel=99,kind=''),
     run=dict(name='RUN',n=36,run=True,fr=[(0,REST_),(40,REST_)],rel=99,kind=''),
     jump=dict(name='JUMP',n=36,seq=[(READY,0,5,4),(J1,1,6.5,3),(J2,5,9,2),(J3,9,5.5,4),(J4,15,5.5,4),(J5,19,8,2),(READY,24,4.5,5)],air=(7,20,52),fr=[(0,REST_),(40,REST_)],rel=99,kind=''),
     slide=dict(name='SLIDE',n=40,seq=[(READY,0,5,4),(S1,1,6.5,4),(S2,5,6,5),(READY,27,4.2,7)],fr=[(0,REST_),(8,OPEN),(27,OPEN),(33,REST_)],rel=99,kind=''))
fk6=lambda K_,f:np.array([np.interp(f,[k[0] for k in K_],[k[1][i] for k in K_]) for i in range(6)])
def solved(c):
    if c.get('run'):
        import mocap,anime;J=mocap.retarget('127_06');J=anime.yaw_all(J,-np.degrees(np.arctan2(*(J[34]['hips']-J[4]['hips'])[[0,1]]*np.array([1,-1]))),J[4]['hips'])
        return [mocap.fk(J[i+4],GRIP,REST_) for i in range(c['n'])]
    S0=act2.solve
    n=[0]
    def s2(o):
        f=n[0];n[0]+=1;o['an_r'][3:9]=fk6(c['fr'],f)
        if 'air' in c:
            a,b,hh=c['air'];z=hh*max(1-((f-(a+b)/2)/((b-a)/2))**2,0);o['pel']=o['pel']+np.array([0,0,z])
            for q in 'lr':o['leg_'+q]=o['leg_'+q]+np.array([0,0,z,0,0,0])
        return S0(o)
    act2.solve=s2
    try:return act2.play(c)
    finally:act2.solve=S0
# things in the hands: slingshot, marker, spark. Fixed number of points so that they can move each frame
def tube(p0,p1,r,n=8):
    d=nz(np.subtract(p1,p0));u=nz(np.cross(d,(.3,.5,.8)));v=np.cross(d,u);X=[np.array(p)+(u*np.cos(a)+v*np.sin(a))*r for p in(p0,p1) for a in np.linspace(0,2*np.pi,n,endpoint=False)];return X,[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[list(range(n))[::-1],list(range(n,2*n))]
def sph(r,n=10,m=7):
    X=[(r*np.sin(b)*np.cos(a),r*np.sin(b)*np.sin(a),r*np.cos(b)) for b in np.linspace(.05,np.pi-.05,m) for a in np.linspace(0,2*np.pi,n,endpoint=False)];return X,[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(m-1) for j in range(n)]
SLX,PF,PC=[],[],[]
def ap(X,F,c,off):
    for f in F:PF.append([i+off for i in f]);PC.append(c)
    return len(X)
off=0
for a,b,r in(((-5,0,0),(3.2,0,0),1.05),((3.2,0,0),(6,3.4,0),.85),((3.2,0,0),(6,-3.4,0),.85),((6,3.4,0),(9.5,3.6,0),.75),((6,-3.4,0),(9.5,-3.6,0),.75)):X_s,F_=tube(a,b,r);SLX+=X_s;off+=ap(X_s,F_,(.30,.13,.04),off)
SLX=np.array(SLX);nS=off
for _ in range(2):off+=ap([0]*8,[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],(.55,.05,.04),off)
STX,F_=sph(2.7);STX=np.array(STX)*[1,1,.62];off+=ap(STX,F_,(.80,.80,.76),off);SPX,F_=sph(2.4);SPX=np.array(SPX);off+=ap(SPX,F_,(1.,.45,.05),off)
WAX=np.array([(x,y,z) for z in(0,230) for x,y in((-75,-430),(-330,-430),(-330,-455),(-75,-455))],float);off+=ap(WAX,[[0,1,2,3],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],(.17,.20,.24),off)
def pinch(s):return (s[1]['index_03_r']+s[0]['index_03_r']@(nz(h('index_03_r')-h('index_02_r'))*1.4)+s[1]['thumb_03_r']+s[0]['thumb_03_r']@(nz(h('thumb_03_r')-h('thumb_02_r'))*1.6))/2
def props(c,S):
    out=[];rel=c['rel'];P0=None;pt=[pinch(s) for s in S];ground=1.7
    if rel<90:
        P0=pt[min(rel,len(S)-1)]
    for f,s in enumerate(S):
        R,P,_=s;hl=R['hand_l'];a=A['l'];org=P['hand_l']+hl@(a['g']*6.6-(-a['pn'])*-2.3);up,la=hl@a['k'],hl@a['pn'];B=np.stack([up,la,np.cross(up,la)],1);X=[org+SLX@B.T]
        tips=[org+B@np.array([9.3,y,0]) for y in(3.6,-3.6)];mid=(tips[0]+tips[1])/2;draw=c['kind']=='sling' and 5<=f<=rel;po=pt[f] if draw else mid+np.array([0,2.5,-6.5])*(1 if not(c['kind']=='sling' and rel<f<rel+4) else 0)+(np.array([0,-7+4*(f-rel),0]) if c['kind']=='sling' and rel<f<rel+4 else 0)
        for t in tips:
            q=[]
            for p in(t,po):q+=[p+np.array([dx,0,dz])*.45 for dx,dz in((-.4,-1),(.4,-1),(.4,1),(-.4,1))]
            X.append(np.array(q))
        away=np.array([0,0,-900.]);st=sp=away
        if c['kind']=='stone':
            if 3<=f<=rel:st=pt[f]+R['hand_r']@(A['r']['g']*1.6)
            elif f>rel:
                P0=pt[rel];t=(f-rel)/30;v=np.array([12.,-620,250]);st=P0+v*t+np.array([0,0,-490*t*t]);
                if st[2]<ground:t0=(250+np.sqrt(250**2+4*490*(P0[2]-ground)))/980;st=P0+v*min(t0+.35*(1-np.exp(-(t-t0)*6)),9)*1.0;st[2]=ground+max(0,16*np.sin(np.pi*np.clip((t-t0)/.2,0,1)))
        if c['kind']=='sling':
            if 4<=f<=rel:st=pt[f]
            elif f>rel:st=mid+np.array([0,-1,.02])*190*(f-rel)
            if f>rel+9:st=away
        if c['kind']=='spark':
            if f==rel or f==rel-1:sp=pt[f]
            elif f>rel:
                u=min((f-rel)/13,1);wy=c.get('wy',0);p0,p1,p2=P0,np.array([20,-560+wy,150.]),np.array([-190,-560+wy,120.]);sp=(1-u)**2*p0+2*u*(1-u)*p1+u*u*p2
                if u>=1:sp=np.array([-190,-560+wy,120.])
        k=1.
        if c['kind']=='spark' and f>rel+13:k=max(1+5*np.sin(np.pi*min((f-rel-13)/4,1)),.01) if f<rel+17 else .01
        w_=np.array([0,c.get('wy',0),0.]);X+=[STX+st,SPX*k+sp,WAX+w_ if c['kind']=='spark' else WAX*0+away];out.append(np.concatenate(X).astype('f4'))
    return out
def job3(a):
    k,c=a;HIT.clear();S=solved(c);n=len(S);X=np.array([skin(*s) for s in S],dtype='f4')
    up=np.zeros(n)
    if k in('run','slide'):
        up=np.maximum(-X[:,:,2].min(1),0);X[:,:,2]+=up[:,None]
    tr=np.zeros(n)
    if k=='slide':tr=np.cumsum(np.interp(np.arange(n),[0,5,14,27,31],[17,20,15,4,0]))
    X[:,:,1]-=tr[:,None]
    pr=[p+np.array([0,-t,u],'f4') for p,u,t in zip(props(c,S),up,tr)];mv=np.c_[tr*0,-tr,up];v=lambda b:np.r_[0,np.linalg.norm(np.diff([s[1][b] for s in S],axis=0),axis=1)];q='r';look=[ang(s[0]['head']@np.array([0,-1.,0]),(0,-1,0)) for s in S];hw=max(aa(s[0]['lowerarm_'+e].T@s[0]['hand_'+e],u[0]['lowerarm_'+e].T@u[0]['hand_'+e]) for s,u in zip(S,S[1:]) for e in 'lr')
    e_=max(aa(s[0]['spine_03'].T@s[0]['upperarm_'+e],u[0]['spine_03'].T@u[0]['upperarm_'+e]) for s,u in zip(S,S[1:]) for e in 'lr');hip=np.r_[0,[aa(s[0]['pelvis'],u[0]['pelvis']) for s,u in zip(S,S[1:])]];r=c['rel'];w=slice(max(r-5,0),r+3) if r<90 else slice(8,16)
    msg=f"{k:6s} hand top speed frame {int(np.argmax(v('hand_r')[w]))+w.start}, hips {int(np.argmax(hip[w]))+w.start}, release {r if r<90 else '-'} | head off target at most {max(look):.0f} deg | upper arm turn {e_:.0f}, hand on wrist {hw:.0f} a frame | lowest {X[:,:,2].min():.1f} | limits {sorted(set((x[0],x[1]) for x in HIT),key=str)[:4]}"
    return k,X,np.array([s[1]['pelvis'] for s in S])+mv,np.array([s[1]['middle_01_r'] for s in S])+mv,np.array(pr),msg
def dead(b,s=136/72):       # Deadlock: distance 150, height 63, side 25, view 90 across a 16:9 screen, scaled to this kid. Hero sits left of the middle.
    c=np.array([b[0]-25*s,b[1]+150*s,63*s]);return [*c,c[0],c[1]-100,c[2]-6,58.7]
if __name__=='__main__':
    import sys,json;CLS=clips();pick=sys.argv[1:] or list(CLS)
    with X_(4) as x:R=list(x.map(job3,[(k,CLS[k]) for k in pick]))
    Xs,pose,C,PV,meta,n0=[],[],[],[],[],0
    for k,X,B,H_,pr,msg in R:
        print(msg);n=len(X);meta.append((k,n,CLS[k]['name']));b0=B[0].copy()
        for i in range(n):
            b=B[max(i-5,0):i+6].mean(0) if CLS[k].get('run') or k=='slide' else np.array([b0[0],b0[1],0]);m=B[max(i-2,0):i+3].mean(0);hm=H_[max(i-2,0):i+3].mean(0)
            pose+=[n0+i]*3;C+=[dead(b),cam(-38,4,360,(m[0],m[1]-6,62 if 'air' not in CLS[k] else 62+max(B[i][2]-72,0)*.9),28),([hm[0]-52,hm[1]+62,hm[2]+34,*hm,30] if CLS[k]['kind'] or k in('duel','round') else cam(-90,3,360,(m[0],m[1]-6,62 if 'air' not in CLS[k] else 62+max(B[i][2]-72,0)*.9),28))]
        n0+=n;Xs.append(X);PV.append(pr)
    m=max(map(len,PF));np.savez('a3.npz',X=np.concatenate(Xs),pose=np.array(pose),cam=np.array(C),PV=np.concatenate(PV),PF=np.array([f+[-1]*(m-len(f)) for f in PF]),PC=np.array(PC));json.dump(meta,open('a3.json','w'))
