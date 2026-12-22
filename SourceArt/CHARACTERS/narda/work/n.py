import sys,os,math,json,time
sys.path.insert(0,'/opt/kalyeah-hero-study/work')
import rl
from rl import *
N='/opt/kalyeah-hero-study/narda'
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
A=B=None
def opn(f):
    global A,B
    bpy.ops.wm.open_mainfile(filepath=f if f.startswith('/') else f'{N}/work/{f}',load_ui=False,use_scripts=False)
    for i in bpy.data.images:
        g=N+'/proptex/'+os.path.basename(i.filepath.replace(chr(92),'/'))
        if 'proptex' not in i.filepath and os.path.isfile(g):i.filepath=g;i.reload()
    A=bpy.data.objects['C01_Narda_Armature'];B=bpy.data.objects['C01_Narda_LOD0'];return A,B
def act(n,o=None):
    o=o or A;a=bpy.data.actions[n if n.startswith('AN_') else 'AN_C01_Narda_'+n]
    for b in o.pose.bones:b.matrix_basis.identity()
    if not o.animation_data:o.animation_data_create()
    o.animation_data.use_nla=False;o.animation_data.action=a
    sl=[s for s in a.slots if s.target_id_type=='OBJECT'];o.animation_data.action_slot=sl[0]
    return [int(v) for v in a.frame_range]
def plainmat():
    """Plain review material from the four real maps, without the skill effect nodes."""
    m=bpy.data.materials.new('MAT_review');m.use_nodes=True;nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    def tx(k,cs):
        t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(f'{TEX}/T_C01_Narda_{k}.png',check_existing=True);t.image.colorspace_settings.name=cs;return t
    c=tx('Albedo','sRGB');nt.links.new(c.outputs[0],p.inputs['Base Color'])
    n=tx('Normal','Non-Color');nm=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(n.outputs[0],nm.inputs['Color']);nt.links.new(nm.outputs[0],p.inputs['Normal'])
    p.inputs['Roughness'].default_value=.85;p.inputs['Metallic'].default_value=0
    m.use_backface_culling=False
    return m
TEX=N+'/tex' if os.path.exists(N+'/tex') and not os.environ.get('OLDTEX') else N+'/src'
def review(w=400,h=480,skin=True):
    """Studio in the current scene, only the body, rope and chosen props shown."""
    if skin:
        B.data.materials.clear();B.data.materials.append(plainmat())
    for o in bpy.data.objects:
        if o.type=='MESH':o.hide_render=('LOD0' not in o.name) or 'Piko' in o.name
    return studio(w,h)
def fast():
    "Workbench for motion checks: many times faster than EEVEE. Final pictures use EEVEE."
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';d=s.display.shading
    d.light='STUDIO';d.color_type='TEXTURE';d.show_shadows=True;d.shadow_intensity=.35;d.show_cavity=True;d.show_backface_culling=False
    s.display.render_aa='5'
    m=B.data.materials[0];m.node_tree.nodes.active=next(n for n in m.node_tree.nodes if n.type=='TEX_IMAGE')
def frames(co,clip,frs,views,dist=2.6,z=.5,fov=30,out=None,tag=''):
    """Pictures of one clip: views are azimuth degrees; camera follows the hips sideways only."""
    f0,f1=act(clip);P=[]
    for az in views:
        for f in frs(f0,f1):
            bpy.context.scene.frame_set(int(f));h=A.pose.bones['pelvis'].head
            a=math.radians(az);t=Vector((h.x,h.y,z));cam(co,t+Vector((math.sin(a),-math.cos(a),.12))*dist,t,fov)
            p=f'{N}/out/_{tag}{clip}_{az}_{int(f)}.png';shot(p);P.append(p)
    return P
def jsheet(paths,cols,out):
    sheet(paths,cols,out)
    for p in paths:
        try:os.remove(p)
        except OSError:pass
def skinned(o=None):
    o=o or B;d=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=d.to_mesh();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);d.to_mesh_clear();return v.reshape(-1,3)
