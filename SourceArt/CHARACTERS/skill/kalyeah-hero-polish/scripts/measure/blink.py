# Close-up pictures of the eyes at 0, 50 and 100 percent blink. Run: HEROES=folder OUT=folder blender -b -P blink.py -- C01_Narda
import bpy,sys,os,numpy as np,glob
c=sys.argv[-1]; H=os.environ['HEROES'].rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{H}characters/{c}/exports/{c}_Unity.fbx',use_anim=False)
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for o in bpy.data.objects:
    if o.type=='MESH' and not(o.name.endswith('LOD0') and not o.name.startswith('SM_')): o.hide_render=True
b=[o for o in bpy.data.objects if o.name.endswith('LOD0') and not o.name.startswith('SM_')][0]
M=np.array(b.matrix_world); P=np.array([v.co for v in b.data.vertices])@M[:3,:3].T+M[:3,3]; u=np.ptp(P[:,2])/130
K=b.data.shape_keys.key_blocks; d=[(np.array([v.co for v in k.data])@M[:3,:3].T+M[:3,3]-P) for k in K[1:]]; m=np.any([np.linalg.norm(x,axis=1)>.02*u for x in d],axis=0); ce=np.median(P[m],axis=0)
W=np.array(A.matrix_world); hb={k.name:(W@np.append(np.array(k.head_local),1))[:3] for k in A.data.bones}; f=-1 if hb['ball_l'][1]<hb['foot_l'][1] else 1
t=[x for x in glob.glob(f'{H}characters/{c}/**/*.png',recursive=True) if any(s in x.lower() for s in(c.lower()+'_albedo','basecolor','_bc','diffuse','_d.'))]; t=sorted(t,key=len)
print('TEX',t[:2])
mt=bpy.data.materials.new('m'); mt.use_nodes=True; n=mt.node_tree.nodes; n.clear(); e=n.new('ShaderNodeEmission'); o=n.new('ShaderNodeOutputMaterial'); i=n.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.abspath(t[0])); mt.node_tree.links.new(i.outputs[0],e.inputs[0]); mt.node_tree.links.new(e.outputs[0],o.inputs[0])
b.data.materials.clear(); b.data.materials.append(mt)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=17*u; co=bpy.data.objects.new('c',cam); bpy.context.scene.collection.objects.link(co); co.location=(ce[0],ce[1]+f*60*u,ce[2]-1*u); co.rotation_euler=(np.pi/2,0,0 if f<0 else np.pi); cam.clip_end=1e5
s=bpy.context.scene; s.camera=co; s.render.engine='CYCLES'; s.cycles.samples=8; s.cycles.use_denoising=False; s.render.resolution_x=s.render.resolution_y=300; s.view_settings.view_transform='Standard'; s.render.threads_mode='FIXED'; s.render.threads=1
for j,v in enumerate((0,.5,1)):
    for k in K[1:]: k.value=v
    s.render.filepath=os.path.abspath(os.path.join(os.environ.get('OUT','.'),f'blink_{c}_{j}.png')); bpy.ops.render.render(write_still=True)
print('OK',c)
