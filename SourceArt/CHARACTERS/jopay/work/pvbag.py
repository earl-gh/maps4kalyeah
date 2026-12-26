import sys;from pva import *
Z=np.load('hairq.npz');P['hair']=(Z['V'],Z['Q']);Bg=pickle.load(open('bag.pkl','rb'));P['bag']=(Bg['V'],Bg['F']);A,B,C=pack(P);C=C.copy();c=dict(body=(196,192,236),tuft=(206,202,242),mouth=(225,75,80),ear=(206,200,238),horn=(78,70,66),foot=(80,165,185),tooth=(250,240,215),eye=(20,20,24),tongue=(245,120,115));C[-len(Bg['V']):]=[c[x] for x in Bg['part']]
def go(j):a,cen,K,w,h=j;return raster(A,tri(B),C,a,cen,K,w,h)
if __name__=='__main__':
    J=[(a,(12,-6,79),12,560,560) for a in(0,30,75,-20,130,180)]+[(a,(0,0,86),5.4,560,960) for a in()]
    with Pool(4) as p:sheet(p.map(go,J),'t/bag1.png',3)
