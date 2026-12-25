from pvw import *
import json,sys
N=json.load(open('../nrd/narda.json'));h=np.array(N['H'][N['names'].index('hand_l')]);z=np.load('armh.npz',allow_pickle=True);l=np.load('handlo.npz')
ims=[draw(z['Vl'],z['Fl'],a,h+[3,-2,-5],22) for a in(90,0,270)]+[draw(l['Vl'],l['Fl'],a,h+[3,-2,-5],22) for a in(90,0,270)]+[draw(z['Vl'],z['Fl'],a,[27,0,90],40) for a in(0,45,90,135,180,270)]
sheet(ims,6,'a.png')
