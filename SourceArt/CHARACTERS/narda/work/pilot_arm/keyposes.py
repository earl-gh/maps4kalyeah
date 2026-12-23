# pose sketches on a plain mannequin with Narda's real skeleton: now against a stronger key pose. Not clips, only single poses.
from used2 import *
from rig import leg,spine,eul,rot,SPINE,FOOT
from PIL import Image,ImageDraw,ImageFont
U=1/130.
def P0(cl,i):return Pose(z['Q_'+cl][i],z['L_'+cl][i])
def arm(p,q,d,reach=.98,pole=None):
    """hand goes along d (her side of the body counts as +x), the collarbone gives a third of the lift"""
    s=1 if q=='l' else -1;d=np.array([d[0]*s,d[1],d[2]],float);d/=np.linalg.norm(d);B=p.R('spine_05')@REST[IX['spine_05']][:3,:3].T;lift=np.degrees(np.arcsin(np.clip((B.T@d)[2],-1,1)));up=np.clip((lift+20)*.22,0,24)
    p.turn('clavicle_'+q,B@rot((0,1,0),-s*up)@B.T);a=p.pos('upperarm_'+q);l=np.linalg.norm(p.pos('lowerarm_'+q)-a)+np.linalg.norm(p.pos('hand_'+q)-p.pos('lowerarm_'+q));pl=np.array([.3*s,.6,-.7]) if pole is None else np.array([pole[0]*s,pole[1],pole[2]]);p.limb('upperarm_'+q,'lowerarm_'+q,'hand_'+q,a+d*l*reach,pl)
    p.setR('hand_'+q,swing(REST[IX['hand_'+q]][:3,3]-REST[IX['lowerarm_'+q]][:3,3],p.pos('hand_'+q)-p.pos('lowerarm_'+q))@REST[IX['hand_'+q]][:3,:3])
def make(hip,hips,back,head,fl,fr,al,ar):
    """hip: offset cm (left, forward, up). hips and back: lean, tip, turn. feet: (left, forward, height, heel lift, turn)."""
    p=Pose();h=p.pos('pelvis');R0=p.R('pelvis');p.setpos('pelvis',h+np.array([hip[0],-hip[1],hip[2]])*U);p.setR('pelvis',eul(*hips)@R0)
    spine(p,eul(*back));p.setR('head',eul(*head)@REST[IX['head']][:3,:3]);p.setR('neck_01',eul(*(np.array(head)*.6+np.array(back)*.3))@REST[IX['neck_01']][:3,:3]);p.setR('head',eul(*head)@REST[IX['head']][:3,:3]);b0=REST[IX['ball_l']][2,3]
    for q,f in(('l',fl),('r',fr)):leg(p,q,np.array([f[0]*U,-f[1]*U,b0+f[2]*U]),f[3],f[4])
    arm(p,'l',*al);arm(p,'r',*ar);return p
MOVES=[('HOPSCOTCH BLINK  toss',('Piko_Throw',3),('Piko_Throw',9),
  make((-2,-8,-9),(6,-4,-38),(4,-10,-34),(4,0,0),(9,20,0,0,5),(-9,-26,0,38,-40),((.25,-1,.35),.995),((.8,.8,-.25),.995)),
  make((3,14,-13),(20,4,24),(18,6,28),(-4,0,0),(8,34,0,0,0),(-10,-40,0,52,-10),((.9,.75,.2),.995),((.45,-1,.62),.995))),
 ('BLINDMAN\'S FLICK  right',('PitikBulag_FlickR',3),('PitikBulag_FlickR',9),
  make((5,-3,-12),(8,6,30),(10,10,34),(4,0,8),(17,6,0,0,30),(-14,-8,0,25,10),((1,.6,.1),.99),((-.55,-.62,.3),.62,(.6,-.2,-.6))),
  make((-9,3,-15),(5,-12,-28),(2,-20,-38),(2,-4,-42),(19,-6,0,30,10),(-26,8,0,0,-55),((.5,-.3,-.75),.62,(.8,.6,0)),((1,-.3,.35),.998))),
 ('ROCK PAPER DUEL  call',('Ult_BatoPik_CastWave',3),('Ult_BatoPik_CastWave',9),
  make((-8,-14,-4),(-14,10,-40),(-24,6,-40),(10,0,0),(16,24,22,10,10),(-9,-8,0,0,-50),((.35,-.9,-.1),.995),((.45,.5,1),.995)),
  make((4,18,-24),(22,-6,30),(22,-12,34),(-8,0,0),(14,42,0,0,5),(-16,-40,0,50,-20),((.9,.8,.25),.995),((.62,-.95,.10),.995)))]
R3={'body':((.70,.72,.78),),'l':((.36,.62,.92),),'r':((.98,.60,.22),)}
def caps(p):
    g=p.pos;C=[];a=lambda x,y,r1,r2,c:C.append((x,y,r1*U,r2*U,c));B,L,R=(.74,.75,.80),(.38,.62,.92),(1.,.58,.18)
    up=p.R('head')@REST[IX['head']][:3,:3].T@np.array([0,0,1.]);fw=p.R('head')@REST[IX['head']][:3,:3].T@np.array([0,-1.,0]);h=g('head')
    a(h+up*7*U,h+up*11*U,9.2,9.6,B);a(h+up*8*U+fw*9*U,h+up*8*U+fw*10*U,1.6,1.2,(.25,.25,.3));a(g('neck_01'),h,3.6,3.6,B);a(g('pelvis'),g('spine_03'),8.2,7.6,B);a(g('spine_03'),g('spine_05'),7.8,8,B);a(g('upperarm_l'),g('upperarm_r'),4.2,4.2,B);a(g('thigh_l'),g('thigh_r'),7,7,B)
    for q,c in(('l',L),('r',R)):
        a(g('upperarm_'+q),g('lowerarm_'+q),3.8,3.3,c);a(g('lowerarm_'+q),g('hand_'+q),3.3,2.4,c);d=g('middle_01_'+q)-g('hand_'+q);a(g('hand_'+q),g('hand_'+q)+d*1.5,2.6,2.6,c);k=tuple(np.array(B)*.86) if q=='l' else tuple(np.array(B)*.95);a(g('thigh_'+q),g('calf_'+q),6.4,4.6,k);a(g('calf_'+q),g('foot_'+q),4.4,3,k);a(g('foot_'+q),g('ball_'+q),3,2.6,k)
    return C
