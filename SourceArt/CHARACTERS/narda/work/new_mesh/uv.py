# blender: thin what is always hidden, join quads, one clean picture sheet. Every point that stays is one of the points in base.npz
import bpy,bmesh,numpy as np,math
from mathutils import Vector
D='./';z=np.load(D+'base.npz');V=z['V'];F=z['F'];FP=z['FP'];VP=z['VP'];CL=z['CL'];nm=[str(x) for x in z['parts']];H=dict(zip([str(x) for x in z['names']],z['H']));LIM=15000
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new('n');me.from_pydata(V.tolist(),[],[[i for i in f if i>=0] for f in F.tolist()]);ob=bpy.data.objects.new('n',me);bpy.context.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
bm=bmesh.new();bm.from_mesh(me);vi=bm.verts.layers.int.new('vi');fp=bm.faces.layers.int.new('fp');fc=bm.faces.layers.int.new('fc');bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table()
for i,v in enumerate(bm.verts):v[vi]=i
for i,f in enumerate(bm.faces):f[fp]=int(FP[i]);f[fc]=int(CL[i]);f.smooth=True
nt=lambda:sum(len(f.verts)-2 for f in bm.faces)
def hid(v):
    p=nm[VP[v[vi]]];x,y,q=v.co
    if p=='leg':return q>50
    if p=='head':return (y>1.5 and q>117) or (q>140 and y>-3) or (abs(x)>8.5 and y>3)
    if p=='band':return True
    if p=='skirt':return False
    return False
def thin(sel,goal,mx):
    # shortest edges first, one end moves onto the other, no fold over
    while nt()>goal:
        bm.normal_update();E=[]
        for e in bm.edges:
            a,b=e.verts
            if len(e.link_faces)!=2 or not(sel(a) and sel(b)):continue
            if any(len(q.link_faces)!=2 for v in e.verts for q in v.link_edges):continue
            cv=1-min((e.link_faces[0].normal@e.link_faces[1].normal),1);l=e.calc_length()
            if l<mx:E.append((l*(1+6*cv)*(1+3*(1-min(a.normal@b.normal,1))),e))
        E.sort(key=lambda t:t[0]);used=set();n=0;tm={}
        for _,e in E:
            if n>=40 or nt()-2*n<=goal:break
            a,b=e.verts
            if a in used or b in used:continue
            A,B=[{q.other_vert(v) for q in v.link_edges} for v in(a,b)]
            if len(A&B)!=2:continue
            # moving a onto b must not flip a face
            ok=True
            for f in a.link_faces:
                if b in f.verts or len(f.verts)!=3:
                    if len(f.verts)!=3:ok=False
                    continue
                p=[b.co if v==a else v.co for v in f.verts];nn=(p[1]-p[0]).cross(p[2]-p[0])
                if nn.length<1e-5 or nn.normalized()@f.normal<.35:ok=False;break
            if not ok:continue
            used|=A|B|{a,b};tm[a]=b;n+=1
        if not tm:break
        bmesh.ops.weld_verts(bm,targetmap=tm)
    return nt()
n0=nt();part_t=lambda p:sum(len(f.verts)-2 for f in bm.faces if nm[f[fp]]==p)
def on(p):return lambda v:nm[VP[v[vi]]]==p and hid(v)
for p,k,mx in(('band',330,4),('leg',620,14),('head',560,5)):
    t0=part_t(p);thin(on(p),nt()-k if p!='band' else nt()-(t0-270),mx);print('OUT thinned',p,t0,part_t(p))
