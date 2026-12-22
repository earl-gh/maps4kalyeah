import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
import re
from mathutils import Quaternion
U='/opt/maps4kalyeah/Assets/_Project/Characters'
num=r'-?[\d.]+(?:e[-+]?\d+)?'
def meta(h):
    t=open(f'{U}/Models/{h}.fbx.meta').read();d={}
    for m in re.finditer(r'- name: (\S+)\s+parentName:.*?\s+position: \{x: (%s), y: (%s), z: (%s)\}\s+rotation: \{x: (%s), y: (%s), z: (%s), w: (%s)\}'%((num,)*7),t):
        g=m.groups();d[g[0]]=[float(x) for x in g[1:]]
    return d
def clip(h,c):
    t=open(f'{U}/Animations/Retargeted/{h}_Anim_{c}.anim').read();rot={};pos={}
    for sec,out,n in(('m_RotationCurves',rot,4),('m_PositionCurves',pos,3)):
        s=t.split(sec+':',1)[1];s=re.split(r'\n  m_\w+:',s,1)[0]
        for b in s.split('  - curve:')[1:]:
            p=re.search(r'\n    path: (.*)',b)[1].split('/')[-1]
            K=[]
            for k in re.finditer(r'time: (%s)\s+value: \{x: (%s), y: (%s), z: (%s)(?:, w: (%s))?\}'%((num,)*5),b):K.append([float(x) for x in k.groups() if x is not None])
            out[p]=np.array(K)
    return rot,pos
def ev(K,t):
    i=np.searchsorted(K[:,0],t);
    if i<=0:return K[0,1:]
    if i>=len(K):return K[-1,1:]
    a,b=K[i-1],K[i];u=(t-a[0])/(b[0]-a[0]);return a[1:]*(1-u)+b[1:]*u
def gpose(a,rot,pos,t,scale=1):
    """Unity local transforms -> this skeleton. Unity mirrors X on import: position (-x,y,z), rotation (x,-y,-z,w)."""
    for b in a.pose.bones:
        rl=(b.parent.bone.matrix_local.inverted()@b.bone.matrix_local) if b.parent else b.bone.matrix_local
        L=rl.copy()
        if b.name in rot and b.parent:
            q=ev(rot[b.name],t);loc=rl.to_translation()
            if b.name in pos:
                p=ev(pos[b.name],t);loc=Vector((-p[0],p[1],p[2]))*scale
            L=Matrix.LocRotScale(loc,Quaternion((q[3],q[0],-q[1],-q[2])).normalized(),None)
        b.matrix_basis=rl.inverted()@L
    bpy.context.view_layer.update()