def shot(job):
    p,cam,w,h=job;C=caps(p);eye=np.array(cam,float);at=np.array([0,-.05,.44]);f=at-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f);k=np.tan(np.radians(11.5));y,x=np.mgrid[0:h,0:w];d=f+((x+.5)/w*2-1)[...,None]*k*w/h*r+(1-(y+.5)/h*2)[...,None]*k*u;d=(d/np.linalg.norm(d,axis=2,keepdims=True)).reshape(-1,3)
    A=np.array([c[0] for c in C]);BA=np.array([c[1] for c in C])-A;r1=np.array([c[2] for c in C]);r2=np.array([c[3] for c in C]);bb=(BA**2).sum(1)+1e-9;col=np.array([c[4] for c in C])
    def sd(X):
        v=X[:,None]-A;t=np.clip((v*BA).sum(2)/bb,0,1);return np.linalg.norm(v-t[...,None]*BA,axis=2)-(r1+(r2-r1)*t)
    N=len(d);t=np.full(N,np.linalg.norm(eye-at)-1.0);on=np.ones(N,bool);hit=np.zeros(N,bool)
    for _ in range(48):
        i=np.where(on)[0]
        if not len(i):break
        s=sd(eye+d[i]*t[i,None]).min(1);t[i]+=s;hit[i[s<.0012]]=True;on[i[(s<.0012)|(t[i]>6)]]=False
    img=np.tile([.93,.94,.95],(N,1));g=np.where(d[:,2]<-1e-3,-eye[2]/np.minimum(d[:,2],-1e-3),9);fl=(~hit)&(g<7);X=eye+d*g[:,None]
    grid=((np.abs((X[:,0]*130/25)%1-.5)>.47)|(np.abs((X[:,1]*130/25)%1-.5)>.47));base=np.where(grid[:,None],.80,.87)*np.ones(3);i=np.where(fl)[0];s=sd(X[i]).min(1);img[i]=base[i]*(1-.45*np.exp(-np.maximum(s,0)/.05))[:,None]
    i=np.where(hit)[0];X=eye+d[i]*t[i,None];D_=sd(X);j=D_.argmin(1);e=1e-3;n=np.stack([sd(X+np.eye(3)[a]*e).min(1)-D_.min(1) for a in range(3)],1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;l=np.array([.4,.3,1.])+(-f)*.6;l/=np.linalg.norm(l);sh=.45+.6*np.clip(n@l,0,1);sh*=np.where(-(n*d[i]).sum(1)<.28,.45,1);img[i]=col[j]*sh[:,None];return img.reshape(h,w,3).clip(0,1)
def check(p):
    r=[]
    for q in'lr':
        sh=p.pos('foot_'+q)-p.pos('calf_'+q);r+=[ang(p.pos('lowerarm_'+q)-p.pos('upperarm_'+q),p.pos('hand_'+q)-p.pos('lowerarm_'+q)),ang(p.pos('calf_'+q)-p.pos('thigh_'+q),sh),ang(sh,p.pos('ball_'+q)-p.pos('foot_'+q))*-1+56.7]
    return -0.+np.array(r).round()
if __name__=='__main__':
    BK,EN=(.75,3.1,1.35),(-1.55,-2.9,.85);w,h=300,330;J=[];rows=[]
    for nm,a,b,k1,k2 in MOVES:
        for tag,(x,y) in(('NOW',(P0(*a),P0(*b))),('IDEA',(k1,k2))):rows.append((nm,tag));J+=[(x,BK,w,h),(x,EN,w,h),(y,BK,w,h),(y,EN,w,h)]
        print(nm,'elbow l, knee l, ankle up l, then right:',check(k1),check(k2),'hips to feet reach',[round(float(np.linalg.norm(k.pos('foot_'+q)-REST[IX['foot_'+q]][:3,3])*130)) for k in(k1,k2) for q in'lr'])
    with X(4) as e:I=list(e.map(shot,J))
    F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);H=44;im=Image.new('RGB',(4*w+15,len(rows)*(h+4)+3*H+34),'white');d=ImageDraw.Draw(im);y=0
    for i,t in enumerate(('wind up, your camera','wind up, enemy sees','hit, your camera','hit, enemy sees')):d.text((i*(w+5)+8,8),t,fill=(70,70,70),font=F(18))
    y=34
    for r,(nm,tag) in enumerate(rows):
        if tag=='NOW':d.text((8,y+10),nm,fill=(20,20,20),font=F(23));y+=H
        for c in range(4):im.paste(Image.fromarray((I[4*r+c]*255).astype('uint8')),(c*(w+5),y))
        d.rectangle((6,y+6,6+(70 if tag=='NOW' else 76),y+34),fill=(120,120,120) if tag=='NOW' else (200,80,0));d.text((13,y+9),tag,fill='white',font=F(20));y+=h+4
    im.save('keyposes.png')
