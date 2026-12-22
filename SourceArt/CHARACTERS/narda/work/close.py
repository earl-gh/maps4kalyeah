import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
f=argv[0] if argv else 'm0.blend';out=argv[1] if len(argv)>1 else 'close.jpg'
a,b=opn(f);co=review(520,520);act('Idle');bpy.context.scene.frame_set(1);P=[]
S=[((0,-.07,.885),0,.42,.02),((0,-.07,.885),40,.42,.02),((0,-.03,.87),90,.5,.02),((0,-.07,.885),0,.22,.0),((0,0,.86),180,.55,.05),((-.15,-.07,.47),-50,.32,.05),((.16,-.05,.48),50,.32,.05),((0,-.02,.53),20,.5,.1),((0,-.05,.62),0,.5,0),((.1,-.05,.05),40,.45,.25)]
for i,(t,az,d,e) in enumerate(S):
    r=math.radians(az);t=Vector(t);cam(co,t+Vector((math.sin(r),-math.cos(r),e*3)).normalized()*d*1.6,t,30);p=f'{N}/out/_cl{i}.png';shot(p);P.append(p)
jsheet(P,5,N+'/out/'+out)
