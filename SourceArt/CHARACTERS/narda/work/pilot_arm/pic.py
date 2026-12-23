# small painter: polygons with their real edges, any pose, plain numpy
import numpy as np
from PIL import Image
def paint(V,F,col,cam_t,az,el,span,px=420,lines=True,lw=1):
    a,e=np.radians(az),np.radians(el);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);f=-d;r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);k=px/span
    q=V-cam_t;X=np.stack([(q@r)*k+px/2,px/2-(q@u)*k,q@f],1);Z=np.full((px,px),1e9);I=np.full((px,px),-1);SH=np.zeros((px,px));L=np.array([.3,-.45,.8]);L=L@np.eye(3);L/=np.linalg.norm(L);L2=(d+.35*u-.4*r);L2/=np.linalg.norm(L2)
    for i,p in enumerate(F):
        c=X[list(p)]
        if c[:,0].max()<0 or c[:,1].max()<0 or c[:,0].min()>px or c[:,1].min()>px:continue
        for j in range(1,len(p)-1):
            A,B,C=c[0],c[j],c[j+1];w=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
            if abs(w)<1e-9:continue
            x0,x1=int(max(0,min(A[0],B[0],C[0]))),int(min(px-1,max(A[0],B[0],C[0])+1));y0,y1=int(max(0,min(A[1],B[1],C[1]))),int(min(px-1,max(A[1],B[1],C[1])+1))
            if x1<x0 or y1<y0:continue
            yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
            b=((xx-A[0])*(C[1]-A[1])-(yy-A[1])*(C[0]-A[0]))/w;g=((B[0]-A[0])*(yy-A[1])-(B[1]-A[1])*(xx-A[0]))/w;m=(b>=-1e-6)&(g>=-1e-6)&(b+g<=1+1e-6)
            z=A[2]+b*(B[2]-A[2])+g*(C[2]-A[2]);s=Z[y0:y1+1,x0:x1+1];m&=z<s;s[m]=z[m];I[y0:y1+1,x0:x1+1][m]=i
            n=np.cross(V[p[j]]-V[p[0]],V[p[j+1]]-V[p[0]]);n/=np.linalg.norm(n)+1e-12;back=n@f>0;SH[y0:y1+1,x0:x1+1][m]=-1 if back else .5+.5*max(0,n@L2)
    im=np.full((px,px,3),.86);h=I>=0;im[h]=np.asarray(col)[I[h]]*np.where(SH[h]<0,.35,SH[h])[:,None]
    if lines:
        E={tuple(sorted((p[j],p[(j+1)%len(p)]))) for p in F for j in range(len(p))};E=np.array(list(E));A,B=X[E[:,0]],X[E[:,1]];n=np.maximum(2,(np.linalg.norm(A[:,:2]-B[:,:2],axis=1)*1.5).astype(int));n=np.minimum(n,2000);J=np.repeat(np.arange(len(E)),n);t=np.concatenate([np.linspace(0,1,k_) for k_ in n])[:,None];P=A[J]*(1-t)+B[J]*t;x,y=P[:,0].astype(int),P[:,1].astype(int);o=(x>=0)&(y>=0)&(x<px)&(y<px);x,y,z=x[o],y[o],P[o,2];o=z<Z[y,x]+span*.004;im[y[o],x[o]]=im[y[o],x[o]]*0+np.array([.05,.05,.1])
    return im
def sheet(rows,out,labels=None):
    from PIL import ImageDraw,ImageFont
    im=Image.fromarray((np.concatenate([np.concatenate(r,1) for r in rows])*255).clip(0,255).astype('uint8'))
    if labels:
        d=ImageDraw.Draw(im);h=rows[0][0].shape[0];ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',max(12,h//24))
        for i,rl in enumerate(labels):
            for j,l in enumerate(rl):d.text((j*h+6,i*h+4),l,fill=(150,0,0),font=ft)
    im.save(out)
