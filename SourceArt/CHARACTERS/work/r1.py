import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
import tempfile
for h in sys.argv[sys.argv.index('--')+1:]:
    a,b=load(h);co=studio();P=[];s=bpy.context.scene
    def go(az,z=.5,d=2.3,fov=30,elev=5):
        orbit(co,az,d,z,fov,elev);p=f'{R}/out/_t{len(P)}.png';shot(p);P.append(p)
    for az in(0,90,180):go(az)
    go(20,.82,.95)
    import glob
    for c,fr in(('Run',(3,8,13)),('SlideLoop',(5,)),('CrouchIdle',(10,)),('Jump' if h!='C08_Karding' else 'TaguTaguan_Wrap',(16,))):
        f0,f1=anim(a,f'{R}/repo/characters/{h}/animations/AN_{h}_{c}.fbx')
        for f in fr:
            pose(a,f0+f)
            if c=='Run': go(90);
            else: go(60);
        go(180 if c!='SlideLoop' else 200)
    sheet(P,4,f'{R}/out/{h}_first.jpg')
