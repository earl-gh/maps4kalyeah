from cu import *
z=np.load('weights.npz');lab=z['lab'];T=D['tri'];co=D['co'];c=co[T].mean(1);L=lab[T[:,0]]
# flat id colors plus triangle shading, front of the face
rg=np.random.default_rng(3);col=rg.random((18,3))*.6+.3
tc=col[L]*rg.uniform(.75,1.25,(len(T),1));tex=np.zeros((256,256,3));idx=np.arange(len(T));tex[idx//256,idx%256]=tc.clip(0,1)
uv=np.repeat(np.stack([(idx%256+.5)/255,1-(idx//256+.5)/255],1)[:,None],3,1)
v=[close(co,T,uv,tex,t,a,s,px=700,shade=False,mask=(c[:,2]>.8)) for t,a,s in(((0,-.07,.885),0,.17),((0,-.07,.885),35,.17),((0,-.07,.885),-35,.17))];save([v],'fmap.jpg')
