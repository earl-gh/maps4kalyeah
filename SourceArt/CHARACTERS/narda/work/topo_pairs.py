import bpy,bmesh,collections,math,numpy as np
from scipy.spatial import cKDTree
bpy.ops.wm.open_mainfile(filepath='/opt/kalyeah-hero-study/narda/work/m0.blend');o=bpy.data.objects['C01_Narda_LOD0'];lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab']
N={4:'skirt',5:'shirt+hair',8:'head',2:'legs+feet',0:'arm R',15:'arm L',11:'headband',14:'strap L',13:'sole L',7:'cord'}
for L,n in N.items():
    r=[]
    for ang in(40,):
        b=bmesh.new();b.from_mesh(o.data);b.verts.ensure_lookup_table();bmesh.ops.delete(b,geom=[v for v in b.verts if lab[v.index]!=L],context='VERTS');t=len(b.faces)
        q=np.array([v.co for v in b.verts]);best=min(np.median(cKDTree(q).query(q*[-1,1,1]+[c,0,0])[0]) for c in np.arange(-.004,.005,.001)) if L not in(0,15,14,13) else -1
        bmesh.ops.join_triangles(b,faces=b.faces,angle_face_threshold=math.radians(ang),angle_shape_threshold=math.radians(50))
        k=collections.Counter(len(f.verts) for f in b.faces);v4=sum(len(v.link_edges)==4 for v in b.verts if not v.is_boundary);vi=sum(not v.is_boundary for v in b.verts)
        print('OUT',n,'tris',t,'-> quads',k[4],'left over tris',k[3],'=',round(200*k[4]/t),'% of surface pieces pair; points with a clean 4-way crossing',round(100*v4/vi),'%; mirror error cm',round(best*130,2));b.free()
