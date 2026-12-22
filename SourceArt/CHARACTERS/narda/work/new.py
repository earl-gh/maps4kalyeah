# Clips the game needs and no hero had: plant (4 s), pull (7 s, moment at 3.5 s) and getting up. Plus the stronger Slingshot shot.
from act import *
def kneel():
    c=grounded(I());op=fing('Piko_Throw',14,'r');gr=slerp(op,fing('Piko_HoldLoop',0,'r'),.45)
    c.update(pel=np.array([.0,.075,.262]),pq=Eq(16,0,-6),cq=Eq(44,0,-6),hq=Eq(26,0,0),tl=foot(.105,-.115,.021,0,8),tr=foot(-.085,.235,.03,58,-6),
      hr=np.array([-.05,-.165,-.165]),fr=[.2,-.75,-.6],nr=[.55,-.35,-.75],er=[-.8,.55,.1],hl=np.array([.115,-.10,-.14]),fl=[-.1,-.8,-.55],nl=[-.6,.2,-.75],el=[.85,.5,.1],gr=gr);return c
def add(c,**k):
    d={}
    for n,v in k.items():
        if n in('pq','cq','hq'):d[n]=qmul(Eq(*v),c[n])
        else:d[n]=np.asarray(c[n],float)+np.asarray(v,float)
    return d
def plant(n=121):
    E=grounded(I());K=kneel();k=[(1,E),(7,dict(tr=foot(-.10,.10,.07,40,-6),tl=foot(.112,-.07,.035,4,6),pel=np.array([0,.02,.42]),cq=Eq(22,0,-4),hq=Eq(18,0,0))),(14,K),(18,add(K,hr=[0,0,-.022],cq=[4,0,0]))]
    t=24
    # three clear jobs: set it down, twist it in twice, then lean on it
    for i in range(4):
        s=1 if i%2 else -1;k+=[(t,{**add(K,hr=[-.025,.012,.006],cq=[1,0,-9],pel=[-.006,0,.004]),'nr':np.array([.95,-.1,-.3])}),(t+9,{**add(K,hr=[.03,-.022,-.006],cq=[4,0,8],pel=[.006,-.008,-.006]),'nr':np.array([-.05,-.6,-.8])}),(t+12,add(K,hr=[.03,-.022,-.004],cq=[4,0,8]))];t+=17
    k+=[(t+4,{**add(K,hr=[0,.02,.075],cq=[-14,0,-3],hq=[-8,0,0],pel=[0,.008,.03]),'nr':np.array(K['nr'])}),(t+9,add(K,hr=[0,0,-.028],cq=[9,0,0],pel=[0,-.02,-.014])),(t+13,add(K,hr=[0,0,-.02],cq=[7,0,0],pel=[0,-.018,-.01])),(t+19,add(K,hr=[0,0,-.03],cq=[10,0,0],pel=[0,-.022,-.015])),(n,add(K,hr=[0,0,-.012],cq=[3,0,0]))]
    return k
def rise(n=13):
    E=grounded(I());K=kneel();return [(1,{**K,**add(K,hr=[0,0,-.012],cq=[3,0,0])}),(6,dict(pel=np.array([0,.02,.42]),cq=Eq(20,0,0),hq=Eq(8,0,0),tr=foot(-.105,.10,.06,35,-6),hr=E['hr'])),(n-2,dict(tl=E['tl'],tr=E['tr'])),(n,E)]
