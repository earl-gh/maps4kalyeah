# m0.blend (only read) to ready.blend: new weights, hair cut free, thinner hidden leggings, quads, new glasses, LOD0 to 3, six hair bones after the 114, volume shapes for knees and elbows, and the current moves as clips
import sys,json,time;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import bmesh
from mathutils import Matrix,Quaternion,Vector
from collections import Counter
D='./';a,b=opn('m0.blend');C=np.load(N+'/work/clips0.npz');bn=[str(x) for x in C['names']];X=np.load(D+'fix.npz');HZ=np.load(D+'hair.npz');BZ=np.load(D+'bend.npz');WI,WW,NC,OC=HZ['wi'],HZ['ww'],X['co'],C['co'];hair=set(X['hair'].tolist());S=149.68
# the hair bones go after the 114, so every old name keeps its place
if a.animation_data:a.animation_data_clear()
bpy.context.view_layer.objects.active=a;a.hide_viewport=False;a.hide_set(False);bpy.ops.object.mode_set(mode='EDIT')
for n_,h_,t_,p_ in zip(HZ['names'],HZ['head'],HZ['tail'],HZ['par']):
    e=a.data.edit_bones.new(str(n_));e.head=h_;e.tail=t_;e.parent=a.data.edit_bones[str(p_)];e.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT');bn+=[str(x) for x in HZ['names']];print('OUT bones',len(a.data.bones))
SHN=(('knee_l','Fix_Knee_L'),('knee_r','Fix_Knee_R'),('elbow_l','Fix_Elbow_L'),('elbow_r','Fix_Elbow_R'))
def shapes(o,d):
    # d: for every shape one offset a point
    me=o.data
    if not me.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    c=np.zeros(len(me.vertices)*3);me.shape_keys.key_blocks[0].data.foreach_get('co',c);c=c.reshape(-1,3)
    for(k,n_)in SHN:
        s_=o.shape_key_add(name=n_,from_mix=False);s_.data.foreach_set('co',(c+d[k]).ravel());s_.value=0
def setw(o,I,W):
    for g in list(o.vertex_groups):o.vertex_groups.remove(g)
    vg=[o.vertex_groups.new(name=x) for x in bn];mx=0
    for v in range(len(o.data.vertices)):
        k=[(int(i),float(w)) for i,w in zip(I[v],W[v]) if w>1e-3];s=sum(w for _,w in k);mx=max(mx,len(k))
        for i,w in k:vg[i].add([v],w/s,'REPLACE')
    return mx
def uvs(o):
    me=o.data;u=np.zeros((len(me.vertices),2));l=me.uv_layers[0].data
    for lp in me.loops:u[lp.vertex_index]=l[lp.index].uv
    return u
P0=np.array([v.co for v in b.data.vertices]);print('OUT same points as the notes',np.abs(P0-OC).max()<1e-5);U6=np.c_[P0,uvs(b)*.4]
def move(o,d):
    me=o.data
    for sk in(me.shape_keys.key_blocks if me.shape_keys else []):
        c=np.zeros(len(me.vertices)*3);sk.data.foreach_get('co',c);sk.data.foreach_set('co',(c.reshape(-1,3)+d).ravel())
    c=np.zeros(len(me.vertices)*3);me.vertices.foreach_get('co',c);me.vertices.foreach_set('co',(c.reshape(-1,3)+d).ravel());me.update()
GL={0:1,1:2,2:2};LIM={0:15000,1:7500,2:3500};from mathutils.kdtree import KDTree
LK=KDTree(len(NC))
for i,p in enumerate(NC):LK.insert(p,i)
LK.balance()
rep={};HV={0:hair}
for L in(1,2):
    o=bpy.data.objects[f'C01_Narda_LOD{L}'];P=np.array([v.co for v in o.data.vertices]);Y=np.c_[P,uvs(o)*.4];I=np.zeros((len(P),4),int);W=np.zeros((len(P),4));dv=np.zeros((len(P),3));hs=set();SD={k:np.zeros((len(P),3)) for k,_ in SHN}
    for v in range(len(P)):
        d=((U6-Y[v])**2).sum(1);n3=np.argpartition(d,3)[:3];n1=int(d.argmin());h=n1 in hair;n3=[j for j in n3 if (int(j) in hair)==h];c=Counter();ws=0
        if h:hs.add(v)
        for j in n3:
            g=1/(d[j]+1e-6);ws+=g;dv[v]+=(NC[j]-OC[j])*g
            for k_ in SD:SD[k_][v]+=BZ[k_][j]/S*g
            for i,k in zip(WI[j],WW[j]):c[int(i)]+=k*g
        dv[v]/=ws
        for k_ in SD:SD[k_][v]/=ws
        for q,(i,k) in enumerate(c.most_common(2 if L==2 else 4)):I[v,q]=i;W[v,q]=k
    HV[L]=hs;rep[L]=setw(o,I,W);move(o,dv)
    if L==1:shapes(o,SD)
