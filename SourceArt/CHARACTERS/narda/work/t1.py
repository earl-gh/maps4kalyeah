import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from skirt import *
import n
a,b=opn('m0.blend');s=Skirt(a,b);print('OUT radii',s.R,'legs',len(s.legs),'cloth',len(s.cloth))
clips=dict(Run=dict(loop=True,wind=(0,1.6,0)),Walk=dict(loop=True,wind=(0,.8,0)),StrafeL=dict(loop=True),CrouchWalk=dict(loop=True),Jump={},Slide={},Piko_BlinkDepart={},Ult_BatoPik_RunCastWave=dict(wind=(0,1.6,0)),Knockout={},SlideJump={})
ck=Check(s)
def rep(tag):
    for c in clips:
        f0,f1=act(c);R=[]
        for f in range(f0,f1+1):bpy.context.scene.frame_set(f);R.append(ck.frame())
        R=np.array(R);print('OUT',tag,c,'leg tris in cloth mean',R[:,0].mean().round(1),'max',int(R[:,0].max()),'hem above mid thigh max',R[:,1].max().round(3))
t=time.time();rep('before');print('OUT t',time.time()-t)
hidemesh(True);t=time.time()
for c,k in clips.items():s.run(c,**k)
print('OUT solve',round(time.time()-t,1));hidemesh(False)
rep('after');bpy.ops.wm.save_as_mainfile(filepath=N+'/work/t1.blend')
