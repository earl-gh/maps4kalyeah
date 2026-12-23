from girth import *
def flex(p,bone,child,toward,deg):
    '''bend a bone round the sideways axis so that its child end moves toward the given direction'''
    best=None
    for s_ in(1,-1):
        q=p.copy();q.turn(bone,rot((1,0,0),s_*deg));v=(q.pos(child)-p.pos(child))@np.array(toward,float)
        if best is None or v>best[0]:best=(v,q)
    return best[1]
S_=lambda *l:AT[np.isin(lab[AT[:,0]],l)]
TS=np.array([.1,.2,.35,.5,.65,.8,.9]);oldA,newA=tris(FO),tris(FN)
CASES=[]
for d in(100,130):
    for nm,Tt,w in(('old',oldA,W),('new',newA,QH)):
        CASES+=[(f'upper arm, elbow {d}, {nm}',Tt,w,elbow(Pose(),d),'upperarm_r','lowerarm_r'),(f'forearm, elbow {d}, {nm}',Tt,w,elbow(Pose(),d),'lowerarm_r','hand_r')]
CASES+=[('forearm, hand turned 80, new',newA,QH,twist(Pose(),80),'lowerarm_r','hand_r')]
L2=S_(2)
for d in(60,90,130):
    p=flex(Pose(),'calf_r','foot_r',(0,1,0),d);CASES+=[(f'thigh, knee {d}',L2,W,p,'thigh_r','calf_r'),(f'calf, knee {d}',L2,W,p,'calf_r','foot_r')]
for d in(60,90,110):CASES.append((f'thigh, hip {d}',L2,W,flex(Pose(),'thigh_r','calf_r',(0,-1,0),d),'thigh_r','calf_r'))
for d,t in((25,(0,0,1)),(45,(0,0,-1))):CASES.append((f'calf, ankle {d} {"up" if t[2]>0 else "down"}',L2,W,flex(Pose(),'foot_r','ball_r',t,d),'calf_r','foot_r'))
for nm,ax,d in(('forward 40',(1,0,0),40),('side 35',(0,1,0),35),('turn 60',(0,0,1),60)):
    p=Pose()
    for b,k in(('neck_01',.3),('neck_02',.3),('head',.4)):p.turn(b,rot(ax,d*k))
    CASES.append((f'neck, {nm}',S_(8),W,p,'neck_01','head'))
def one(c):n,T,w,p,a,b=c;return n,along(V,T,w,Pose(),a,b,TS),along(V,T,w,p,a,b,TS)
if __name__=='__main__':
    with X(4) as x:R=list(x.map(one,CASES))
    print('girth cm straight, then percent kept when bent, at',TS,'of the bone')
    for n,a,b in R:print(f'{n:32s}',a.round(1),'->',(b/a*100).round())
