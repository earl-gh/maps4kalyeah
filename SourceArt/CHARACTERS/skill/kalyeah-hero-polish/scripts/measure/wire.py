import sys;sys.path.insert(0,'__WORK__/w/jf');from gr import *
o=[]
for f in sys.argv[2:]:
    J,v,n,uv,T,p=load(f);ez=J['eyes']['l']['c'][2];W,H,K=720,900,34
    tex=np.zeros((8,8,3));im,X,Y=raster(v,n,uv,T,p,0,tex,K=K,W=W,H=H,cz=ez-4);I=Image.fromarray(im//2+110);d=ImageDraw.Draw(I)
    t=T[(p[T[:,0]]=='head')];t=t[n[t,1].mean(1)<-.05];from collections import Counter
    # the long diagonal shared by two triangles is not drawn: what is left are the quads
    _,w=np.unique(v.round(3),axis=0,return_inverse=True);w=w.ravel();E={}
    for k,q in enumerate(t):
        for a in range(3):E.setdefault(tuple(sorted((w[q[a]],w[q[a-1]]))),[]).append((k,q[a],q[a-1]))
    L=lambda e:np.linalg.norm(v[e[1]]-v[e[2]])
    longest={k:max(range(3),key=lambda a:np.linalg.norm(v[q[a]]-v[q[a-1]])) for k,q in enumerate(t)}
    for e,l in E.items():
        q=len(l)==2 and all(tuple(sorted((w[t[k][longest[k]]],w[t[k][longest[k]-1]])))==e for k,_,_ in l)
        if not q:d.line([(X[l[0][1]],Y[l[0][1]]),(X[l[0][2]],Y[l[0][2]])],fill=(150,30,30))
    o.append(np.array(I))
Image.fromarray(np.concatenate(o,1)).save(sys.argv[1])
