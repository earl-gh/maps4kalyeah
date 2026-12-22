# Plays the finished skill scenes (Narda, Jumong, Karding) through their own cameras.
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
import glob
h,f=sys.argv[-2],sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=f'{R}/repo/characters/{h}/source/{f}.blend',load_ui=False,use_scripts=False);s=bpy.context.scene
from fixtex import fix;fix(R)
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=400,225,100;s.eevee.taa_render_samples=16;s.timeline_markers.clear();s.render.use_sequencer=False;s.use_nodes=False if hasattr(s,'use_nodes') else None
C=[c for c in bpy.data.objects if c.type=='CAMERA'];C.sort(key=lambda c:'Hero' not in c.name and 'Showcase' not in c.name)
for j,c in enumerate(C[:2]):
    s.camera=c
    for fr in np.linspace(s.frame_start,s.frame_end,16 if j==0 else 8).round().astype(int):
        s.frame_set(int(fr));shot(f'{R}/out/skill/SHOW_{f}__{j}{c.name[4:]}__{fr:03d}.png')
print('OUT',f,[c.name for c in C],s.view_settings.view_transform)
