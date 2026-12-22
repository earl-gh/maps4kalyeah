import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
def rot(a,n,ax,deg):
    b=a.pose.bones[n];h=b.head.copy();b.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,ax)@Matrix.Translation(-h)@b.matrix;bpy.context.view_layer.update()
def reset(a):
    for b in a.pose.bones:b.matrix_basis.identity()
    bpy.context.view_layer.update()
def side(a):return 1 if a.data.bones['hand_l'].head_local.x>0 else -1
def P_armup(a):
    s=side(a)
    for n,k in(('upperarm_l',1),('upperarm_r',-1)):rot(a,n,Y,-110*s*k)
def P_bend(a):
    s=side(a)
    for l,k in(('l',1),('r',-1)):
        ax=(a.pose.bones['lowerarm_'+l].tail-a.pose.bones['lowerarm_'+l].head).normalized();n=ax.cross(-Y).normalized();rot(a,'lowerarm_'+l,n,120)
        d=(a.pose.bones['hand_'+l].head-a.pose.bones['lowerarm_'+l].head).normalized();rot(a,'hand_'+l,d,85)
def P_squat(a):
    for l in'lr':
        rot(a,'thigh_'+l,X,-100);rot(a,'calf_'+l,X,125)
def P_neck(a):
    rot(a,'neck_01',Z,35);rot(a,'head',Z,35)
    s=side(a)
    for l in'lr':
        d=(a.pose.bones['hand_'+l].head-a.pose.bones['lowerarm_'+l].head).normalized();rot(a,'hand_'+l,d,85)
POS=dict(armup=P_armup,elbow_wrist=P_bend,squat=P_squat,neck_twist=P_neck)
def ev(o):
    d=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=d.to_mesh();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);d.to_mesh_clear();return v.reshape(-1,3)
if __name__=='__main__':
    hs=sys.argv[sys.argv.index('--')+1:];out={}
    for h in hs:
        a,b=load(h,tex='none');co=studio(360,400);reset(a);E=np.array([e.vertices[:] for e in b.data.edges]);r0=ev(b);L0=np.linalg.norm(r0[E[:,0]]-r0[E[:,1]],axis=1);ok=L0>.004;P=[];res={}
        dom=[b.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name if v.groups else '-' for v in b.data.vertices]
        for n,f in POS.items():
            reset(a);f(a);r=ev(b);k=np.linalg.norm(r[E[:,0]]-r[E[:,1]],axis=1)[ok]/L0[ok]
            import collections
            bad=collections.Counter(dom[i] for i in E[ok][(k>2)|(k<.35)][:,0])
            res[n]=dict(over2x=int((k>2).sum()),over3x=int((k>3).sum()),crushed=int((k<.35).sum()),max=round(float(k.max()),1),where=bad.most_common(4))
            for az in((0,) if n=='armup' else (25,) if n=='neck_twist' else (15,) if n=='elbow_wrist' else (60,)):
                orbit(co,az,2.3 if n!='elbow_wrist' else 1.9,.55,30,5);p=f'{R}/out/_s_{h}_{n}.png';shot(p);P.append(p)
        out[h]=res;sheet(P,4,f'{R}/out/stress_{h}.jpg');print('ST',h,json.dumps(res))
