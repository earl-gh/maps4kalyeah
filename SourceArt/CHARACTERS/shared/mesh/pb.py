from pvt import *
import json
N=json.load(open('../nrd/narda.json'));H=np.array(N['H']);z=np.load('hand.npz');F=z['Fl'];V=z['Vl'];h=H[N['names'].index('hand_l')]
T=np.r_[F[:,[0,1,2]],F[:,[0,2,3]]];fl=np.tile([225,170,140.],(len(T),1))
fr=z['Fr'];Tr=np.r_[fr[:,[0,1,2]],fr[:,[0,2,3]]]
sheet([view(V,T,None,None,a,h+[3,-2,-5],20,flat=fl) for a in(90,40,10,-30,-60,-90)]+[view(V,T,None,None,a,[25,0,91],40,flat=fl) for a in(0,60,90,135,180)]+[view(z['Vr'],Tr,None,None,-90,h*[-1,1,1]+[-3,-2,-5],20,flat=fl)],6,'a.png')
