import re,numpy as np
s=open('headj.py').read();exec(s[:s.index("V,F,wi,ww,ids=part('head')")])
def m(n,q):
    if q.sum():print(n,int(q.sum()),np.median(px[q],0).astype(int),np.percentile(px[q],15,axis=0).astype(int),np.percentile(px[q],85,axis=0).astype(int))
x,y,z=c_.T;ax=abs(x);sk=(px[:,0]-px[:,2]>45)&(px[:,0]>120)
m('forehead',sk&(z>142.5)&(z<146)&(ax<2)&(y<-8));m('cheek',sk&(z>135)&(z<137.5)&(ax>5)&(ax<9)&(y<-6));m('chin',sk&(z>127)&(z<131)&(ax<4)&(y<-8));m('nose',sk&(z>135)&(z<138)&(ax<1.5)&(y<-14));m('neck',sk&(z>119)&(z<125)&(y<0))
m('arms',sk&(z>88)&(z<110)&(ax>20));m('hands',sk&(z<84)&(ax>25));m('shin',sk&(z>20)&(z<38));m('thigh',sk&(z>40)&(z<50));m('foot',sk&(z<8)&(z>3))
m('shirt',~sk&(z>68)&(z<84)&(ax<15)&(y<-8)&(px.max(1)<130));m('shorts',~sk&(z>55)&(z<62)&(y<-5));m('hem',~sk&(z>50)&(z<52.6));m('sole',(z<2));m('strap',(z<7)&(z>3.5)&(px[:,0]<100))
m('hair',(z>150)&(px.max(1)<90));m('nape',(z>126)&(z<136)&(y>4)&(px.max(1)<90));m('towel',(px.min(1)>200)&(z>95))
H_=np.load('head.npz');v=H_['V'];print('ears mine',v[np.abs(v[:,0]).argmax()],np.abs(v[:,0]).max());e=sk&(ax>12.5)&(z>130)&(z<146);print('ears old',OV[OT[e]].reshape(-1,3).min(0),OV[OT[e]].reshape(-1,3).max(0));e=(np.abs(v[:,0])>12.2);print(v[e].min(0),v[e].max(0))
