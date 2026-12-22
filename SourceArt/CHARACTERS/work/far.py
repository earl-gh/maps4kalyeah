import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from bg import *
import json,rl
h=sys.argv[-1];a,b=load(h);co=studio(1280,720);s=bpy.context.scene
a.scale=a.scale*1.3;f0,f1=anim(a,f'{R}/repo/characters/{h}/animations/AN_{h}_Run.fbx')
rl._src.scale=rl._src.scale*1.3;bpy.context.view_layer.update();pose(a,f0+8)
dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(b.evaluated_get(dg),depsgraph=dg)
o=bpy.data.objects.new('far',me);s.collection.objects.link(o);b.hide_render=True
base=Matrix.Rotation(math.pi,4,'Z')@b.matrix_world
s.render.use_border=True;s.render.use_crop_to_border=True
def px(p):
    im=bpy.data.images.load(p,check_existing=False);w,hh=im.size;v=np.array(im.pixels[:]).reshape(hh,w,4)[...,:3];bpy.data.images.remove(im);return v
lum=lambda v:v@np.array([.2126,.7152,.0722])
from bpy_extras.object_utils import world_to_camera_view as wv
for k in B:
    setbg(k);d,f=CAMS['hip'];cam(co,(.45,d,1.35),(.45,-6,.95),f)
    for y in(-7,-16):
        o.matrix_world=Matrix.Translation((-.6,y,0))@base;bpy.context.view_layer.update()
        p=wv(s,co,Vector((-.6,y,.65)));t=wv(s,co,Vector((-.6,y,1.3)));q=wv(s,co,Vector((-.6,y,0)));H=t.y-q.y
        s.render.border_min_x=p.x-H*.75;s.render.border_max_x=p.x+H*.75;s.render.border_min_y=p.y-H*.75;s.render.border_max_y=p.y+H*.75
        A=f'{R}/out/far_{h}_{k}_{-y}.png';E=f'{R}/work/_empty.png';o.hide_render=False;shot(A);o.hide_render=True;shot(E)
        u,v=px(A),px(E);D=np.abs(u-v).sum(2);m=D>.06
        # body mask misses pixels that match the wall: report the share of the body box that vanishes too
        print('FAR',h,k,f'{d-y:.0f}m','px tall',round(H*720),'hero lum',round(float(lum(u)[m].mean()),2),'bg lum',round(float(lum(v)[m].mean()),2),'lum gap',round(float(np.abs(lum(u)-lum(v))[m].mean()),2),'color gap',round(float(np.sqrt(((u-v)**2).sum(2))[m].mean()),2))
b.hide_render=False;o.hide_render=True;s.render.use_border=False;s.render.resolution_x,s.render.resolution_y=480,270
setbg('Vacation');shot(f'{R}/out/bg_{h}_Vacation.png')
