# blender -b -P hv.py -- in.npz out.png view(ax,ay,az;ux,uy,uz)...   npz: V,F(quads or tris -1), C optional
import bpy,sys,numpy as np,mathutils as mu
a=sys.argv[sys.argv.index('--')+1:];z=np.load(a[0]);V,F=z['V'],z['F'];VW=[[ [float(x) for x in q.split(',')] for q in v.split(';')] for v in a[2:]]
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;ex=[k for k in z.files if k[0]=='X'];objs=[(V,F,(.80,.62,.52))]+[(z[k],z['T'+k[1:]],(.55,.25,.10)) for k in ex]
n=len(VW);cx=0
for v,f,c in objs:
    m=bpy.data.meshes.new('m');m.from_pydata(v.tolist(),[],[[int(i) for i in t if i>=0] for t in f]);m.shade_smooth();o=bpy.data.objects.new('o',m);S.collection.objects.link(o);o.shadow_terminator_shading_offset=.35;o.shadow_terminator_geometry_offset=.6;mt=bpy.data.materials.new('x');mt.use_nodes=True;b=mt.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=.7;m.materials.append(mt)
S.render.engine='CYCLES';S.cycles.samples=8;S.cycles.use_denoising=False;S.cycles.max_bounces=2;S.render.threads_mode='FIXED';S.render.threads=4;w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.58,.62,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
L=bpy.data.lights.new('l','SUN');L.energy=3.2;L.angle=.15;LO=bpy.data.objects.new('l',L);S.collection.objects.link(LO);S.view_settings.view_transform='Standard'
W=520;S.render.resolution_x=W;S.render.resolution_y=W;ce=z['ce'] if 'ce' in z.files else (V.max(0)+V.min(0))/2;sz=float(z['sz']) if 'sz' in z.files else (V.max(0)-V.min(0)).max()*1.05;cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=sz;cam=bpy.data.objects.new('c',cd);S.collection.objects.link(cam);S.camera=cam;cd.clip_end=500
from PIL import Image
ims=[]
for d,u in VW:
    d=mu.Vector(d).normalized();u=mu.Vector(u);x=u.cross(d).normalized();y=d.cross(x);R=mu.Matrix((x,y,d)).transposed();cam.matrix_world=mu.Matrix.Translation(mu.Vector(ce)+d*100)@R.to_4x4();LO.matrix_world=mu.Matrix((x,y,d)).transposed().to_4x4()@mu.Euler((-.75,.55,0)).to_matrix().to_4x4();S.render.filepath='__WORK__/n43/_hv'+__import__('os').environ.get('TAG','')+'.png';bpy.ops.render.render(write_still=True);ims.append(Image.open(S.render.filepath).convert('RGB').copy())
c=min(4,len(ims));o=Image.new('RGB',(W*c,W*((len(ims)+c-1)//c)))
for i,m in enumerate(ims):o.paste(m,(i%c*W,i//c*W))
o.save(a[1])
