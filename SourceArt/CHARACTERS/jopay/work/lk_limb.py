from fit import *
from like import gate
D=body();tr=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
from stick import stick      # leg_stick
L=list(D['leg']);L[0]=stick(L[0],L[1],OV,OT[COMP==1],sm((57-L[0][:,2])/3)*sm((L[0][:,2]-9)/2),rounds=6);D['leg']=tuple(L)
gate('leg',D['leg'][0],tr(D['leg'][1]),OV,OT[np.isin(COMP,[1])],lambda p:(p[:,2]<57)&(p[:,2]>7))
gate('foot',D['leg'][0],tr(D['leg'][1]),OV,OT[np.isin(COMP,[1,9])],lambda p:(p[:,2]<9)&(p[:,2]>3))
for q,s in(('l',1),('r',-1)):
    a=D['arm_'+q];T=OT[np.isin(COMP,[0])];gate('arm_'+q,a[0],tr(a[1]),OV,T,lambda p:(p[:,2]>84)&(p[:,2]<100));gate('hand_'+q,a[0],tr(a[1]),OV,T,lambda p:p[:,2]<82);gate('sole_'+q,D['sole_'+q][0],tr(D['sole_'+q][1]),OV,OT[COMP==9])
    print(q,'z of arm',a[0][:,2].min().round(1),a[0][:,2].max().round(1),'old tip',OV[OT[(COMP==0)&(OV[OT].mean(1)[:,0]*s>30)]][...,2].min().round(1))
print({k:H[k].round(1).tolist() for k in('upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','ball_l')})
from PIL import Image,ImageDraw
I=Image.new('RGB',(1900,900),(235,235,235));d=ImageDraw.Draw(I)
for V,T,cs in[(OV,OT[np.isin(COMP,[0,1,9])],(225,120,120))]+[(D[k][0],tr(D[k][1]),(60,90,200)) for k in('leg','arm_l','arm_r','sole_l','sole_r')]:
    f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for ox,ax,z0 in((480,0,0),(1250,1,0)):
        for t in T:
            p=V[t]
            if p[:,2].mean()>125 or (ax==1 and p[:,0].mean()<0 or p[:,0].mean()<0):continue
            d.polygon([(ox+q[ax]*7.6,890-q[2]*7.6) for q in p],outline=cs)
I.save('t/limb.png')
