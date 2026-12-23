# designed anime key poses. Every one follows the checklist in ANIME_MOTION_STUDY.md: one line through the body, twist of hips against chest, uneven weight, open shape, head that acts
from kin import *
# fingers: index, middle, ring, pinky, thumb, spread
OPEN=(.05,.1,.15,.2,.1,1.0);CLAW=(.35,.35,.4,.45,.35,1.1);FIST=(1,1,1,1,1,0);PAPER=(0,0,0,0,.05,.5);SCIS=(.02,.02,1,1,.95,1.7);POINT=(0,.95,1,1,.3,0);TWO=(0,0,1,1,.9,0);FLICK0=(.75,.35,.3,.2,.75,.4);STONE=(.55,.6,.85,.9,.7,0);SOFT=(.25,.35,.45,.5,.2,.3)
# legs: (ball left, forward, height, heel lift, foot turn, knee turn)
IDLE=dict(pel=(3.5,0,-3),hip=(-3,-7,-16),back=(6,9,8),look=(5,-6,10),arm_l=((.75,-.35,-.75),(.6,-1,.2),98,-10,30,FIST),arm_r=((-.42,.12,-1),(-.6,-1,0),22,25,12,SOFT),sh_l=6,leg_l=(8,-2,0,0,14,10),leg_r=(-15,9,0,8,-34,-26))
READY=dict(pel=(0,-3,-13),hip=(18,4,-20),back=(14,-6,-10),look=(2,0,4),arm_l=((.55,.75,-.45),(1,-.2,-.6),62,10,-20,CLAW),arm_r=((-.7,-.35,-.65),(-.6,-1,.1),70,10,10,STONE),leg_l=(13,17,0,0,8,16),leg_r=(-17,-13,0,20,-42,-34))
# HOPSCOTCH BLINK toss: coil on the back leg, whip, finish as a one-legged piko crane
T1=dict(pel=(-9,-13,-15),hip=(12,-12,-38),back=(16,-16,-37),look=(6,6,2),arm_l=((.30,1,.28),(1,.1,-.6),14,20,-45,POINT),arm_r=((-.55,-1,-.05),(-.4,.2,-1),34,-60,-40,STONE),sh_l=10,leg_l=(9,17,0,14,4,2),leg_r=(-15,-13,0,14,-58,-46))
T2=dict(pel=(4,20,-21),hip=(20,8,28),back=(20,10,37),look=(-4,-6,2),arm_l=((.8,-.85,.20),(.2,.1,-1),26,0,35,CLAW),arm_r=((-.05,1,.10),(-.7,0,-1),10,-70,-30,OPEN),sh_r=12,leg_l=(12,42,0,0,2,8),leg_r=(-14,-22,0,52,-22,-8))
T3=dict(pel=(7,20,-2),hip=(10,10,14),back=(-20,-14,10),look=(-6,-14,-4),arm_l=((1,-.45,.30),(.2,-.3,-1),32,30,40,OPEN),arm_r=((-.42,.30,1),(-1,.3,0),30,-20,-45,TWO),sh_r=18,leg_l=(6.5,21,0,0,6,8),leg_r=(-7,-9,30,62,-14,-24))
# BLINDMAN'S FLICK: hide behind the hand at the glasses, whip open to the side, finish low with the off hand at the face
F1=dict(pel=(7,-4,-16),hip=(14,12,34),back=(24,12,34),look=(16,14,26),arm_l=((.25,.85,-.55),(1,-.2,-.5),96,-40,20,CLAW),arm_r=((.35,.9,.02),(-1,.3,-.35),128,25,-10,FLICK0),sh_r=14,leg_l=(16,2,0,8,40,34),leg_r=(-6,12,0,32,2,-4))
F2=dict(pel=(-13,3,-23),hip=(8,-14,-30),back=(-4,-22,-35),look=(2,-10,-42),arm_l=((.95,-.25,.35),(.3,-.8,-.7),30,10,40,CLAW),arm_r=((-1,.28,.26),(0,-.4,-1),6,40,-35,OPEN),sh_r=12,leg_l=(28,-4,0,16,16,20),leg_r=(-30,6,0,12,-54,-46))
F3=dict(pel=(-11,1,-26),hip=(12,-8,-24),back=(14,-14,-20),look=(14,-16,-28),arm_l=((.35,.80,.12),(1,.2,-.6),134,15,10,TWO),arm_r=((-1,.12,-.05),(-.2,-.6,-1),12,60,-55,PAPER),sh_l=14,leg_l=(33,0,0,0,30,34),leg_r=(-24,6,0,18,-46,-40))
# ROCK PAPER DUEL: fist charged in the palm at the hip, fist to the sky, slam, then the held stare
D1=dict(pel=(-7,-8,-19),hip=(20,-10,-36),back=(24,-10,-36),look=(10,10,0),arm_l=((-.12,.55,-.95),(1,.1,-.2),72,50,30,CLAW),arm_r=((-.62,-.85,-.55),(-.5,-.8,.3),96,30,0,FIST),leg_l=(17,17,0,0,14,24),leg_r=(-19,-14,0,18,-60,-50))
D2=dict(pel=(-1,-3,1),hip=(-12,8,-20),back=(-22,14,-26),look=(-8,8,6),arm_l=((.55,.95,.05),(1,0,-.5),20,50,-45,PAPER),arm_r=((-.38,-.15,1),(-1,-.2,.1),48,10,-15,FIST),sh_r=20,leg_l=(10,25,26,34,2,6),leg_r=(-7,-4,0,12,-34,-24))
D3=dict(pel=(3,22,-27),hip=(22,-4,26),back=(26,-4,36),look=(-10,4,-2),arm_l=((.85,-.75,.40),(.2,.1,-1),40,10,40,CLAW),arm_r=((-.10,1,-.02),(-1,0,-.3),6,78,0,FIST),sh_r=12,leg_l=(18,41,0,0,14,20),leg_r=(-18,-20,0,46,-34,-20))
D4=dict(pel=(3,17,-25),hip=(8,-6,22),back=(-6,-10,30),look=(14,-14,4),arm_l=((.70,-.55,.75),(.6,-.5,-.6),66,-20,-50,PAPER),arm_r=((-.20,1,.10),(-1,0,-.5),22,70,-12,FIST),sh_l=14,leg_l=(20,39,0,0,24,30),leg_r=(-20,-17,0,26,-50,-40))
# the three throws of the duel, each a different body shape
ROCK=dict(pel=(0,9,-29),hip=(24,0,14),back=(30,0,24),look=(4,0,0),arm_l=((.62,.35,-.8),(1,-.6,0),100,20,0,FIST),arm_r=((-.35,.95,-.30),(-1,0,-.2),46,60,0,FIST),leg_l=(20,16,0,16,24,30),leg_r=(-20,-10,0,38,-34,-30))
PAPR=dict(pel=(2,10,-9),hip=(-8,-8,-18),back=(-20,-14,-30),look=(-4,-10,-8),arm_l=((.62,.95,.42),(1,0,-.7),8,-60,-50,PAPER),arm_r=((-.95,-.55,.42),(-.2,0,-1),16,-40,-45,OPEN),sh_l=12,leg_l=(13,27,0,0,6,12),leg_r=(-15,-13,0,34,-38,-24))
SCIZ=dict(pel=(-10,7,-15),hip=(6,-16,-8),back=(2,-24,12),look=(4,8,-6),arm_l=((.75,.1,-.55),(1,-.8,.2),104,10,25,FIST),arm_r=((-.42,1,.42),(-1,0,-.6),20,-10,-25,SCIS),sh_r=16,leg_l=(24,3,0,10,20,18),leg_r=(-15,14,0,12,-30,-30))
ALL=dict(idle=IDLE,ready=READY,toss1=T1,toss2=T2,toss3=T3,flick1=F1,flick2=F2,flick3=F3,duel1=D1,duel2=D2,duel3=D3,duel4=D4,rock=ROCK,paper=PAPR,scissors=SCIZ)
MASS=dict(pelvis=.14,spine_01=.10,spine_02=.10,spine_03=.17,head=.09,upperarm_l=.028,upperarm_r=.028,lowerarm_l=.017,lowerarm_r=.017,hand_l=.008,hand_r=.008,thigh_l=.105,thigh_r=.105,calf_l=.045,calf_r=.045,foot_l=.015,foot_r=.015)
NX=dict(upperarm='lowerarm',lowerarm='hand',thigh='calf',calf='foot',foot='ball')
def com(P):
    c=0;m=0
    for b,w in MASS.items():
        k=b.split('_')[0];e=P[NX[k]+b[-2:]] if k in NX else P[b]+(np.array([0,0,8.]) if k=='head' else 0);c=c+w*(P[b]+e)/2;m+=w
    return c/m
def cam(az,el,dist,at=(0,-8,62),fov=26):
    a,e=np.radians(az),np.radians(el);return [at[0]+np.sin(a)*np.cos(e)*dist,at[1]-np.cos(a)*np.cos(e)*dist,at[2]+np.sin(e)*dist,*at,fov]
if __name__=='__main__':
    X=[];C=[];pose=[]
    for i,(n,p) in enumerate(ALL.items()):
        HIT.clear();r=solve(controls(p));Y=skin(*r);X.append(Y);c=com(r[1]);l,g=r[1]['ball_l'],r[1]['ball_r'];s=g-l;t=np.clip((c-l)[:2]@s[:2]/(s[:2]@s[:2]),0,1);print(f'{n:9s} weight on right foot {t:.2f}, off the foot line {np.linalg.norm((c-l-t*s)[:2]):.0f} cm, lowest {Y[:,2].min():.1f}',HIT)
        for a in((-32,-3,205,(0,-14,60),46),(-160,9,400)):pose.append(i);C.append(cam(*a))
    np.savez('cp.npz',X=np.array(X),pose=np.array(pose),cam=np.array(C))
