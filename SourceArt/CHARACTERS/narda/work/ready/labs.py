# point lists the checks read: skirt, its border, legs, left and right arm
import numpy as np,json,collections
Wd='../';C=np.load(Wd+'clips0.npz');lab=np.load(Wd+'weights.npz')['lab'];T=C['tri'];co=C['co'];f=lambda c:[int(i) for i in np.where(c)[0]]
t=T[lab[T[:,0]]==4];e=collections.Counter(tuple(sorted((a,b))) for f_ in t for a,b in((f_[0],f_[1]),(f_[1],f_[2]),(f_[2],f_[0])));b=sorted({int(v) for k,c in e.items() if c==1 for v in k})
json.dump(dict(cloth=f(lab==4),border=b,legs=f(np.isin(lab,[1,2,3,13,14]))),open('lab.json','w'))
json.dump(dict(ar=f(lab==0),al=f(lab==15),ll=f((lab==2)&(co[:,0]>0)),lr=f((lab==2)&(co[:,0]<0))),open('lab2.json','w'))
