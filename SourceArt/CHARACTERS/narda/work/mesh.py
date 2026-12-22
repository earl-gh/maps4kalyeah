import bpy,collections,numpy as np
bpy.ops.wm.open_mainfile(filepath='/opt/kalyeah-hero-study/narda/work/m0.blend')
b=bpy.data.objects['C01_Narda_LOD0'];me=b.data;G={g.index:g.name for g in b.vertex_groups}
print('OUT keys',[k.name for k in me.shape_keys.key_blocks],'edgesharp')
par=list(range(len(me.vertices)))
def f(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for e in me.edges:par[f(e.vertices[0])]=f(e.vertices[1])
C=collections.defaultdict(list)
for v in me.vertices:C[f(v.index)].append(v.index)
uv=me.uv_layers[0].data;fc=collections.Counter(f(p.vertices[0]) for p in me.polygons for _ in range(len(p.vertices)-2))
UV=collections.defaultdict(list)
for p in me.polygons:
    for l in p.loop_indices:UV[f(p.vertices[0])].append(uv[l].uv[:])
for n,(r,I) in enumerate(sorted(C.items(),key=lambda t:-len(t[1]))):
    P=np.array([me.vertices[i].co for i in I]);W=collections.Counter()
    for i in I:
        for g in me.vertices[i].groups:W[G[g.group]]+=g.weight
    u=np.array(UV[r]) if UV[r] else np.zeros((1,2))
    print('OUT',n,'verts',len(I),'tris',fc[r],'min',P.min(0).round(3),'max',P.max(0).round(3),'uv',u.min(0).round(2),u.max(0).round(2),[(k,round(w/len(I),2)) for k,w in W.most_common(5)])
print('OUT polys',collections.Counter(len(p.vertices) for p in me.polygons))
for o in bpy.data.objects:print('OUT',o.name,o.parent_type,[round(x,3) for x in o.matrix_world.translation])
