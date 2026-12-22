import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from skbake import *
a,b=opn('m0.blend');s=Skirt(a,b)
clips=dict(Run=dict(loop=True,wind=(0,1.3,0)),Walk=dict(loop=True,wind=(0,.8,0)),StrafeL=dict(loop=True),CrouchWalk=dict(loop=True),Jump={},Slide={},Piko_BlinkDepart={},Ult_BatoPik_RunCastWave=dict(wind=(0,1.3,0)),Knockout={},SlideJump={})
t=time.time();runall(s,clips);print('OUT solve',round(time.time()-t,1));report(s,clips);bpy.ops.wm.save_as_mainfile(filepath=N+'/work/t1.blend')
