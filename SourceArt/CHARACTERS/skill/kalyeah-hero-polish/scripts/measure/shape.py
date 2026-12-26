# Hidden triangles, black outlines, LOD outlines, mirror error, pivots. Run: HEROES=folder OUT=folder blender -b -P shape.py -- C01_Narda
import bpy,sys,json,numpy as np,os
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from PIL import Image,ImageDraw
c=sys.argv[-1]; H=os.environ['HEROES'].rstrip('/')+'/'; O=os.environ['OUT']+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{H}characters/{c}/exports/{c}_Unity.fbx',use_anim=False)
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
L=[[o for o in bpy.data.objects if o.name.endswith(f'LOD{i}') and not o.name.startswith('SM_')][0] for i in range(3)]
def geo(b):
    M=np.array(b.matrix_world); me=b.data; n=len(me.vertices); P=np.empty(n*3); me.vertices.foreach_get('co',P); P=P.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',T); return P,T.reshape(-1,3)
G=[geo(b) for b in L]; P,T=G[0]; z0=P[:,2].min(); S=130/np.ptp(P[:,2])
G=[((p-[0,0,z0])*S,t) for p,t in G]; P,T=G[0]; r=dict(c=c)
W=np.array(A.matrix_world); B={k.name:((W@np.append(np.array(k.head_local),1))[:3]-[0,0,z0])*S for k in A.data.bones}
f=-1 if B['ball_l'][1]<B['foot_l'][1] else 1; r['front']=f
# G splits by normal and uv
me=L[0].data; nl=len(me.loops); vi=np.empty(nl,int); me.loops.foreach_get('vertex_index',vi); uv=np.empty(nl*2); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
nn=np.empty(nl*3,np.float32); (me.corner_normals.foreach_get('vector',nn) if len(me.corner_normals) else (me.calc_normals_split(),me.loops.foreach_get('normal',nn))); nn=nn.reshape(-1,3)
cu=lambda *a: len(np.unique(np.column_stack(a),axis=0))
r['pts']=len(P); r['uvsplit']=cu(vi,uv.round(5)); r['nsplit']=cu(vi,nn.round(2)); r['both']=cu(vi,uv.round(5),nn.round(2))
# K hidden triangles
bv=BVHTree.FromPolygons([Vector(p) for p in P],T.tolist()); a,b_,c_=P[T[:,0]],P[T[:,1]],P[T[:,2]]; N=np.cross(b_-a,c_-a); ar=np.linalg.norm(N,axis=1)/2; N/=np.maximum(2*ar,1e-12)[:,None]; C=(a+b_+c_)/3
rng=np.random.default_rng(1); D=rng.normal(size=(96,3)); D/=np.linalg.norm(D,axis=1)[:,None]
seen=np.zeros(len(T))
for i in range(len(T)):
    if ar[i]<1e-9: continue
    q=D[D@N[i]>0.1]
    o=C[i]+N[i]*0.02
    for d in q:
        if bv.ray_cast(Vector(o),Vector(d))[0] is None: seen[i]+=1
    seen[i]/=len(q)
r['hid0']=float((seen==0).mean()); r['hid3']=float((seen<0.03).mean()); r['hidarea']=float(ar[seen==0].sum()/ar.sum())
gn=[g.name for g in L[0].vertex_groups]; dom=np.array([gn[max(v.groups,key=lambda g:g.weight).group] for v in me.vertices]); td=dom[T[:,0]]
h=seen==0; u,k=np.unique(td[h],return_counts=True); o=np.argsort(-k)[:5]; r['hidwhere']={str(u[i]):int(k[i]) for i in o}
# E/J silhouettes
def sil(p,t,px,az,sz):
    ca,sa=np.cos(az),np.sin(az); x=p[:,0]*ca+p[:,1]*sa; k=px/130; im=Image.new('L',(sz*4,sz*4)); d=ImageDraw.Draw(im); X=(x*k+sz/2)*4; Y=(sz-2-p[:,2]*k)*4
    for q in t: d.polygon([(X[i],Y[i]) for i in q],fill=255)
    return np.array(im.resize((sz,sz),Image.BOX))>127
p2=P.copy(); mid=np.array([B['pelvis'][0],B['pelvis'][1],0]); 
np.save(O+c+'_sil.npy',np.stack([sil(P-mid,T,120,a,160) for a in np.linspace(0,2*np.pi,8,endpoint=False)]))
r['lod']=[]
for li,px in ((1,(300,190)),(2,(190,95))):
    for q in px:
        v=[]
        for az in np.linspace(0,2*np.pi,8,endpoint=False):
            s0=sil(G[0][0]-mid,G[0][1],q,az,int(q*1.35)); s1=sil(G[li][0]-mid,G[li][1],q,az,int(q*1.35)); v.append((s0&s1).sum()/(s0|s1).sum())
        r['lod'].append((li,q,round(min(v),4),round(float(np.mean(v)),4)))
# H symmetry of body limbs
from scipy.spatial import cKDTree
Q=P.copy(); Q[:,0]=2*B['pelvis'][0]-Q[:,0]
dd=cKDTree(P).query(Q)[0]; r['sym']={k:round(float(np.median(dd[[any(s in x for s in w) for x in dom]])),2) for k,w in dict(hand=('hand_','index','middle','ring','pinky','thumb'),arm=('arm_',),leg=('thigh','calf'),foot=('foot','ball'),head=('head',)).items()}
# M pivots: offset from the section centre, front positive, % of radius
def piv(j,ch,pa):
    o=[]
    for s in 'lr':
        J=B[f'{j}_{s}']; ax=(B[f'{ch}_{s}']-B[f'{pa}_{s}']); ax/=np.linalg.norm(ax)
        pat=(pa.split('_')[0],j)
        m=np.array([x.endswith('_'+s) and any(x.startswith(w) for w in (pa,j,ch)) for x in dom]); R=P[m]-J; t=R@ax; g=abs(t)<2.0; X=R[g]-t[g][:,None]*ax
        if len(X)<6: o.append(None); continue
        F=np.array([0,f,0.]); F-=F@ax*ax; F/=np.linalg.norm(F); 
        fr=X@F; o.append((round(float((fr.max()+fr.min())/2),2),round(float(np.ptp(fr)),2)))
    return o
r['knee']=piv('calf','foot','thigh')
# elbow: hinge direction = bend plane; arms are out to the side, front is f
r['elbow']=piv('lowerarm','hand','upperarm')
# finger widths
r['fing']={k:round(float(np.linalg.norm(B[f'{k}_03_l']-B[f'{k}_01_l'])),2) for k in('index','middle','ring','pinky') if f'{k}_03_l' in B}
print('OK',json.dumps(r,default=float)); json.dump(r,open(O+c+'.json','w'),default=float)
