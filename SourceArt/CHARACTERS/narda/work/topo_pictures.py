# Clay pictures with the real mesh lines. Rest pose, fully clothed. Cycles, because its Wireframe node shows true edges.
import bpy,math,sys,collections
from mathutils import Vector
S='/opt/kalyeah-hero-study/narda/out/'
bpy.ops.wm.open_mainfile(filepath='/opt/kalyeah-hero-study/narda/work/m0.blend');s=bpy.context.scene
o=bpy.data.objects['C01_Narda_LOD0'];me=o.data
for x in s.objects:
    if x.type=='MESH':x.hide_render=x!=o
par=list(range(len(me.vertices)))
def f(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for p in me.polygons:
    a=p.vertices;par[f(a[0])]=f(a[1]);par[f(a[1])]=f(a[2])
C=collections.Counter(f(p.vertices[0]) for p in me.polygons);rk={r:i for i,(r,_) in enumerate(sorted(C.items(),key=lambda t:-t[1]))}
PAL=[(.25,.5,.3),(.35,.5,.8),(.85,.6,.45),(.75,.55,.4),(.8,.55,.42),(.8,.55,.42),(.75,.3,.3)]
me.materials.clear()
for c in PAL+[(.6,.5,.7)]:
    m=bpy.data.materials.new('c');m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Roughness'].default_value=.9
    w=nt.nodes.new('ShaderNodeWireframe');w.use_pixel_size=True;w.inputs[0].default_value=1.3
    mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*c,1);mx.inputs[7].default_value=(.02,.02,.03,1);nt.links.new(w.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[2],b.inputs['Base Color']);me.materials.append(m)
for p in me.polygons:p.material_index=min(rk[f(p.vertices[0])],7)
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False;s.view_settings.view_transform='Standard'
W=bpy.data.worlds.new('w');s.world=W;W.use_nodes=True;n=next(x for x in W.node_tree.nodes if x.type=='BACKGROUND');n.inputs[0].default_value=(.8,.82,.85,1);n.inputs[1].default_value=.7
l=bpy.data.lights.new('s','SUN');l.energy=2.2;q=bpy.data.objects.new('s',l);s.collection.objects.link(q);q.rotation_euler=(math.radians(50),0,math.radians(30))
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co;c.type='ORTHO'
s.render.resolution_x=s.render.resolution_y=700
V={'face':((0,0,.87),0,.26),'back':((0,0,.82),180,.46),'front':((0,0,.5),20,1.06),'hand':((.255,-.03,.5),60,.2),'shoulder':((.09,0,.7),35,.24),'skirt':((0,0,.34),0,.44),'knee':((.075,-.01,.085),30,.2),'face34':((0,0,.87),50,.26)}
for k in sys.argv[sys.argv.index('--')+1:]:
    t,az,z=V[k];a=math.radians(az);d=Vector((math.sin(a),-math.cos(a),.08)).normalized();co.location=Vector(t)+d*3;co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();c.ortho_scale=z
    s.render.filepath=S+f'w_{k}.png';bpy.ops.render.render(write_still=True)
