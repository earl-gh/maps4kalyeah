# Limb girths, fingers and lengths of one hero at 1.30 m. Run: HEROES=folder blender -b -P limb.py -- C01_Narda
import bpy,sys,os,json,numpy as np
from scipy.spatial import ConvexHull
c=sys.argv[-1]; H=os.environ['HEROES'].rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{H}characters/{c}/exports/{c}_Unity.fbx',use_anim=False)
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; b=[o for o in bpy.data.objects if o.name.endswith('LOD0') and not o.name.startswith('SM_')][0]
M=np.array(b.matrix_world); P=np.array([v.co for v in b.data.vertices])@M[:3,:3].T+M[:3,3]; S=130/np.ptp(P[:,2]); z0=P[:,2].min(); P=P*S; z0*=S
W=np.array(A.matrix_world); B={k.name:((W@np.append(np.array(k.head_local),1))[:3]*S) for k in A.data.bones}
gn=[g.name for g in b.vertex_groups]; dom=np.array([gn[max(v.groups,key=lambda g:g.weight).group] for v in b.data.vertices])
b.data.calc_loop_triangles(); T=np.array([t.vertices for t in b.data.loop_triangles])
def cut(names,p,q,t):
    a=(q-p)/np.linalg.norm(q-p); o=p+(q-p)*t; F=T[np.isin(dom[T],names).any(1)]; h=(P[F]-o)@a; pts=[]
    for i,j in((0,1),(1,2),(2,0)):
        m=h[:,i]*h[:,j]<0
        if m.any():
            k=(h[m,i]/(h[m,i]-h[m,j]))[:,None]; pts.append(P[F[m,i]]*(1-k)+P[F[m,j]]*k)
    if not pts: return None
    X=np.vstack(pts)-o; u=np.cross(a,[0,1,0.01]); u/=np.linalg.norm(u); v=np.cross(a,u); Y=np.c_[X@u,X@v]; Y=Y[np.linalg.norm(Y,axis=1)<14]
    if len(Y)<6: return None
    try: h=ConvexHull(Y)
    except Exception: return None
    return h.area   # in 2D the 'area' is the length around
def rng(n,p,q,a,b_,f):
    v=[cut(n,p,q,t) for t in np.linspace(a,b_,9)]; v=[x for x in v if x]; return round(float(f(v)),1) if v else None
d=lambda x,y:float(np.linalg.norm(B[x]-B[y])); r=dict(c=c)
for s in 'lr':
    ua=[f'upperarm_{s}',f'upperarm_twist_01_{s}']; fa=[f'lowerarm_{s}',f'lowerarm_twist_01_{s}',f'hand_{s}']; cf=[f'calf_{s}',f'foot_{s}']
    p,e,w=B[f'upperarm_{s}'],B[f'lowerarm_{s}'],B[f'hand_{s}']; k,f=B[f'calf_{s}'],B[f'foot_{s}']
    r['uarm_'+s]=rng(ua,p,e,.45,.75,np.median); r['farm_'+s]=rng(fa,e,w,.12,.5,max); r['wrist_'+s]=rng(fa,e,w,.8,1.0,min)
    r['calf_'+s]=rng(cf,k,f,.15,.55,max); r['ankle_'+s]=rng(cf,k,f,.75,1.0,min)
    r['Luarm_'+s]=round(d(f'upperarm_{s}',f'lowerarm_{s}'),1); r['Lfarm_'+s]=round(d(f'lowerarm_{s}',f'hand_{s}'),1)
    fn={}
    for g in('thumb','index','middle','ring','pinky'):
        a,bb=B.get(f'{g}_02_{s}'),B.get(f'{g}_03_{s}')
        if a is None or bb is None: continue
        x=rng([f'{g}_01_{s}',f'{g}_02_{s}',f'{g}_03_{s}'],a,bb,.35,.75,np.median); fn[g]=round(x/np.pi,2) if x else None
    r['fing_'+s]=fn
    hn=np.isin(dom,[f'hand_{s}']+[f'{g}_0{i}_{s}' for g in('index','middle','ring','pinky') for i in(1,2,3)]+[f'{g}_metacarpal_{s}' for g in('index','middle','ring','pinky')])
    if hn.any():
        ax=B[f'middle_01_{s}']-B[f'hand_{s}']; ax/=np.linalg.norm(ax); h=(P[hn]-B[f'hand_{s}'])@ax; r['handL_'+s]=round(float(h.max()),1)
        i,pk=B.get(f'index_01_{s}'),B.get(f'pinky_01_{s}')
        if i is not None and pk is not None: r['knuck_'+s]=round(float(np.linalg.norm(i-pk)),1)
nk=[x for x in('neck_01','neck_02','head','spine_05') if x in B]; r['neck']=rng(['neck_01','neck_02'],B['neck_01'],B['head'],.3,.9,min)
r['kneeH']=round(float(B['calf_l'][2]-z0),1); r['hipH']=round(float(B['thigh_l'][2]-z0),1)
print('OK',json.dumps(r))
