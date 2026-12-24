# blender: one clean picture sheet from the pieces and cuts of cuts.py. The mesh itself is not changed
import bpy,numpy as np,math,collections,os
D='./';z=np.load(D+'base.npz');C=np.load(D+'cuts.npz');V=z['V'];F=z['F'];FP=z['FP'];CL=C['CL'];nm=[str(x) for x in z['parts']];FX=('glasses','cord','stone','wrap')
bpy.ops.wm.read_factory_settings(use_empty=True);me=bpy.data.meshes.new('n');me.from_pydata(V.tolist(),[],[[i for i in f if i>=0] for f in F.tolist()]);ob=bpy.data.objects.new('n',me);bpy.context.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
Fv=[list(p.vertices) for p in me.polygons];Ls=[p.loop_start for p in me.polygons];assert all(a==[i for i in f if i>=0] for a,f in zip(Fv,F.tolist()))
sm={tuple(e) for e in C['SEAM'].tolist()};ef=collections.defaultdict(list)
for i,f in enumerate(Fv):
    for k in range(len(f)):ef[tuple(sorted((f[k-1],f[k])))].append(i)
key=FP*1000+CL;sd=np.array([len(ef[tuple(sorted(e.vertices))])!=2 or len({key[i] for i in ef[tuple(sorted(e.vertices))]})>1 or tuple(sorted(e.vertices)) in sm for e in me.edges]);me.edges.foreach_set('use_seam',sd)
seam={tuple(sorted(e.vertices)) for e,s in zip(me.edges,sd) if s}
# pieces: faces that hang together over edges without a cut
g=list(range(len(F)))
def fnd(a):
    while g[a]!=a:g[a]=g[g[a]];a=g[a]
    return a
for e,l in ef.items():
    if e not in seam:g[fnd(l[0])]=fnd(l[1])
PC=np.array([fnd(i) for i in range(len(F))])
me.uv_layers.new(name='UVMap');u=np.zeros((len(me.loops),2))
def sel(m):
    bpy.ops.object.mode_set(mode='OBJECT');me.polygons.foreach_set('select',m);me.edges.foreach_set('select',np.zeros(len(me.edges),bool));me.vertices.foreach_set('select',np.zeros(len(V),bool));bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.object.mode_set(mode='EDIT');bpy.context.tool_settings.mesh_select_mode=(False,False,True)
LL=[list(range(s,s+len(f))) for s,f in zip(Ls,Fv)];piece=collections.defaultdict(list)
for i in range(len(F)):
    if nm[FP[i]] not in FX:piece[PC[i]].append(i)
def bad(U,f):
    # how far a piece is from lying flat without stretch, a face turned over counts nine
    a=np.array([[i,0,k,k+1] for i in f for k in range(1,len(Fv[i])-1)]);T=np.array([[Fv[i][0],Fv[i][p],Fv[i][q]] for i,_,p,q in a]);t=np.array([[LL[i][0],LL[i][p],LL[i][q]] for i,_,p,q in a]);A=V[T[:,1]]-V[T[:,0]];B=V[T[:,2]]-V[T[:,0]];x=np.linalg.norm(A,axis=1)+1e-9;e=A/x[:,None];y1=(B*e).sum(1);y2=np.linalg.norm(B-e*y1[:,None],axis=1)+1e-9;p=U[t[:,1]]-U[t[:,0]];q=U[t[:,2]]-U[t[:,0]];J=np.stack([p/x[:,None],(q-p/x[:,None]*y1[:,None])/y2[:,None]],2);s=np.linalg.svd(J,compute_uv=False);ar=x*y2/2;dt=np.linalg.det(J);sg=1 if (dt*ar).sum()>0 else -1;sc=np.sqrt((np.abs(dt)*ar).sum()/ar.sum())+1e-12;s=s/sc;r=np.maximum(s[:,0],1/np.maximum(s[:,1],1e-3));r=np.where(dt*sg<=0,9,np.minimum(r,9));return (r*ar).sum()/ar.sum(),sg
