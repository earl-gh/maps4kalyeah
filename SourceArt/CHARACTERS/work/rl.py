import bpy,sys,os,math,json
import numpy as np
from mathutils import Vector,Matrix
R='/opt/kalyeah-hero-study'
def load(h,fbx=None,tex=None,lod=0):
    global _src
    _src=None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx or f'{R}/repo/characters/{h}/exports/{h}_Unity.fbx')
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    body=None
    for o in list(bpy.data.objects):
        if o.type=='MESH':
            if f'LOD{lod}' not in o.name: bpy.data.objects.remove(o);continue
            if o.name.startswith(h): body=o
    tex=tex or f'{R}/repo/characters/{h}/textures/T_{h}_Albedo.png'
    m=bpy.data.materials.new('hero');m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value=.85
    if os.path.exists(tex):
        t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(tex);nt.links.new(t.outputs[0],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(.55,.5,.46,1)
    body.data.materials.clear();body.data.materials.append(m)
    return a,body
def anim(a,f):
    old=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=f)
    n=[o for o in bpy.data.objects if o not in old];x=[o for o in n if o.type=='ARMATURE'][0]
    act=x.animation_data.action;slot=x.animation_data.action_slot
    if not a.animation_data:a.animation_data_create()
    a.animation_data.action=act;a.animation_data.action_slot=slot
    for o in n:bpy.data.objects.remove(o)
    return [int(v) for v in act.frame_range]
def studio(w=480,h=600,bg=(.42,.45,.5),strength=1.0,sun=3.0,suncol=(1,.95,.88)):
    s=bpy.context.scene;s.render.engine='BLENDER_EEVEE';s.render.resolution_x=w;s.render.resolution_y=h
    s.view_settings.view_transform='Standard'
    try:s.eevee.taa_render_samples=16
    except Exception:pass
    W=bpy.data.worlds.new('w');s.world=W;W.use_nodes=True;n=next(x for x in W.node_tree.nodes if x.type=='BACKGROUND');n.inputs[0].default_value=(*bg,1);n.inputs[1].default_value=strength
    l=bpy.data.lights.new('s','SUN');l.energy=sun;l.color=suncol;l.angle=.1;o=bpy.data.objects.new('s',l);s.collection.objects.link(o);o.rotation_euler=(math.radians(50),0,math.radians(35))
    c=bpy.data.cameras.new('c');c.sensor_fit='VERTICAL';co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co
    me=bpy.data.meshes.new('g');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);g=bpy.data.objects.new('ground',me);s.collection.objects.link(g)
    gm=bpy.data.materials.new('gm');gm.use_nodes=True;next(n for n in gm.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.3,.3,.3,1);me.materials.append(gm)
    return co
def cam(co,pos,tgt,fov):
    co.data.angle=math.radians(fov);co.location=pos;co.rotation_euler=(Vector(tgt)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def orbit(co,az,dist,z=.5,fov=30,elev=5):
    a=math.radians(az);e=math.radians(elev);t=Vector((0,0,z));cam(co,t+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*dist,t,fov)
def shot(path):
    bpy.context.scene.render.filepath=path;bpy.context.scene.render.image_settings.file_format='PNG';bpy.ops.render.render(write_still=True)
def pix(path):
    i=bpy.data.images.load(path);w,h=i.size;a=np.empty(w*h*4,'f');i.pixels.foreach_get(a);bpy.data.images.remove(i);return a.reshape(h,w,4)
def sheet(paths,cols,out):
    A=[pix(p) for p in paths];h,w=A[0].shape[:2];rows=-(-len(A)//cols);S=np.ones((rows*h,cols*w,4),'f')
    for k,a in enumerate(A):
        r,c=divmod(k,cols);S[(rows-1-r)*h:(rows-r)*h,c*w:(c+1)*w]=a
    i=bpy.data.images.new('s',cols*w,rows*h);i.pixels.foreach_set(S.ravel());i.filepath_raw=out;i.file_format='PNG' if out.endswith('png') else 'JPEG';i.save()
_src=None
def anim(a,f):
    """Import a clip and keep its own armature as the source; pose() copies the full pose, including bones without keys."""
    global _src
    if _src: bpy.data.objects.remove(_src)
    old=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=f)
    n=[o for o in bpy.data.objects if o not in old];_src=[o for o in n if o.type=='ARMATURE'][0]
    for o in n:
        if o!=_src:bpy.data.objects.remove(o)
    _src.hide_render=True
    if a.animation_data:a.animation_data_clear()
    return [int(v) for v in _src.animation_data.action.frame_range]
def pose(a,fr,src=None):
    src=src or _src;bpy.context.scene.frame_set(int(fr),subframe=fr%1)
    k=a.matrix_world.inverted()@src.matrix_world;M={}
    for b in a.pose.bones:
        s=src.pose.bones.get(b.name);M[b.name]=(k@s.matrix) if s else None
    for b in a.pose.bones:
        p=b.parent
        if M[b.name] is None:
            b.matrix_basis.identity();M[b.name]=(M[p.name]@p.bone.matrix_local.inverted()@b.bone.matrix_local) if p else b.bone.matrix_local.copy();continue
        kw=dict(parent_matrix=M[p.name],parent_matrix_local=p.bone.matrix_local) if p else {}
        b.matrix_basis=b.bone.convert_local_to_pose(M[b.name],b.bone.matrix_local,invert=True,**kw)
    bpy.context.view_layer.update()
