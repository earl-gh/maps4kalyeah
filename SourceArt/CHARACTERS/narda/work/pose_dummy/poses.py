from kin import *
# all values: (own left, forward, up). arm: direction, where the elbow points, elbow bend, palm (- up, + down, 0 thumb up), wrist (+ toward the palm), (finger curl, thumb curl, spread). leg: ball left, forward, height, heel lift, foot turn, knee turn
OPEN=(.18,.15,.5);FIST=(1,1,0);PINCH=(.55,.8,0);RELAX=(.35,.3,.1);POINT=(.05,.2,1)
STAND=dict(pel=(0,0,-1.5),hip=(2,0,-8),back=(2,0,4),look=(0,0,0),arm_l=((.62,.12,-1),(.4,-1,0),28,10,5,RELAX),arm_r=((-.62,.05,-1),(-.4,-1,0),30,10,5,RELAX),leg_l=(9.5,6,0,0,10,8),leg_r=(-11,-3,0,0,-22,-16))
TOSS_W=dict(pel=(-3,-7,-7),hip=(3,-4,-34),back=(2,-9,-36),look=(3,0,0),arm_l=((.1,1,.12),(1,0,-.7),12,0,-5,POINT),arm_r=((-.55,-.85,-.28),(-.3,.1,-1),22,-50,-15,(.6,.7,0)),leg_l=(9,14,3.5,10,0,2),leg_r=(-12,-9,0,0,-48,-30))
TOSS_H=dict(pel=(1,16,-15),hip=(16,3,22),back=(16,5,34),look=(-4,0,0),arm_l=((.75,-.8,-.05),(.2,.1,-1),22,20,10,OPEN),arm_r=((-.22,1,.62),(-.6,0,-1),14,-55,-20,OPEN),leg_l=(12,36,0,0,2,4),leg_r=(-11,-13,0,48,-26,-8))
FLICK_W=dict(pel=(4,-1,-9),hip=(8,5,24),back=(12,10,30),look=(5,3,6),arm_l=((.85,-.3,-.5),(.35,-1,-.4),34,25,10,OPEN),arm_r=((-.05,.85,-.05),(-1,.1,-.5),118,20,10,PINCH),leg_l=(13,2,0,0,24,24),leg_r=(-13,1,0,22,0,2))
FLICK_H=dict(pel=(-9,2,-11),hip=(5,-9,-22),back=(4,-15,-34),look=(1,-5,-30),arm_l=((.55,-.35,-.75),(.4,-1,0),62,20,10,(.7,.6,0)),arm_r=((-1,.35,.20),(0,-.4,-1),8,55,-10,POINT),leg_l=(14,-1,0,30,4,14),leg_r=(-30,5,0,0,-52,-48))
DUEL_W=dict(pel=(-5,-5,-2),hip=(-6,6,-26),back=(-15,9,-34),look=(3,0,0),arm_l=((.12,1,.12),(.9,0,-.7),12,40,-45,(0,.1,1)),arm_r=((-.5,-.15,1),(-1,-.3,.1),42,20,0,FIST),leg_l=(9,20,13,8,0,4),leg_r=(-10,-5,0,0,-34,-22))
DUEL_H=dict(pel=(1,19,-20),hip=(14,-2,20),back=(20,-6,32),look=(-7,0,0),arm_l=((.75,-.75,.12),(.2,.1,-1),24,30,0,OPEN),arm_r=((-.30,1,.02),(-1,0,-.35),10,72,0,FIST),leg_l=(14,41,0,0,8,8),leg_r=(-13,-13,0,50,-24,-8))
SK=dict(toss=(TOSS_W,TOSS_H),flick=(FLICK_W,FLICK_H),duel=(DUEL_W,DUEL_H))
def cam(az,el,dist,at=(0,-6,60),fov=26):
    a,e=np.radians(az),np.radians(el);return [at[0]+np.sin(a)*np.cos(e)*dist,at[1]-np.cos(a)*np.cos(e)*dist,at[2]+np.sin(e)*dist,*at,fov]
if __name__=='__main__':
    P=[STAND]+[p for k in SK for p in SK[k]];X=[]
    for i,p in enumerate(P):
        HIT.clear();X.append(skin(*solve(controls(p))));print(i,'limits touched:',HIT,'lowest cm',X[-1][:,2].min().round(1))
    pose=[];C=[]
    for i in range(7):
        for a in((-160,10,330),(-40,4,330)):pose.append(i);C.append(cam(*a))
    np.savez('poses.npz',X=np.array(X),pose=np.array(pose),cam=np.array(C))
