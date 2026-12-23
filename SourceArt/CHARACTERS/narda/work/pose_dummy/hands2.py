from cool import *
X=[];C=[];pose=[]
for i,cu in enumerate((OPEN,FIST,POINT,SCIS,(.55,.6,.85,.9,.7,0))):
    p=dict(READY);p['arm_r']=((-.1,1,.1),(-.6,0,-1),20,0,0,cu);p['arm_l']=((.6,1,.1),(.6,0,-1),20,80,0,cu);r=solve(controls(p));X.append(skin(*r));P=r[1]
    c=P['middle_01_r'];pose.append(i);C.append([c[0]-60,c[1]-25,c[2]+12,*c,18]);pose.append(i);C.append([c[0]+45,c[1]-35,c[2]+18,*c,20])
np.savez('hands.npz',X=np.array(X),pose=np.array(pose),cam=np.array(C))
