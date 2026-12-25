import numpy as np
from PIL import Image
Z=np.load('ras.npz');W=np.load('wr.npz')['W'];B=np.load('base.npz');nm=[str(x) for x in B['parts']];h=np.load('pt.npz')['hh'];V=Z['pos'];m=(Z['part']==nm.index('shirt'))&(V[:,2]<92)&(np.abs(V[:,0])<18);v=V[m];ph=np.arctan2(v[:,0],-(v[:,1]-.8));nr=Z['nr'][m];ou=(nr[:,0]*v[:,0]+nr[:,1]*(v[:,1]-.8))>0
o=[]
for val in((W[m,0]+h[m])*400+128,Z['t'][m]*37%200+30,nr[:,2]*127+128):
    im=np.zeros((230,1200));x=((ph+np.pi)/2/np.pi*1199).astype(int);y=((92-v[:,2])*14).clip(0,229).astype(int);im[y[ou],x[ou]]=val[ou];o.append(im)
Image.fromarray(np.concatenate(o).clip(0,255).astype(np.uint8)).save('unroll.png')
