import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from bg import *
import rl
# No foot placement exists, so the body stays level while the ground tilts. Sole depth into / above ground, in game cm.
G={'flat':lambda y:0*y,'slope up 20':lambda y:-np.tan(math.radians(20))*y,'slope down 20':lambda y:np.tan(math.radians(20))*y,'stairs up 18cm':lambda y:.18*np.floor(-y/.28+.5)}
for h in('C01_Narda','C05_Oriang','C08_Karding'):
    a,b=load(h);co=studio(360,360);a.scale=a.scale*1.3
    f0,f1=anim(a,f'{R}/repo/characters/{h}/animations/AN_{h}_Run.fbx');rl._src.scale=rl._src.scale*1.3;bpy.context.view_layer.update()
    res={k:[] for k in G};best={}
    for f in range(f0,f1+1,2):
        pose(a,f);dg=bpy.context.evaluated_depsgraph_get();e=b.evaluated_get(dg);m=e.to_mesh();P=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',P);P=P.reshape(-1,3);M=np.array(b.matrix_world);P=P@M[:3,:3].T+M[:3,3];e.to_mesh_clear()
        P=P[P[:,2]<.25]
        for k,g in G.items():
            d=P[:,2]-g(P[:,1]);lo=d.min()*100;res[k].append(lo)
            if k not in best or lo<best[k][0]:best[k]=(lo,f)
    for k in G:print('SLOPE',h,k,'deepest cm',round(min(res[k]),1),'frame',best[k][1],'worst over the cycle; lowest point range',round(min(res[k]),1),'to',round(max(res[k]),1))
    g0=bpy.data.objects['ground']
    for k,ang in(('slope up 20',20),('slope down 20',-20)):
        pose(a,best[k][1]);g0.rotation_euler=(math.radians(-ang),0,0);cam(co,(3.0,-.2,.7),(0,-.05,.45),28);shot(f'{R}/out/slope_{h}_{"up" if ang>0 else "down"}.png')
    g0.hide_render=True;pose(a,best['stairs up 18cm'][1]);mm=mat('st',(.4,.36,.3))
    for i in range(-4,5):box(0,-.28*i,.18*i-1,3,.28,2,mm)
    shot(f'{R}/out/slope_{h}_stairs.png')