R=[]
for M,kw in(('MINIMUM_STRETCH',dict(iterations=60)),('ANGLE_BASED',{}),('CONFORMAL',{})):
    sel(~np.isin(FP,[nm.index(p) for p in FX]+[nm.index('skirt')]));bpy.ops.uv.unwrap(method=M,fill_holes=True,**kw);bpy.ops.object.mode_set(mode='OBJECT');w=np.zeros(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',w);R.append(w.reshape(-1,2).copy())
u=R[0].copy();pick=collections.Counter();worst=[]
for pid,f in piece.items():
    if nm[FP[f[0]]]=='skirt':continue
    # flat picture of the piece as a last way out
    n=np.zeros(3)
    for i in f:p=V[Fv[i]];n+=np.cross(p[1]-p[0],p[2]-p[0])
    n/=np.linalg.norm(n);a=np.cross(n,[0,0,1.] if abs(n[2])<.9 else [0,1.,0]);a/=np.linalg.norm(a);b=np.cross(n,a);L=[x for i in f for x in LL[i]];pl=np.zeros_like(u);pl[L]=np.c_[V[[x for i in f for x in Fv[i]]]@a,V[[x for i in f for x in Fv[i]]]@b]
    q=[(bad(X,f),k) for k,X in enumerate(R+[pl])];(e,sg),k=min(q);u[L]=(R+[pl])[k][L]*[sg,1];pick[k]+=1;worst.append((round(float(e),2),nm[FP[f[0]]],len(f),k))
print('OUT way of laying flat',dict(pick),'worst',sorted(worst)[::-1][:7])
# skirt: columns stand straight, half way to a rectangle
S=np.where(FP==nm.index('skirt'))[0];n=76;r=len(S)//n;G=V[z['VP']==nm.index('skirt')].reshape(r+1,n,3);wd=np.linalg.norm(np.roll(G,-1,1)-G,axis=2);hg=np.linalg.norm(np.diff(G,axis=0),axis=2).mean(1);hg[0]=max(hg[0],.3);vv=np.r_[0,np.cumsum(hg)]
for q in range(4):
    cs=(np.arange(19)+q*19-10)%n;wr=wd[:,cs];wm=.62*wr+.38*wr.mean(0)*(wr.sum(1)/wr.sum(1))[:,None];x=np.c_[np.zeros(r+1),np.cumsum(wm,1)];x-=x[:,-1:]/2
    for rr in range(r):
        for k,c in enumerate(cs):
            i=S[rr*n+c];vt=Fv[i];o0=z['VP'].tolist().index(nm.index('skirt'))
            for l,a in zip(LL[i],vt):
                a-=o0;R_,c_=divmod(a,n);kk=k if c_==c else k+1;u[l]=[x[R_,kk],vv[R_]]
SC=dict(skirt=.80,leg=1.,head=1.75,band=.62,hair=.86,shirt=1.05,strap=.8,arm_l=1.55,arm_r=1.55,sole_l=.42,sole_r=.42)
ar2=lambda q:(np.dot(q[:,0],np.roll(q[:,1],-1))-np.dot(q[:,1],np.roll(q[:,0],-1)))/2
ar3=lambda i:me.polygons[i].area
info=[]
for pid,f in piece.items():
    p=nm[FP[f[0]]];L=[a for i in f for a in LL[i]];s=SC[p]
    if p=='leg':s=[.45,.45,.78,.78,.80,.80][CL[f[0]]]
    if p=='head' and CL[f[0]] in(1,2):s=3.1
    if p=='head' and CL[f[0]] in(3,4):s=1.15
    if p=='head' and CL[f[0]]==5:s=1.0
    if p=='sole_l' or p=='sole_r':s={0:.42,1:.18}[int(CL[f[0]])]
    a3=sum(ar3(i) for i in f);a2=sum(abs(ar2(u[LL[i]])) for i in f);u[L]=(u[L]-u[L].mean(0))*math.sqrt(a3/max(a2,1e-12))*s
    # upright: the way up on the body is up on the sheet, for flat ones the front
    P3=np.array([V[a] for i in f for a in Fv[i]]);up=P3[:,2] if np.ptp(P3[:,2])>1.5 else -P3[:,1]
    if p.startswith('arm'):up=P3[:,2]
    q=u[L];M=np.linalg.lstsq(np.c_[q,np.ones(len(q))],up,rcond=None)[0][:2];t=math.atan2(M[0],M[1]);R=np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]]);u[L]=q@R;fl=sum(ar2(u[LL[i]])<0 for i in f);info.append((p,int(CL[f[0]]),len(f),round(a3),fl))
