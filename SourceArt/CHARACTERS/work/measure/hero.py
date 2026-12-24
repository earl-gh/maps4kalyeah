import bpy,sys,json,numpy as np,os,glob
from collections import defaultdict,Counter
c=sys.argv[-1]; import os; H=os.environ['HEROES'].rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=f'{H}characters/{c}/exports/{c}_Unity.fbx',use_anim=False)
ms=[o for o in bpy.data.objects if o.type=='MESH']; arm=[o for o in bpy.data.objects if o.type=='ARMATURE']
R={'c':c,'meshes':[(o.name,sum(len(p.vertices)-2 for p in o.data.polygons)) for o in ms],'arm':len(arm)}
body=max((o for o in ms if 'LOD1' not in o.name and 'LOD2' not in o.name and 'LOD3' not in o.name),key=lambda o:len(o.data.polygons))
A=arm[0]; R['bones']=len(A.data.bones); me=body.data; R['body']=body.name; R['mats']=len(me.materials); R['keys']=[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else []
M=np.array(body.matrix_world); n=len(me.vertices)
P=np.empty(n*3); me.vertices.foreach_get('co',P); P=P.reshape(-1,3)@M[:3,:3].T+M[:3,3]
hgt=np.ptp(P[:,2]); S=130/hgt; P=P*S; R['h_raw']=float(hgt)
me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3)
TL=np.empty(len(T)*3,int); me.loop_triangles.foreach_get('loops',TL); TL=TL.reshape(-1,3)
R['tris']=len(T); R['verts']=n; R['polys4']=sum(len(p.vertices)==4 for p in me.polygons)
uv=np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); R['uvlayers']=len(me.uv_layers); R['vcol']=len(me.color_attributes)
# weld by position
key=np.round(P,3); _,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel(); R['welded']=int(wid.max()+1)
def comps(E,N):
    p=np.arange(N)
    def f(x):
        while p[x]!=x: p[x]=p[p[x]]; x=p[x]
        return x
    for a,b in E:
        a,b=f(a),f(b)
        if a!=b: p[a]=b
    return np.array([f(i) for i in range(N)])
W=wid[T]; E=np.vstack([W[:,[0,1]],W[:,[1,2]],W[:,[2,0]]]); cp=comps(E,wid.max()+1); fc=cp[W[:,0]]; u,cn=np.unique(fc,return_counts=True)
R['pieces']=len(u); R['pieces_small']=int((cn<20).sum()); R['big']=sorted(cn.tolist())[::-1][:8]
ek=Counter(tuple(sorted(e)) for e in E.tolist()); R['open_edges']=sum(v==1 for v in ek.values()); R['nonman']=sum(v>2 for v in ek.values())
# geometry
a,b,d=P[T[:,0]],P[T[:,1]],P[T[:,2]]; cr=np.cross(b-a,d-a); ar=np.linalg.norm(cr,axis=1)/2; nr=cr/np.maximum(np.linalg.norm(cr,axis=1,keepdims=True),1e-9)
L=np.stack([np.linalg.norm(b-a,axis=1),np.linalg.norm(d-b,axis=1),np.linalg.norm(a-d,axis=1)],1); asp=L.max(1)**2/np.maximum(2*ar,1e-6)
R['thin10']=int((asp>10).sum()); R['degen']=int((ar<1e-4).sum())
# uv islands
uk=np.round(uv,5); _,uvid=np.unique(np.column_stack([wid[np.array([l.vertex_index for l in me.loops])],uk]),axis=0,return_inverse=True); uvid=uvid.ravel(); U=uvid[TL]
ci=comps(np.vstack([U[:,[0,1]],U[:,[1,2]],U[:,[2,0]]]),uvid.max()+1); fi=ci[U[:,0]]; iu,ic=np.unique(fi,return_counts=True); R['islands']=len(iu); R['isl_tiny']=int((ic<=4).sum())
ua,ub,ud=uv[TL[:,0]],uv[TL[:,1]],uv[TL[:,2]]; ux=((ub-ua)[:,0]*(ud-ua)[:,1]-(ub-ua)[:,1]*(ud-ua)[:,0])/2; uar=np.abs(ux)
isl_a=np.array([uar[fi==i].sum() for i in iu]); o=np.argsort(-isl_a); R['isl90']=int(np.searchsorted(np.cumsum(isl_a[o])/isl_a.sum(),.9)+1)
R['uv_sum']=float(uar.sum()); R['uv_out']=float(((uv<-1e-4)|(uv>1.0001)).any(1).mean())
R['uvverts']=int(uvid.max()+1)
# raster used mask 512
from PIL import Image,ImageDraw
im=Image.new('L',(1024,1024)); dr=ImageDraw.Draw(im)
for t in TL: dr.polygon([tuple((uv[k]*[1,-1]+[0,1])*1024) for k in t],fill=255)
mask=np.array(im)>0; R['uv_used']=float(mask.mean())
dens=np.sqrt(uar/np.maximum(ar,1e-9))*1024 # px per cm at 1024
# weights
gn=[g.name for g in body.vertex_groups]; 
infl=np.zeros(n,int); ws=np.zeros(n); dom=[None]*n; bw=defaultdict(float); tiny=0
for i,v in enumerate(me.vertices):
    g=[(x.weight,gn[x.group]) for x in v.groups if x.weight>1e-6]; infl[i]=len(g); ws[i]=sum(x for x,_ in g)
    tiny+=any(x<.01 for x,_ in g)
    for x,k in g: bw[k]+=x
    if g: dom[i]=max(g)[1]
