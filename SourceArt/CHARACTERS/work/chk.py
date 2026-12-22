import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from game import *
for h,f in(('C01_Narda',f'{R}/game/C01_Narda.fbx'),('C05_Oriang',None),('C08_Karding',None)):
    a,b=load(h,fbx=f);d=meta(h);er=[];sc=[]
    for p in a.pose.bones:
        if not p.parent or p.name not in d: continue
        l=p.parent.bone.matrix_local.inverted()@p.bone.matrix_local;q=l.to_quaternion();v=l.to_translation();u=d[p.name]
        uq=Quaternion((u[6],u[3],-u[4],-u[5]));er.append(math.degrees(q.rotation_difference(uq).angle)%360);sc.append(v.length/max(1e-6,Vector(u[:3]).length))
    er=[min(e,360-e) for e in er];print('CHK',h,len(er),'max rot err',round(max(er),3),'scale',np.percentile(sc,[5,50,95]).round(3),'objscale',a.scale[:],'tris',len(b.data.polygons),'bones',len(a.data.bones),'verts',len(b.data.vertices))
    W=[b.matrix_world@v.co for v in b.data.vertices];print('height',max(w.z for w in W)-min(w.z for w in W))
    used={b.vertex_groups[g.group].name for v in b.data.vertices for g in v.groups if g.weight>1e-4};print('twist weighted',[n for n in used if 'twist' in n][:4],'metabones',len(d))
    rot,pos=clip(h,'Run_Fwd_Loop');print('rotbones',len(rot),'pos',list(pos)[:5],[len(v) for v in pos.values()][:5],'skirt/cape in clip',[k for k in rot if 'skirt' in k or 'cape' in k])
    print('pelvis',pos.get('pelvis',[[0]])[0],'meta',d.get('pelvis'))