print('OUT pieces',len(piece),'faces turned over',[x for x in info if x[4]])
# props: small boxes that travel with the packing
u*=.004;bx=dict(cord=(.085,.05),stone=(.05,.05),glasses=(.03,.03));bpy.ops.object.mode_set(mode='OBJECT');par=z['par'];K0=dict(cord='cord',wrap='cord',stone='stone',glasses='glasses')
def loc(i):
    # place of a prop face inside of its box, 0 to 1
    p=nm[FP[i]];L=LL[i];w=par[Fv[i]]
    if p in('cord','wrap'):
        a=w[:,1].copy();s=w[:,0].copy()
        if np.ptp(a)>np.pi:a[a<np.pi]+=2*np.pi
        k=((s-s.min())/max(np.ptp(s),1e-6)>.5).astype(float)
        if (p=='cord' and np.ptp(s)>10) or (p=='wrap' and np.ptp(s)>3):k=1-k
        return np.c_[k,np.clip(a/2/np.pi*.8,0,1)]
    if p=='stone':return .5+.46*w
    return np.array([[0,0],[1,0],[1,1],[0,1]],float)[:len(L)]
FXi=[i for i in range(len(F)) if nm[FP[i]] in FX]
# four corner faces stand for a box while packing
rep={};
m2=bpy.data.meshes.new('b');vs=[];fs=[]
for k,(a,b) in bx.items():j=len(vs);vs+=[(j,0,0),(j+1,0,0),(j+1,1,0),(j,1,0)];fs.append([j,j+1,j+2,j+3])
kp=[i for i in range(len(F)) if nm[FP[i]] not in FX];m3=bpy.data.meshes.new('p');nv=len(V);m3.from_pydata(V.tolist()+vs,[],[Fv[i] for i in kp]+[[a+nv for a in f] for f in fs]);m3.uv_layers.new(name='UVMap');uu=np.concatenate([u[LL[i]] for i in kp]+[np.array([[0,0],[a,0],[a,b],[0,b]]) for a,b in bx.values()]);m3.uv_layers[0].data.foreach_set('uv',uu.astype('f4').ravel());m3.validate();o3=bpy.data.objects.new('p',m3);bpy.context.collection.objects.link(o3);ob.select_set(False);o3.select_set(True);bpy.context.view_layer.objects.active=o3
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,rotate_method=os.environ.get('ROT','CARDINAL'),scale=True,margin_method='FRACTION',margin=.0026,shape_method='CONCAVE');bpy.ops.object.mode_set(mode='OBJECT')
w=np.zeros(len(uu)*2);m3.uv_layers[0].data.foreach_get('uv',w);w=w.reshape(-1,2)
# the whole sheet turns until the face stands upright
o=0;fw=[];st={}
for i in kp:st[i]=o;o+=len(Fv[i])
fc=[i for i in kp if nm[FP[i]]=='head' and CL[i]==0];q=np.concatenate([w[st[i]:st[i]+len(Fv[i])] for i in fc]);zz=np.concatenate([V[Fv[i]][:,2] for i in fc]);M=np.linalg.lstsq(np.c_[q,np.ones(len(q))],zz,rcond=None)[0][:2];t=round(math.atan2(M[0],M[1])/(math.pi/2))
w-=.5
for _ in range(t%4):w=np.c_[-w[:,1],w[:,0]]
w+=.5;print('OUT sheet turned',t%4,'used from',w.min(0).round(3),'to',w.max(0).round(3))
for i in kp:u[LL[i]]=w[st[i]:st[i]+len(Fv[i])]
BX={}
for k,name in enumerate(bx):q=w[o+4*k:o+4*k+4];BX[name]=np.r_[q.min(0),q.max(0)]
for i in FXi:
    b=BX[K0[nm[FP[i]]]];p=nm[FP[i]];d=(b[2:]-b[:2])*.06;u[LL[i]]=b[:2]+d+(b[2:]-b[:2]-2*d)*loc(i)
Uo=np.zeros((len(F),4,2))
for i,f in enumerate(Fv):Uo[i,:len(f)]=u[LL[i]]
np.savez(D+'lod0.npz',vi=np.arange(len(V)),V=V,F=F,UV=Uo,FP=FP,FC=CL,PC=PC,**{'box_'+k:v for k,v in BX.items()});print('OUT saved',len(V),len(F),{k:v.round(3).tolist() for k,v in BX.items()})
