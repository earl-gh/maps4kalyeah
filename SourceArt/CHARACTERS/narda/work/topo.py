# Measure Narda's present mesh. Read only.
import bpy,bmesh,collections,math,json,numpy as np
bpy.ops.wm.open_mainfile(filepath='/opt/kalyeah-hero-study/narda/work/m0.blend')
def stat(o):
    me=o.data;bm=bmesh.new();bm.from_mesh(me);n=collections.Counter(len(f.verts) for f in bm.faces);tri=sum((k-2)*c for k,c in n.items())
    bd=[e for e in bm.edges if len(e.link_faces)==1];nm=[e for e in bm.edges if len(e.link_faces)>2];wire=[e for e in bm.edges if not e.link_faces];loose=[v for v in bm.verts if not v.link_edges]
    val=collections.Counter(len(v.link_edges) for v in bm.verts)
    ar=[f.calc_area() for f in bm.faces];deg=sum(a<1e-9 for a in ar)
    asp=[max(e.calc_length() for e in f.edges)/max(1e-9,2*f.calc_area()/max(e.calc_length() for e in f.edges)) for f in bm.faces if f.calc_area()>1e-10]
    c=bmesh.new();c.from_mesh(me);bmesh.ops.remove_doubles(c,verts=c.verts,dist=1e-5);
    b2=[e for e in c.edges if len(e.link_faces)==1];nm2=sum(len(e.link_faces)>2 for e in c.edges);dup=collections.Counter(tuple(sorted(v.index for v in f.verts)) for f in c.faces);c.verts.ensure_lookup_table()
    # boundary loops and shells after weld
    seen=set();L=[]
    adj=collections.defaultdict(list)
    for e in b2:
        for v in e.verts:adj[v.index].append(e)
    for e in b2:
        if e in seen:continue
        st=[e];seen.add(e);g=[]
        while st:
            x=st.pop();g.append(x)
            for v in x.verts:
                for y in adj[v.index]:
                    if y not in seen:seen.add(y);st.append(y)
        P=np.array([v.co for x in g for v in x.verts]);L.append((len(g),P.mean(0).round(3).tolist(),round(sum(x.calc_length() for x in g)*130,1)))
    sh=0;S=set()
    for v in c.verts:
        if v in S:continue
        sh+=1;q=[v];S.add(v)
        while q:
            x=q.pop()
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in S:S.add(y);q.append(y)
    # quads recoverable by pairing triangles
    d=c.copy();bmesh.ops.join_triangles(d,faces=d.faces,angle_face_threshold=math.radians(40),angle_shape_threshold=math.radians(40));q=collections.Counter(len(f.verts) for f in d.faces)
    print('OUT',o.name,dict(n),'tris',tri,'verts',len(bm.verts),'boundary',len(bd),'nonmanifold',len(nm),'wire',len(wire),'loose',len(loose),'zero area',deg,'aspect>10',sum(a>10 for a in asp),'>4',sum(a>4 for a in asp),'median asp',round(float(np.median(asp)),2))
    print('OUT   valence',dict(sorted(val.items())),'uv layers',len(me.uv_layers),'mods',[m.type for m in o.modifiers],'keys',[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None)
    print('OUT   welded: verts',len(c.verts),'boundary',len(b2),'nonmanifold',nm2,'double faces',sum(v-1 for v in dup.values()),'shells',sh,'pairable',dict(q))
    L.sort(reverse=True);print('OUT   holes',len(L),L[:14])
for o in sorted(bpy.data.objects,key=lambda o:o.name):
    if o.type=='MESH' and 'LOD0' in o.name or o.name in('C01_Narda_LOD1','C01_Narda_LOD2'):stat(o)
