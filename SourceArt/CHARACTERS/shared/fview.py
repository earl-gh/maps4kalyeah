import json,numpy as np
from PIL import Image
for h in('nrd','jum'):
    d=json.load(open(f'bp/t/fd_{h}.json'));V=np.array(d['V']).reshape(-1,3);uv=np.array(d['uv']).reshape(-1,2);T=np.array(d['T']).reshape(-1,3);T=T[(T<len(V)).all(1)];e=d['eyes']['l'];g=d['grp'][0];print(h,len(V),len(uv),g)
    a=np.asarray(Image.open(h+'/site/a.png').convert('RGB'));H=a.shape[0];ez=e[2]
    # flat front picture of the brow zone, nearest surface, 40 px a cm
    X0,X1,Z0,Z1=-8,8,ez-7,ez+7;s=40;W,Hh=int((X1-X0)*s),int((Z1-Z0)*s);buf=np.full((Hh,W),1e9);im=np.zeros((Hh,W,3),np.uint8);dc=np.full((Hh,W),0.)
    c=V[T];k=(c[:,:,1].max(1)<-4)&(c[:,:,0].min(1)<X1)&(c[:,:,0].max(1)>X0)&(c[:,:,2].min(1)<Z1)&(c[:,:,2].max(1)>Z0)
    for flip in(0,):
      for t in np.where(k)[0]:
        p=V[T[t]];q=uv[T[t]];x=(p[:,0]-X0)*s;y=(Z1-p[:,2])*s;x0,x1,y0,y1=int(max(x.min(),0)),int(min(x.max()+1,W-1)),int(max(y.min(),0)),int(min(y.max()+1,Hh-1))
        if x1<x0 or y1<y0:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];D=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        if abs(D)<1e-9:continue
        b=((xx-x[0])*(y[2]-y[0])-(x[2]-x[0])*(yy-y[0]))/D;cc=((x[1]-x[0])*(yy-y[0])-(xx-x[0])*(y[1]-y[0]))/D;A=1-b-cc;m=(A>=-.001)&(b>=-.001)&(cc>=-.001)
        dd=A*p[0,1]+b*p[1,1]+cc*p[2,1];m&=dd<buf[yy,xx]
        u=(A*q[0,0]+b*q[1,0]+cc*q[2,0])%1;v=(A*q[0,1]+b*q[1,1]+cc*q[2,1])%1
        col=a[((1-v)*H).astype(int).clip(0,H-1),(u*H).astype(int).clip(0,H-1)]
        buf[yy[m],xx[m]]=dd[m];im[yy[m],xx[m]]=col[m]
    j=np.zeros(1)
    Image.fromarray(im).save(f'bp/t/fv_{h}.png');nr=(abs(V[:,0])<.4)&(V[:,1]<-6)&(abs(V[:,2]-ez)<5);o=np.argsort(V[nr][:,2]);print('mid line z above eye, y:',[(round(z-ez,1),round(y,1)) for _,y,z in V[nr][o][::3]][:30])