sk=lambda v:nm[VP[v[vi]]]=='skirt';hr=lambda v:nm[VP[v[vi]]]=='hair'
t0=part_t('skirt'),part_t('hair');r=nt()-LIM
if r>0:thin(sk,nt()-int(r*.6),4);thin(hr,LIM,3)
print('OUT skirt, hair',t0,part_t('skirt'),part_t('hair'),'all',n0,nt())
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
# islands
bm.normal_update()
for f in bm.faces:
    c=f.calc_center_median();n=f.normal;p=nm[f[fp]]
    if p=='skirt':
        a=Vector((c.x-.3,c.y+1.5,0));f[fc]=(int((math.degrees(math.atan2(a.y,a.x))+405)%360//90))+(0 if n.x*a.x+n.y*a.y+.25*n.z*a.length>0 else 4)
    elif p=='shirt':
        if abs(c.x)>15:f[fc]=(0 if c.y<1.2 else 1)
        else:f[fc]=0 if c.y<0.6 else 1
    elif p=='head':f[fc]=0 if (c.y<4 or abs(c.x)>7) else 1 if c.x>0 else 2
    elif p=='leg':
        q='l' if c.x>0 else 'r';a,b=[H[k+q] for k in(('calf_','foot_') if c.z<40 else ('thigh_','calf_'))];t=min(max((c.z-a[2])/(b[2]-a[2]),0),1);y0=a[1]+(b[1]-a[1])*t;f[fc]=(2 if c.z<2.6 and n.z<-.5 else 0 if c.y<y0 else 1)+(0 if q=='l' else 4)
for e in bm.edges:
    l=e.link_faces;e.seam=len(l)!=2 or l[0][fp]!=l[1][fp] or l[0][fc]!=l[1][fc]
r=bmesh.ops.join_triangles(bm,faces=[f for f in bm.faces if len(f.verts)==3],cmp_seam=True,cmp_sharp=False,cmp_uvs=False,cmp_vcols=False,cmp_materials=False,angle_face_threshold=math.radians(28),angle_shape_threshold=math.radians(80))
print('OUT quads',sum(len(f.verts)==4 for f in bm.faces),'of',len(bm.faces),'triangles',nt(),'by part',{p:part_t(p) for p in nm})
uvl=bm.loops.layers.uv.new('UVMap');bm.to_mesh(me);bm.free()
at=lambda k:np.array([d.value for d in me.attributes[k].data])
FPp=at('fp');bpy.ops.object.mode_set(mode='EDIT');bpy.context.tool_settings.mesh_select_mode=(False,False,True)
SC=dict(skirt=.8,leg=.75,head=1.7,band=.6,hair=.85,shirt=1.05,strap=.7,arm_l=1.25,arm_r=1.25,sole_l=.5,sole_r=.5);FX=('glasses','cord','stone','wrap')
def sel(m):
    bpy.ops.object.mode_set(mode='OBJECT');me.polygons.foreach_set('select',m);me.edges.foreach_set('select',np.zeros(len(me.edges),bool));me.vertices.foreach_set('select',np.zeros(len(me.vertices),bool));bpy.ops.object.mode_set(mode='EDIT')
for p,s in SC.items():
    m=FPp==nm.index(p)
    if not m.any():continue
    sel(m)
    if p in('hair','strap','band','sole_l','sole_r'):bpy.ops.uv.smart_project(angle_limit=math.radians(72),island_margin=0,area_weight=.3,scale_to_bounds=False)
    else:bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',fill_holes=True,iterations=40)
    bpy.ops.object.mode_set(mode='OBJECT')
    def dens():
        w=np.zeros(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',w);w=w.reshape(-1,2);o={}
        for i in np.where(m)[0]:
            x=w[list(me.polygons[i].loop_indices)];o[i]=(abs(np.dot(x[:,0],np.roll(x[:,1],1))-np.dot(x[:,1],np.roll(x[:,0],1)))/2)/max(me.polygons[i].area,1e-6)
        return o
    if p in('head','leg','shirt','skirt','arm_l','arm_r'):
        o=dens();md=np.median(list(o.values()));bad=np.zeros(len(me.polygons),bool)
        for i,x in o.items():
            if x<md*.3 or x>md*6:bad[i]=1
        # the folds of the eyelids come out crushed: they get pieces of their own, neighbours included
        if bad.any():
            bv=set(v for i in np.where(bad)[0] for v in me.polygons[i].vertices)
            for i in np.where(m)[0]:
                if sum(v in bv for v in me.polygons[i].vertices)>=3 and p=='head':bad[i]=1
            sel(bad);bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0,area_weight=.3,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT');print('OUT own pieces',p,bad.sum())
    # true size: picture cm for body cm, then the part's own scale
    u=np.zeros(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',u);u=u.reshape(-1,2);ids=np.where(m)[0]
    P=me.polygons;V3=np.array([v.co for v in me.vertices])
    import collections
    par={}
    def fnd(a):
        while par.setdefault(a,a)!=a:par[a]=par[par[a]];a=par[a]
        return a
    seen={}
    for i in ids:
        L=list(P[i].loop_indices)
        for a in L:
            k=(me.loops[a].vertex_index,round(u[a,0],5),round(u[a,1],5))
            if k in seen:par[fnd(int(i))]=fnd(seen[k])
            else:seen[k]=fnd(int(i))
    G=collections.defaultdict(list)
    for i in ids:G[fnd(int(i))].append(i)
    for g in G.values():
        A3=sum(P[i].area for i in g);A2=0
        for i in g:
            q=u[list(P[i].loop_indices)];A2+=abs(np.dot(q[:,0],np.roll(q[:,1],1))-np.dot(q[:,1],np.roll(q[:,0],1)))/2
        k=math.sqrt(A3/max(A2,1e-12))*s*.004
        if p=='skirt' and me.attributes['fc'].data[g[0]].value>=4:k*=.5
        L=[a for i in g for a in P[i].loop_indices];u[L]=(u[L]-u[L].mean(0))*k
    me.uv_layers[0].data.foreach_set('uv',u.ravel());print('OUT',p,'islands',len(G))
sel(~np.isin(FPp,[nm.index(p) for p in FX]));bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0028,shape_method='CONCAVE');bpy.ops.object.mode_set(mode='OBJECT')
u=np.zeros(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',u);u=u.reshape(-1,2);TOP=.93;lp=np.array([l.vertex_index for l in me.loops]);VI=at('vi');Fv=[list(p.vertices) for p in me.polygons];Ls=[p.loop_start for p in me.polygons]
FXf=np.isin(FPp,[nm.index(p) for p in FX]);kk=np.ones(len(u),bool)
for i in np.where(FXf)[0]:kk[list(me.polygons[i].loop_indices)]=False
print('OUT sheet filled',u[kk].min(0),u[kk].max(0));u[kk]=u[kk]*TOP
# the strip above holds cord, stone and metal: boxes of the sheet
par=z['par'];BX=dict(cord=(.01,.945,.12,.99),stone=(.14,.94,.19,.99),glasses=(.21,.945,.30,.985))
for i in np.where(FXf)[0]:
    p=nm[FPp[i]];L=list(me.polygons[i].loop_indices);w=par[VI[lp[L]]]
    if p in('cord','wrap'):
        a=w[:,1].copy();s=w[:,0].copy()
        if np.ptp(a)>np.pi:a[a<np.pi]+=2*np.pi
        k=((s-s.min())/max(np.ptp(s),1e-6)>.5).astype(float)
        if p=='cord' and np.ptp(s)>10:k=1-k
        if p=='wrap' and np.ptp(s)>3:k=1-k
        a/=2*np.pi;b=BX['cord'];u[L]=np.c_[b[0]+(b[2]-b[0])*k,b[1]+(b[3]-b[1])*np.clip(a*.8,0,1)]
    elif p=='stone':b=BX['stone'];u[L]=np.c_[b[0]+(b[2]-b[0])*(.5+.46*w[:,0]),b[1]+(b[3]-b[1])*(.5+.46*w[:,1])]
    else:
        b=BX['glasses'];q=np.array([[0,0],[1,0],[1,1],[0,1]])[:len(L)];u[L]=np.c_[b[0]+(b[2]-b[0])*q[:,0],b[1]+(b[3]-b[1])*q[:,1]]
me.uv_layers[0].data.foreach_set('uv',u.ravel())
Fo=np.array([f+[-1]*(4-len(f)) for f in Fv]);Uo=np.zeros((len(Fv),4,2))
for i,(s,f) in enumerate(zip(Ls,Fv)):Uo[i,:len(f)]=u[s:s+len(f)]
np.savez(D+'lod0.npz',vi=VI,V=np.array([v.co for v in me.vertices]),F=Fo,UV=Uo,FP=FPp,FC=at('fc'));print('OUT saved',len(VI),len(Fo))
