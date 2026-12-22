import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from bg import *
h=sys.argv[-1];a,b=load(h);co=studio(480,270)
a.scale=a.scale*1.3;f0,f1=anim(a,f'{R}/repo/characters/{h}/animations/AN_{h}_Run.fbx');_=pose
import rl
rl._src.scale=rl._src.scale*1.3;bpy.context.view_layer.update();pose(a,f0+8)
# far copy, facing the player, at 18 m: same mesh, frozen
dg=bpy.context.evaluated_depsgraph_get()
for z,(x,y) in enumerate(((-1.1,-7),(1.2,-18))):
    me=bpy.data.meshes.new_from_object(b.evaluated_get(dg),depsgraph=dg);o=bpy.data.objects.new('far',me);bpy.context.scene.collection.objects.link(o)
    o.matrix_world=Matrix.Translation((x,y,0))@Matrix.Rotation(math.pi,4,'Z')@b.matrix_world
for k in B:
    setbg(k)
    d,f=CAMS['hip'];cam(co,(.45,d,1.35),(.45,-6,.95),f);shot(f'{R}/out/bg_{h}_{k}.png')
setbg('Branch1896')
for c in('shoulder','ads'):
    d,f=CAMS[c];cam(co,(.4,d,1.3),(.4,-6,1),f);shot(f'{R}/out/bg_{h}_x{c}.png')
