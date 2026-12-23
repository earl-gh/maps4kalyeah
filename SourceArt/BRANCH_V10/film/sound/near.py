"""How far the camera is from walls: metres left, right and above for each frame. Run: blender -b build/export.blend -P film/sound/near.py"""
from pathlib import Path
H=Path(__file__).resolve().parent.parent
import bpy,json,numpy as np
from mathutils import Vector as V
s=bpy.context.scene;d=bpy.context.evaluated_depsgraph_get()
D=json.load(open(H/'film.json')); out=[]
R=[c for c in D['clips'] if c['name']=='run'][0]
for i in range(720): # only the last clip flies close to things
    if not 6<=i-R['first']<R['count']: out.append([9,9,9]); continue
    f=D['frames'][R['file']+i-R['first']]
    a=f['a']; e=V((a[0],a[2],a[1])); fw=V((a[3],a[5],a[4])); up=V((a[6],a[8],a[7])); r=fw.cross(up)
    o=[]
    for w in ((-r),(r),(up)):
        m=9
        for t in (0.0,-.35):
            h=s.ray_cast(d,e,(w+fw*-t).normalized(),distance=9); 
            if h[0]: m=min(m,(h[1]-e).length)
        o.append(round(m,2))
    out.append(o)
json.dump(out,open(H/'sound/near.json','w'))