R['max_infl']=int(infl.max()); R['over4']=int((infl>4).sum()); R['noweight']=int((infl==0).sum()); R['badsum']=int((abs(ws-1)>.01).sum()); R['tinyw']=tiny
R['infl_hist']=np.bincount(infl).tolist(); bn=[b.name for b in A.data.bones]
R['zero_bones']=[k for k in bn if bw.get(k,0)<1e-3]; R['bones_all']=bn
R['twist']={k:round(bw.get(k,0),1) for k in bn if 'twist' in k.lower()}
def reg(k):
    k=(k or '').lower()
    if any(s in k for s in('head','neck','hair','jaw','eye')): return 'head'
    if any(s in k for s in('hand','thumb','index','middle','ring','pinky')): return 'hand'
    if 'lowerarm' in k: return 'forearm'
    if 'upperarm' in k: return 'upperarm'
    if any(s in k for s in('spine','clav')): return 'torso'
    if any(s in k for s in('foot','ball','toe')): return 'foot'
    if 'calf' in k: return 'calf'
    if 'thigh' in k: return 'thigh'
    if 'pelvis' in k: return 'pelvis'
    return 'other'
rv=np.array([reg(k) for k in dom]); fr=rv[T[:,0]]
def lin(x): return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def tex(nm):
    f=f'{H}characters/{c}/textures/T_{c}_{nm}.png'; return np.asarray(Image.open(f).convert('RGB').resize((1024,1024),Image.BOX)).astype(float)/255 if os.path.exists(f) else None
al=tex('Albedo'); ao=tex('AO'); mt=tex('MetallicSmoothness'); nm=tex('Normal')
cen=(ua+ub+ud)/3; px=np.clip((cen[:,0]*1024).astype(int),0,1023); py=np.clip(((1-cen[:,1])*1024).astype(int),0,1023)
ca=al[py,px]; lu=(ca*[.2126,.7152,.0722]).sum(1); cl=lin(ca); skinm=np.clip((cl[:,0]-cl[:,2])*2.4,0,1); Y=(cl*[.2126,.7152,.0722]).sum(1); Ls=np.where(Y>.008856,116*np.cbrt(Y)-16,903.3*Y)
mx,mn=ca.max(1),ca.min(1); sat=(mx-mn)/np.maximum(mx,1e-3)
R['reg']={}
for r in ['head','torso','upperarm','forearm','hand','pelvis','thigh','calf','foot','other']:
    m=fr==r
    if m.sum()<5: continue
    w=ar[m]; q=lambda x: float((x[m]*w).sum()/w.sum())
    R['reg'][r]=dict(tris=int(m.sum()),area=float(w.sum()),L=q(Ls),Lsd=float(np.sqrt(((Ls[m]-q(Ls))**2*w).sum()/w.sum())),sat=q(sat),skin=q(skinm),dens=float(np.median(dens[m])),d10=float(np.percentile(dens[m],10)),d90=float(np.percentile(dens[m],90)))
g=mask; v=(al*255).max(2)[g]; lo=(al*255).mean(2)[g]; R['dark45']=float((lo<45).mean()); R['bright230']=float((lo>230).mean()); R['pct']=np.percentile(lo,[1,5,25,50,75,95,99]).round().tolist()
if ao is not None:
    aa=ao[py,px,0]; R['ao_mean']=float(aa.mean()); R['ao_sd']=float(aa.std()); 
    R['c_ao']=float(np.corrcoef(lu,aa)[0,1]) if aa.std()>1e-4 else None
# up-light correlation inside each uv island with >30 faces
cs=[];wt=[]
for i in iu[ic>30]:
    m=fi==i
    if nr[m,2].std()>.15 and lu[m].std()>.01: cs.append(np.corrcoef(lu[m],nr[m,2])[0,1]); wt.append(ar[m].sum())
R['c_up']=float(np.average(cs,weights=wt)) if cs else None
if mt is not None: x=mt[g[:, :]] ; R['metal_mean']=float(x[:,0].mean())
if os.path.exists(f'{H}characters/{c}/textures/T_{c}_MetallicSmoothness.png'):
    s=np.asarray(Image.open(f'{H}characters/{c}/textures/T_{c}_MetallicSmoothness.png').resize((1024,1024)))[...,3]/255; R['rough_mean']=float(1-s[g].mean()); R['rough_sd']=float(s[g].std())
R['normal']=nm is not None
if nm is not None: R['nm_tilt']=float(np.degrees(np.arctan2(np.hypot(nm[...,0]*2-1,nm[...,1]*2-1),nm[...,2]*2-1))[g].mean())
# pair to quads
bpy.context.view_layer.objects.active=body; body.select_set(True)
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5*hgt); 
bmesh.ops.join_triangles(bm,faces=bm.faces,angle_face_threshold=.7,angle_shape_threshold=.7)
q=sum(len(f.verts)==4 for f in bm.faces); t=sum(len(f.verts)==3 for f in bm.faces); R['paired']=2*q/(2*q+t); vi=[v for v in bm.verts if not v.is_boundary]; R['val4']=sum(len(v.link_edges)==4 for v in vi)/len(vi)
json.dump(R,open(os.path.join(os.environ.get('OUT','.'),c+'.json'),'w'))
print('OK',c,R['tris'],R['bones'])