rep[0]=setw(b,WI,WW);move(b,NC-OC);shapes(b,{k:BZ[k]/S for k,_ in SHN});print('OUT most bones on a point',rep)
M=np.load(N+'/work/mesh.npz');drop=set(M['drop'].tolist());Tc=OC[C['tri']].mean(1);X6=np.c_[Tc,C['triuv'].mean(1)*.4]
for L in(0,1,2):
    o=bpy.data.objects[f'C01_Narda_LOD{L}'];me=o.data;ul=me.uv_layers[0].data;F=[]
    for p in me.polygons:
        q=np.r_[np.mean([me.vertices[v].co for v in p.vertices],0),np.mean([ul[l].uv for l in p.loop_indices],0)*.4]
        if abs(q[0])<.12 and .85<q[2]<.92 and int(((X6-q)**2).sum(1).argmin()) in drop:F.append(p.index)
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table();hs=HV[L]
    # hair free from the shirt. a face is hair when most of its corners are
    hf=[f for f in bm.faces if sum(v.index in hs for v in f.verts)>=2];n0=len(bm.verts);HS=set(hf);gone=[bm.faces[i] for i in F]
    r=bmesh.ops.split(bm,geom=hf);n1=len(bm.verts)
    seen={};dup=[]
    for f in bm.faces:
        k=frozenset(v.index if v.index<n0 and v.index>=0 else id(v) for v in f.verts)
        if k in seen:dup.append(f)
        seen[k]=f
    bmesh.ops.delete(bm,geom=list(set([f for f in gone if f.is_valid]+dup)),context='FACES')
    we=[e for e in bm.edges if not e.link_faces];bmesh.ops.delete(bm,geom=we,context='EDGES');bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    t0=len(bm.faces)
    # points for the glasses come from places that hair and skirt always hide: the back of the scalp and the top of the leggings. thinned, never opened
    if L<3:
        for sq in[1]:
            bm.verts.index_update();kd=LK;hid=[]
            for v in bm.verts:
                c=np.array(v.co);j=kd.find(v.co)[1];lb=int(X['lab'][j]);z=c[2]*S;y=c[1]*S
                if (lb==2 and z>64) or (lb==8 and y>1.2 and z>118.5):hid.append(v)
            hv=set(hid);
            relax=False
            def inner(e):return all(v in hv for v in e.verts) and len(e.link_faces)==2 and (relax or all(all(w in hv for w in f.verts) for v in e.verts for f in v.link_faces)) and all(len(q.link_faces)==2 for v in e.verts for q in v.link_edges)
            need=len(bm.faces)+len(M[f'f{GL[L]}'])-LIM[L];n9=len(bm.faces);dl=bm.verts.layers.deform.active;uvl=bm.loops.layers.uv.active
            def seam(e):
                for v in e.verts:
                    u={tuple(round(k,4) for k in l[uvl].uv) for l in e.link_loops for l in(l,l.link_loop_next) if l.vert==v}
                    if len(u)>1:return True
                return False
            while need>0:
                E_=sorted([e for e in bm.edges if inner(e)],key=lambda e:e.calc_length());used=set();T_=[]
                for e in E_:
                    if len(T_)*2>=need or len(T_)>=60:break
                    nb={w for v in e.verts for q in v.link_edges for w in q.verts}
                    if nb&used:continue
                    # link rule: no fold over
                    A_,B_=[{q.other_vert(v) for q in v.link_edges} for v in e.verts]
                    if len(A_&B_)!=2:continue
                    used|=nb;T_.append(e)
                if not T_:
                    if relax:break
                    relax=True;continue
                bmesh.ops.collapse(bm,edges=T_,uvs=True);hv={v for v in hv if v.is_valid};need=len(bm.faces)+len(M[f'f{GL[L]}'])-LIM[L]
            print('OUT LOD',L,'hidden faces thinned',n9-len(bm.faces),'over the limit by',max(need,0))
    if L==0:
        bmesh.ops.join_triangles(bm,faces=bm.faces[:],cmp_seam=False,cmp_sharp=True,cmp_uvs=True,cmp_vcols=False,cmp_materials=True,angle_face_threshold=math.radians(24),angle_shape_threshold=math.radians(75))
    dl=bm.verts.layers.deform.verify();ul=bm.loops.layers.uv.active;hd=o.vertex_groups['head'].index;V=[bm.verts.new(v) for v in M[f'v{GL[L]}']]
    for sk in bm.verts.layers.shape.values():
        for v in V:v[sk]=v.co
    for v in V:v[dl][hd]=1
    for f in M[f'f{GL[L]}']:
        f_=bm.faces.new([V[i] for i in f]);f_.smooth=True
        for l in f_.loops:l[ul].uv=M['uv']
    bm.to_mesh(me);q=sum(len(f.verts)==4 for f in bm.faces);bad=sum(len(e.link_faces)>2 for e in bm.edges);nf=len(bm.faces);bm.free();me.update();me.calc_loop_triangles();print('OUT LOD',L,'hair points cut free',n1-n0,'double faces gone',len(dup),'lone edges gone',len(we),'triangles',len(me.loop_triangles),'quads',q,'of',nf,f'{q/nf:.0%}','area share of quads',round(sum(p.area for p in me.polygons if len(p.vertices)==4)/sum(p.area for p in me.polygons),2),'edges with 3 faces',bad)