def pull(n=211):
    E=grounded(I());K=kneel();G=dict(K);G.update(hl=np.array([.035,-.17,-.15]),fl=[-.35,-.8,-.45],nl=[-.75,.2,-.6],hr=np.array([-.045,-.17,-.16]),gr=fing('Piko_HoldLoop',0,'r'))
    k=[(1,E),(7,dict(tr=foot(-.10,.10,.07,40,-6),tl=foot(.112,-.07,.035,4,6),pel=np.array([0,.02,.42]),cq=Eq(22,0,-4),hq=Eq(18,0,0))),(14,G)]
    def tug(t,a,s):return [(t,add(G,cq=[4,0,5*s],pel=[0,-.012,-.006])),(t+4,add(G,cq=[-7*a,0,-7*s*a],pel=[.008*s,.02*a,.012*a],hr=[0,.012*a,.022*a],hl=[0,.012*a,.022*a],hq=[-5*a,0,0])),(t+8,add(G,cq=[-5*a,0,-5*s*a],pel=[.006*s,.016*a,.01*a],hr=[0,.01*a,.018*a],hl=[0,.01*a,.018*a]))]
    t=20;s=1
    for a in(.7,.85,1.,1.1,1.2,1.3):k+=tug(t,a,s);t+=14;s=-s
    # 3.5 seconds: it jumps half out, she rocks back, then takes a new grip
    k+=[(104,add(G,cq=[7,0,0],pel=[0,-.016,-.012])),(107,add(G,cq=[-26,0,0],pel=[0,.045,.055],hr=[0,.015,.075],hl=[0,.015,.075],hq=[-14,0,0])),(111,add(G,cq=[-20,0,0],pel=[0,.038,.045],hr=[0,.012,.06],hl=[0,.012,.06],hq=[-10,0,0])),(118,add(G,cq=[-6,0,0],pel=[0,.01,.02],hr=[-.03,.0,.02],hl=[.03,.0,.02]))]
    G2={**G,**add(G,cq=[-6,0,0],pel=[0,.01,.02],hr=[0,0,.03],hl=[0,0,.03])};G=G2;k+=[(123,G)]
    t=127
    for a in(1.,1.15,1.3,1.45,1.6):k+=tug(t,a,s);t+=14;s=-s
    k+=[(200,add(G,cq=[9,0,0],pel=[0,-.02,-.016])),(205,{**add(G,cq=[-38,0,0],pel=[0,.05,.13],hr=[0,-.03,.13],hl=[0,-.03,.13],hq=[-22,0,0])}),(n,add(G,cq=[-34,0,0],pel=[0,.045,.12],hr=[0,-.03,.14],hl=[0,-.03,.14],hq=[-16,0,0]))]
    return k
def kick(P,amt=1.):
    """Slingshot shot: the band hand snaps open past her ear and the fork hand jumps, both within two frames, then settle."""
    out=[];w=lambda f,pk,tail:0 if f<1 else (min(1,f/pk) if f<=pk else np.exp(-(f-pk)/tail))
    op=fing('Piko_Throw',14,'r')
    for f,p in enumerate(P):
        c=read(p);a=w(f,1,3.2)*amt;b=w(f,2,2.6)*amt;d=dict(c);d['hr']=c['hr']+np.array([-.02,.05,.012])*a;d['hl']=c['hl']+np.array([0,.018,.034])*b;d['fl']=np.array(c['fl'])+np.array([0,.1,.3])*b;d['cq']=qmul(Eq(-5.5*b,0,-4*a),c['cq']);d['hq']=qmul(Eq(-2*b,0,0),c['hq']);d['pel']=c['pel']+np.array([0,.01,-.004])*b;d['gr']=slerp(c['gr'],op,min(1,a*1.2))
        q=pose(d)
        r=p.copy()
        for nme in SPINE+['neck_01','neck_02','head']+ARM['l']+ARM['r']:r.Q[IX[nme]]=q.Q[IX[nme]]
        r.fk();out.append(r)
    return out
if __name__=='__main__':
    from pv import *
    rows=[]
    for K,n,fr in((plant(),121,[0,6,13,24,33,58,95,100,119]),(pull(),211,[0,13,24,60,103,106,117,160,204]),(rise(),13,[0,2,4,5,6,7,8,10,12])):
        P=twist(stand(K,n))
        for az in(60,0):rows.append([draw(P[i],az,w=200,h=220,z=.4,dist=2.2) for i in fr])
    P=twist(kick(clip('ShootRelease')));rows.append([draw(P[i],60,w=200,h=220) for i in(0,1,2,3,4,6,8,11,16)]);h=np.array([p.pos('hand_r') for p in P]);print(np.round(np.linalg.norm(np.diff(h,axis=0),axis=1)*39,1))
    sheet(rows,'new.jpg',['Plant','Plant','Pull','Pull','Rise','Rise','Shot'])
