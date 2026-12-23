# rend.py -- posed.npz out_folder w h part parts [fast]   (X: pictures x points x 3, cam: from, to, fov)
import bpy,sys,math,os,numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];K=np.load('kid.npz');P=np.load(a[0]);out=a[1];w,h,part,parts=map(int,a[2:6]);fast=len(a)>6;os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='BLENDER_EEVEE';s.render.resolution_x,s.render.resolution_y=w,h;s.view_settings.view_transform='Standard';s.eevee.taa_render_samples=6 if fast else 12
F=[[int(i) for i in f if i>=0] for f in K['F']]+[[int(i) for i in f if i>=0] for f in K['caps']]
me=bpy.data.meshes.new('kid');me.from_pydata(K['V'].tolist(),[],F);ob=bpy.data.objects.new('kid',me);s.collection.objects.link(ob);ob.scale=(.01,)*3
ca=me.color_attributes.new('c','FLOAT_COLOR','CORNER');cc=K['C'][np.concatenate(F)]*(1.9 if fast else 1);ca.data.foreach_set('color',np.c_[cc,np.ones(len(cc))].astype('f4').ravel());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
if 0:m=ob.modifiers.new('s','SUBSURF');m.levels=m.render_levels=1
m=bpy.data.materials.new('m');m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');c=nt.nodes.new('ShaderNodeVertexColor');c.layer_name='c';nt.links.new(c.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.45;me.materials.append(m)
W=bpy.data.worlds.new('w');s.world=W;W.use_nodes=True;n=next(x for x in W.node_tree.nodes if x.type=='BACKGROUND');n.inputs[0].default_value=(.35,.42,.52,1);n.inputs[1].default_value=.5
for rx,rz,e in((50,-35,2.2),(60,150,1.0)):
    l=bpy.data.lights.new('s','SUN');l.energy=e;l.angle=.15;o=bpy.data.objects.new('s',l);s.collection.objects.link(o);o.rotation_euler=(math.radians(rx),0,math.radians(rz))
g=bpy.data.meshes.new('g');g.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);go=bpy.data.objects.new('g',g);s.collection.objects.link(go);gm=bpy.data.materials.new('g');gm.use_nodes=True;nt=gm.node_tree;q=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');ch=nt.nodes.new('ShaderNodeTexChecker');ch.inputs['Scale'].default_value=2;ch.inputs['Color1'].default_value=(.13,.15,.17,1);ch.inputs['Color2'].default_value=(.10,.115,.13,1);gc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(gc.outputs['Object'],ch.inputs['Vector']);nt.links.new(ch.outputs[0],q.inputs['Base Color']);q.inputs['Roughness'].default_value=.95;g.materials.append(gm)
cd=bpy.data.cameras.new('c');cd.sensor_fit='VERTICAL';co=bpy.data.objects.new('c',cd);s.collection.objects.link(co);s.camera=co
if fast:
    s.render.engine='BLENDER_WORKBENCH';d=s.display.shading;d.light='STUDIO';d.color_type='VERTEX';d.show_shadows=True;d.shadow_intensity=.45;d.show_cavity=True;s.display.render_aa='5';d.background_type='VIEWPORT';d.background_color=(.30,.36,.44)
    ga=g.color_attributes.new('c','FLOAT_COLOR','CORNER');ga.data.foreach_set('color',[.16,.18,.20,1]*4)
    gv=[(x,y,.002) for x in np.arange(-14,14,.5) for y in np.arange(-14,14,.5) if (int(round(x*2))+int(round(y*2)))%2==0];vv=[(x+a_,y+b_,.002) for x,y,_ in gv for a_,b_ in((0,0),(.5,0),(.5,.5),(0,.5))];t=bpy.data.meshes.new('t');t.from_pydata(vv,[],[tuple(range(4*k,4*k+4)) for k in range(len(gv))]);tc=t.color_attributes.new('c','FLOAT_COLOR','CORNER');tc.data.foreach_set('color',[.115,.13,.15,1]*len(vv));s.collection.objects.link(bpy.data.objects.new('t',t));pass
for i in range(part,len(P['cam']),parts):
    if 'trail' in P.files:
        q=P['trail'][P['pose'][i]][0]/100;w_=np.linalg.norm(q[-1,1]-q[-1,0])
        if 'TR' not in globals():
            TM=bpy.data.meshes.new('tr');TM.from_pydata([(0,0,-9)]*32,[],[(2*k_,2*k_+1,2*k_+3,2*k_+2) for k_ in range(15)]);kk=TM.color_attributes.new('c','FLOAT_COLOR','CORNER');kk.data.foreach_set('color',[1.,.62,.12,1]*60);TR=bpy.data.objects.new('tr',TM);s.collection.objects.link(TR)
        TM.vertices.foreach_set('co',(q if w_>.005 else q*0-9).astype('f4').ravel());TM.update()
    if 'PV' in P.files:
        if 'PO' not in globals():
            PFl=[[int(x) for x in f if x>=0] for f in P['PF']];PM=bpy.data.meshes.new('pr');PM.from_pydata(P['PV'][0].tolist(),[],PFl);PO=bpy.data.objects.new('pr',PM);PO.scale=(.01,)*3;s.collection.objects.link(PO);kk=PM.color_attributes.new('c','FLOAT_COLOR','CORNER');cq=np.repeat(P['PC'],[len(f) for f in PFl],0);kk.data.foreach_set('color',np.c_[cq,np.ones(len(cq))].astype('f4').ravel());PM.materials.append(m)
        PM.vertices.foreach_set('co',P['PV'][P['pose'][i]].astype('f4').ravel());PM.update()
    c=P['cam'][i];me.vertices.foreach_set('co',P['X'][P['pose'][i]].astype('f4').ravel());me.update();cd.angle=math.radians(c[6]);co.location=c[:3]/100;co.rotation_euler=(Vector(c[3:6])-Vector(c[:3])).to_track_quat('-Z','Y').to_euler();s.render.filepath=os.path.abspath(f'{out}/{i:04d}.png');bpy.ops.render.render(write_still=True)
print('OUT',part,'done')