o=bpy.data.objects['C01_Narda_LOD2'];n3=o.copy();n3.data=o.data.copy();n3.name=n3.data.name='C01_Narda_LOD3';o.users_collection[0].objects.link(n3);d=n3.modifiers.new('d','DECIMATE');d.ratio=1100/len(n3.data.loop_triangles)
while n3.modifiers[0]!=d:n3.modifiers.move(len(n3.modifiers)-1,0)
if n3.data.shape_keys:n3.shape_key_clear()
with bpy.context.temp_override(object=n3,active_object=n3):bpy.ops.object.modifier_apply(modifier='d')
d=o.modifiers.new('d','DECIMATE');d.ratio=3490/len(o.data.loop_triangles);sk2=o.data.shape_keys is not None
while o.modifiers[0]!=d:o.modifiers.move(len(o.modifiers)-1,0)
if sk2:o.shape_key_clear()
with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='d')
o.data.calc_loop_triangles();print('OUT LOD 2 triangles',len(o.data.loop_triangles),'blink keys kept',not sk2)
n3.data.calc_loop_triangles();print('OUT LOD 3 triangles',len(n3.data.loop_triangles))
for L in(2,3):
    o=bpy.data.objects[f'C01_Narda_LOD{L}'];mx=0
    for v in o.data.vertices:
        g=sorted([(x.weight,x.group) for x in v.groups],reverse=True)[:2];t=sum(w for w,_ in g)
        for x in[x.group for x in v.groups]:o.vertex_groups[x].remove([v.index])
        for w,i in g:o.vertex_groups[i].add([v.index],w/t,'REPLACE')
        mx=max(mx,len(g))
    print('OUT LOD',L,'most bones on a point',mx)
# the clips
J=json.load(open(D+'bake.json'));B=a.data.bones;rest={x:B[x].matrix_local for x in bn};pa=[B[x].parent.name if B[x].parent else None for x in bn];AW=a.matrix_world;print('OUT armature at',AW.is_identity)
rl={x:(rest[p].inverted()@rest[x] if p else rest[x]) for x,p in zip(bn,pa)};H=[rest[x].translation.copy() for x in bn];ck=0
for nm,c in J.items():
    n=len(c['R']);Q=np.zeros((n,len(bn),4));Lo=np.zeros((n,len(bn),3))
    for f in range(n):
        PM={}
        for i,x in enumerate(bn):
            R=np.array(c['R'][f][i]).reshape(3,3);R=Matrix(R).to_quaternion().normalized().to_matrix();p=pa[i]
            m=(R@rest[x].to_3x3()).to_4x4();
            if p is None:m.translation=H[i]
            elif x=='pelvis':m.translation=Vector(c['p'][f])/S
            else:m.translation=PM[p]@rl[x].translation
            PM[x]=m;ba=rl[x].inverted()@((PM[p].inverted()@m) if p else m);q=ba.to_quaternion()
            if f and np.dot(q,Q[f-1,i])<0:q=-q
            Q[f,i]=q;Lo[f,i]=ba.translation
        if f==0:ck=max(ck,max((PM[x].translation*S-Vector(c['j'][i])).length for i,x in enumerate(bn) if x!='root') if not c['loop'] else 0)
    full='AN_C01_Narda_M_'+nm;ac=bpy.data.actions.new(full);sl=ac.slots.new('OBJECT','Armature');bag=ac.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(sl,ensure=True);fr=np.arange(1,n+1,dtype='f4')
    def cur(path,i,v):
        k=bag.fcurves.new(path,index=i);m=1 if np.ptp(v)<1e-6 else n;k.keyframe_points.add(m);k.keyframe_points.foreach_set('co',np.c_[fr,v][:m].ravel().astype('f4'));k.keyframe_points.foreach_set('interpolation',[1]*m);k.update()
    for k,x in enumerate(bn):
        for i in range(4):cur(f'pose.bones["{x}"].rotation_quaternion',i,Q[:,k,i])
        if abs(Lo[:,k]).max()>2e-4:
            for i in range(3):cur(f'pose.bones["{x}"].location',i,Lo[:,k,i])
        a.pose.bones[x].rotation_mode='QUATERNION'
    ac.use_frame_range=True;ac.frame_start=1;ac.frame_end=n;ac.use_cyclic=c['loop'];ac.use_fake_user=True
print('OUT clips',len(J),'joints differ from the motion code by cm',round(ck,3))
bpy.ops.wm.save_as_mainfile(filepath=D+'ready.blend');print('OUT saved')
