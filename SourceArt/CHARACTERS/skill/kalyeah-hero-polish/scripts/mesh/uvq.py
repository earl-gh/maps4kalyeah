# numbers and a picture of the sheet: pieces, use, stretch, overlaps
import numpy as np
from PIL import Image,ImageDraw
l=np.load('lod0.npz');b=np.load('base.npz');nm=[str(x) for x in b['parts']];F,UV,V=l['F'],l['UV'],l['V'];q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];U=np.r_[UV[:,:3],UV[q][:,[0,2,3]]];TF=np.r_[np.arange(len(F)),np.where(q)[0]];FP=l['FP'][TF];pr=np.isin(FP,[nm.index(x) for x in('glasses','cord','stone','wrap')])
A=V[T[:,1]]-V[T[:,0]];B=V[T[:,2]]-V[T[:,0]];x=np.linalg.norm(A,axis=1);e=A/np.maximum(x,1e-9)[:,None];y1=(B*e).sum(1);y2=np.linalg.norm(B-e*y1[:,None],axis=1);a=U[:,1]-U[:,0];c=U[:,2]-U[:,0];J=np.stack([a/np.maximum(x,1e-9)[:,None],(c-a/np.maximum(x,1e-9)[:,None]*y1[:,None])/np.maximum(y2,1e-9)[:,None]],2);s=np.linalg.svd(J,compute_uv=False);ar=x*y2/2;r=s[:,0]/np.maximum(s[:,1],1e-9)
S=2048;cnt=np.zeros((S,S),np.uint8);own=np.full((S,S),-1);im=Image.new('RGB',(S,S),(255,255,255));d=ImageDraw.Draw(im);pal=[(190,205,240),(245,205,170),(250,220,190),(240,120,110),(170,140,105),(225,225,225),(150,120,90),(240,190,150),(230,180,140),(150,170,120),(150,170,120),(200,200,220),(190,150,90),(140,150,160),(150,110,70)]
for i in range(len(F)):
    p=[(u*S,(1-v)*S) for u,v in UV[i][:3+(F[i][3]>=0)]];d.polygon(p,fill=pal[l['FP'][i]],outline=(60,60,80))
im.save('uv.png')
P=len({int(x) for x,f in zip(l['PC'],l['FP']) if nm[f] not in('glasses','cord','stone','wrap')});sz=np.bincount(l['PC']);print('pieces',P,'and 3 boxes; pieces under 6 faces',sum(1 for x in set(l['PC'].tolist()) if sz[x]<6 and nm[l['FP'][x]] not in('glasses','cord','stone','wrap')))
def sg(a,b,c):return (a[...,0]-c[...,0])*(b[...,1]-c[...,1])-(b[...,0]-c[...,0])*(a[...,1]-c[...,1])
g=np.zeros((S,S),np.uint8);over=0
for t in np.where(~pr)[0]:
    p=U[t]*S;x0,y0=np.floor(p.min(0)).astype(int);x1,y1_=np.ceil(p.max(0)).astype(int);X,Y=np.meshgrid(np.arange(max(x0,0),min(x1,S)),np.arange(max(y0,0),min(y1_,S)));Q=np.stack([X+.5,Y+.5],-1);a_,b_,c_=sg(Q,p[0],p[1]),sg(Q,p[1],p[2]),sg(Q,p[2],p[0]);m=((a_>0)&(b_>0)&(c_>0))|((a_<0)&(b_<0)&(c_<0));over+=(g[Y[m],X[m]]>0).sum();g[Y[m],X[m]]+=1
print('sheet used %.3f, pixels used twice %.4f'%((g>0).mean(),over/(g>0).sum()));k=~pr
print('stretch, area mean %.3f, over 2: %.3f of the area'%((np.minimum(r,9)*ar)[k].sum()/ar[k].sum(),ar[k&(r>2)].sum()/ar[k].sum()))
for i,n in enumerate(nm[:11]):k=FP==i;print(n.ljust(7),'stretch %.2f'%((np.minimum(r,9)*ar)[k].sum()/ar[k].sum()),'pixels a cm %.1f'%(np.sqrt((s.prod(1)*ar)[k].sum()/ar[k].sum())*S),end='; ')
print()
