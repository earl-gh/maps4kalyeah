import bpy,sys,json,os,collections,time
import numpy as np
root=sys.argv[sys.argv.index('--')+1]
heroes=sorted(os.listdir(root+'/repo/characters'))
out={}
for h in heroes:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f'{root}/repo/characters/{h}/exports/{h}_Unity.fbx')
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    r={'bones':[b.name for b in arm.data.bones],'nb':len(arm.data.bones),'actions':len(bpy.data.actions),'mesh':[]}
    for o in [o for o in bpy.data.objects if o.type=='MESH']:
        m=o.data;m.calc_loop_triangles()
        n=len(m.vertices);par=list(range(n))
        # merge by position so that UV splits do not count as separate pieces
        co=np.empty(n*3,'f');m.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        key={};
        def f(a):
            while par[a]!=a: par[a]=par[par[a]];a=par[a]
            return a
        for i,k in enumerate(map(tuple,np.round(co,5))):
            if k in key: par[f(i)]=f(key[k])
            else: key[k]=i
        for e in m.edges:
            a,b=e.vertices;par[f(a)]=f(b)
        isl=collections.Counter(f(i) for i in range(n))
        inf=collections.Counter(sum(1 for g in v.groups if g.weight>1e-4) for v in m.vertices)
        used={o.vertex_groups[g.group].name for v in m.vertices for g in v.groups if g.weight>1e-4}
        W=np.array([list(o.matrix_world@v.co) for v in m.vertices])
        r['mesh'].append(dict(name=o.name,tris=len(m.loop_triangles),verts=n,welded=len(key),mats=[x.name for x in m.materials if x],islands=len(isl),big=[c for _,c in isl.most_common(8)],inf=dict(inf),used=sorted(used),lo=W.min(0).round(3).tolist(),hi=W.max(0).round(3).tolist(),uv=len(m.uv_layers),shape=bool(m.shape_keys)))
    out[h]=r
    print('##',h,r['nb'],[(x['name'],x['tris'],x['verts'],x['islands'],x['big'][:6],x['mats'],x['inf'],x['lo'],x['hi'],x['shape']) for x in r['mesh']])
json.dump(out,open(root+'/out/measure.json','w'))
b=out[heroes[0]]['bones'];print('BONES',b)
for h in heroes:print(h,'extra',sorted(set(out[h]['bones'])-set(b)),'missing',sorted(set(b)-set(out[h]['bones'])),'unweighted',sorted(set(out[h]['bones'])-set(out[h]['mesh'][0]['used'])))
