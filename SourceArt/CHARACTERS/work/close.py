import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
import stress
from stress import *
J=[('C12_Domeng','neck_twist','head',30,.75),('C06_Paeng','armup','upperarm_l',10,.7),('C02_Jumong','armup','upperarm_l',10,.7),('C07_Kikay','armup','upperarm_l',10,.7),('C12_Domeng','armup','upperarm_l',10,.7),('C05_Oriang','armup','upperarm_l',10,.7),
('C12_Domeng','neck_twist','hand_l',10,.6),('C06_Paeng','neck_twist','hand_l',10,.6),('C01_Narda','neck_twist','hand_l',10,.6),('C09_Manoy','squat','calf_l',60,.8),('C04_Jopay','armup','upperarm_l',10,.7),('C11_Pamela','armup','upperarm_l',10,.7)]
P=[];last=None
for h,p,b,az,d in sorted(J):
    if h!=last:
        a,m=load(h,tex=None);co=studio(400,400);last=h
        if m.data.materials[0].node_tree and not any(n.type=='TEX_IMAGE' for n in m.data.materials[0].node_tree.nodes):pass
    reset(a);POS[p](a);t=a.matrix_world@a.pose.bones[b].head
    if b.startswith('hand'):t=(t+a.matrix_world@a.pose.bones['lowerarm_l'].head)/2
    r=math.radians(az);cam(co,t+Vector((math.sin(r),-math.cos(r),.1))*d*1.6,t,24);f=f'{R}/out/_c_{h}_{p}_{b}.png';shot(f)
