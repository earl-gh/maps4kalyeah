# Rebuilds the Inggo, Jopay and Oriang effect meshes from their own builder scripts, saving only into my study folder.
import sys,os,importlib.util,bpy
h=sys.argv[-1];R='/opt/kalyeah-hero-study';short=h[4:].lower()
f=f'{R}/repo/characters/{h}/scripts/'+('build_inggo_vfx.py' if short=='inggo' else f'build_{short}_props_vfx.py')
sys.argv=sys.argv[:1];sp=importlib.util.spec_from_file_location('m',f);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
U=short.upper()
setattr(m,U+'_BLEND',f'{R}/repo/characters/{h}/source/{h}_Skills_Showcase.blend');m.OUT_BLEND=f'{R}/work/{h}_fx.blend'
setattr(m,f'ensure_{short}_textures',lambda *a,**k:None);m.run_mesh_census=lambda *a,**k:None
if short=='inggo':
    def prop(name,spec,col):
        if name=='SM_Prop_Kite':  # stand-in diamond: only its corner points are used, to place the tail
            me=bpy.data.meshes.new('kite');me.from_pydata([(x/20,y/50,z/20+.3) for x in range(-9,10) for y in(-1,0,1) for z in range(-9,10) if abs(x)+abs(z)<10],[],[]);n=bpy.data.objects.new(name+'_cp',me);col.objects.link(n);return n
        o=next((x for x in bpy.data.objects if x.type=='MESH' and x.name.startswith(name) and 'Reel' not in x.name.replace(name,'')),None)
        n=bpy.data.objects.new(name+'_cp',o.data.copy());n.matrix_world=o.matrix_world.copy() if name!='SM_Prop_Kite' else __import__('mathutils').Matrix();col.objects.link(n);return n
    m.import_and_audit_prop=prop
    def reel(spec,col):
        r=[]
        for q in 'ab':
            o=bpy.data.objects.new('reel'+q,None);col.objects.link(o);r.append(o)
        return r
    m.build_spinning_kite_reel_prop=reel
getattr(m,'build_inggo_vfx_review' if short=='inggo' else f'build_{short}_props_vfx_review')()
print('OUT',h,[(o.name,sum(len(p.vertices)-2 for p in o.data.polygons),[round(v,2) for v in o.dimensions]) for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('FX_') or o.name.startswith('SM_Prop_'))])
