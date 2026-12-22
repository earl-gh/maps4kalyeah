# Same cameras for before and after: fin.py -- old | new
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import bg
from bg import setbg,B as BGS
w=argv[0];TEXD=N+('/src' if w=='old' else '/tex')
import n;n.TEX=TEXD
a,b=opn('m0.blend' if w=='old' else 'm2.blend');co=review(480,480);s=bpy.context.scene;P=[]
def go(name):P.append(name);shot(f'{N}/out/_{w}_{name}.png')
act('Idle');s.frame_set(1)
for i,(t,az,d,e) in enumerate((((0,-.07,.885),0,.42,.02),((0,-.07,.885),42,.42,.02),((0,0,.86),180,.55,.05),((.215,-.05,.47),60,.30,.05),((-.215,-.05,.47),-60,.30,.05),((0,-.02,.54),25,.42,.12),((0,0,.5),0,1.15,.05),((0,0,.5),140,1.15,.05))):
    r=math.radians(az);t=Vector(t);cam(co,t+Vector((math.sin(r),-math.cos(r),e*3)).normalized()*d*1.9,t,30);go(f'c{i}')
# bends that used to break: arm up, wrist turned, elbow and knee bent
import importlib.util
sp=importlib.util.spec_from_file_location('st','/opt/kalyeah-hero-study/work/stress.py');st=importlib.util.module_from_spec(sp);sp.loader.exec_module(st)
import rig as RG
for nm,az,fr in(('wrist',35,0),('armup',0,0)):
    a.animation_data_clear();st.reset(a)
    if nm=='wrist':
        for q in'lr':
            d=(a.pose.bones['hand_'+q].head-a.pose.bones['lowerarm_'+q].head).normalized();st.rot(a,'hand_'+q,d,85)
            if w=='new':
                pq=a.pose.bones['hand_'+q].matrix_basis.to_quaternion();an=math.degrees(2*math.atan2(pq.y,pq.w))
                for n_,k in(('lowerarm_twist_01_',.62),('lowerarm_twist_02_',.3)):a.pose.bones[n_+q].rotation_quaternion=Matrix.Rotation(math.radians(an*k),3,'Y').to_quaternion()
        bpy.context.view_layer.update();cam(co,Vector((.55,-.62,.62)),Vector((.2,0,.56)),30)
    else:st.P_armup(a);cam(co,Vector((0,-1.9,.75)),Vector((0,0,.72)),30)
    go(nm)
# clips side by side
s.render.resolution_x,s.render.resolution_y=300,360
CL=[('Run',90),('Run',160),('Walk',60),('CrouchWalk',60),('Slide',75),('Jump',60),('ShootRelease',60),('Piko_Throw',50),('PitikBulag_FlickL',30),('Ult_BatoPik_CastWave',50),('Knockout',60),('Reload',30)]
if w=='new':CL+=[('RunBack',60),('RunStrafeL',20),('RunBoost',90),('Splitter_Plant',60),('Splitter_Pull',60),('Piko_BlinkArrive',60)]
for c,az in CL:
    f0,f1=act(c);f1=int(bpy.data.actions['AN_C01_Narda_'+c].frame_range[1]);hid=[o for o in s.objects if 'Slingshot' in o.name and c.startswith('Splitter') and not o.hide_render]
    for o in hid:o.hide_render=True
    for i,f in enumerate(np.linspace(f0,f1-1 if c in('Run','Walk','CrouchWalk','RunBack','RunBoost','RunStrafeL') else f1,7).round()):
        s.frame_set(int(f));h=a.pose.bones['pelvis'].head;r=math.radians(az);t=Vector((h.x,h.y,.5));cam(co,t+Vector((math.sin(r),-math.cos(r),.12))*2.6,t,30);go(f'k_{c}_{az}_{i}')
    for o in hid:o.hide_render=False
# in the game cameras on every background
s.render.resolution_x,s.render.resolution_y=480,270;root=bpy.data.objects.new('root',None);s.collection.objects.link(root);a.parent=root;root.scale=(1.3,)*3
act('Run');s.frame_set(9)
for k in BGS:
    setbg(k);root.rotation_euler=(0,0,0);root.location=(0,0,0);cam(co,(.45,2.4,1.35),(.1,-6,.7),56);go(f'g_{k}');root.location=(0,-7,0);root.rotation_euler=(0,0,math.pi*.88);cam(co,(.3,-3.2,1.2),(0,-7,.65),40);go(f'e_{k}')
print('OUT',w,len(P),'pictures')
