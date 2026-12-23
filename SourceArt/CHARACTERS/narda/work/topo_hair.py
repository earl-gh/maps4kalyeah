import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from rig import *
from PIL import Image
lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab'];co=D['co'];tri=D['tri'];uv=D['triuv'];t=np.asarray(Image.open('/opt/kalyeah-hero-study/narda/src/T_C01_Narda_Albedo.png').convert('RGB'))/255.;h=t.shape[0]-1
k=(lab[tri]==5).all(1);c=t[((1-uv[...,1]%1)*h).astype(int),(uv[...,0]%1*h).astype(int)].max(-1)<.33
V=np.unique(tri[k&c.all(1)]);W=np.zeros((len(co),NB))
for a in range(4):np.add.at(W,(np.arange(len(co)),D['wi'][:,a]),D['ww'][:,a])
hd=W[:,[IX['head'],IX['neck_01'],IX['neck_02']]].sum(1);z=co[V,2]
for a,b in((.6,.7),(.7,.76),(.76,.83),(.83,1.01)):
    q=V[(z>=a)&(z<b)];print('hair height',a,b,'points',len(q),'share held by head/neck',round(hd[q].mean(),2),'by shoulders/arms',round(W[q][:,[i for i,n in enumerate(BN) if n[:5] in('clavi','upper')]].sum(1).mean(),2))
p=Pose();p.turn('head',eul(z=45));X=lbs(p);e=np.unique(np.sort(np.r_[tri[:,[0,1]],tri[:,[1,2]]],1),axis=0);e=e[np.isin(e,V).all(1)];r=np.linalg.norm(X[e[:,0]]-X[e[:,1]],axis=1)/np.linalg.norm(co[e[:,0]]-co[e[:,1]],axis=1);print('head turned 45 deg: hair edges stretched over 1.5x',round((r>1.5).mean()*100),'%, squeezed under half',round((r<.5).mean()*100),'%, worst',round(r.max(),1))
# point count around each finger at mid segment
for q in'l':
    for f in('thumb','index','middle','ring','pinky'):
        A,B=REST[IX[f'{f}_02_{q}']][:3,3],REST[IX[f'{f}_03_{q}']][:3,3];M=(A+B)/2;n=(B-A)/np.linalg.norm(B-A);s=(co-M)@n;T=tri[(np.linalg.norm(co[tri].mean(1)-M,axis=1)<.012)&np.isin(lab[tri[:,0]],(0,15))];x=0
        x=sum(1 for t_ in T if (s[t_]>0).any() and (s[t_]<0).any());print(f,'triangles cut by a slice',x,'about',x//2,'sides')
