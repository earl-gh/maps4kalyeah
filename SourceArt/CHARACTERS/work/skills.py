import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
import glob,re,json
h=sys.argv[-1]
GEN=re.compile('Crouch_|CrouchE|CrouchI|CrouchS|CrouchW|Fall|Idle$|Jump|Knockout|Land$|Reload|_Run|_Shoot|Slide|Strafe|_Walk|Target|Showcase|Slingshot|Prop|Witness|_Air|_Crouch')
seen=set()
for f in sorted(glob.glob(f'{R}/repo/characters/{h}/source/*.blend')):
    if 'Props_VFX' in f:continue
    bpy.ops.wm.open_mainfile(filepath=f,load_ui=False,use_scripts=False)
    a=bpy.data.objects.get(h+'_Armature')
    names=[x.name for x in bpy.data.actions if x.name.startswith('AN_'+h) and not GEN.search(x.name.replace('AN_'+h,'')) and x.name not in seen and not x.name[-1].isdigit()]
    if 'Karding' in h:names=[n for n in names if n!='x']
    if not names:continue
    from fixtex import fix;fix(R)
    s=bpy.data.scenes.new('rv');bpy.context.window.scene=s
    keep=[o for o in bpy.data.objects if o==a or (o.parent==a and 'LOD0' in o.name)]
    for o in keep:s.collection.objects.link(o);o.hide_render=False;o.hide_viewport=False
    co=studio(300,340);s.render.fps=30;a.location=(0,0,0);a.rotation_euler=(0,0,0)
    for n in names:
        seen.add(n);act=bpy.data.actions[n]
        for b in a.pose.bones:b.matrix_basis.identity()
        a.animation_data_create();a.animation_data.use_nla=False;a.animation_data.action=act
        sl=[x for x in act.slots if x.target_id_type=='OBJECT'];a.animation_data.action_slot=sl[0] if sl else None
        f0,f1=[int(v) for v in act.frame_range];s.frame_start,s.frame_end=f0,f1
        # speeds of the hands, hips and head: shows hold, snap and dead frames
        T=[]
        for fr in range(f0,f1+1):
            s.frame_set(fr);T.append([list(a.matrix_world@a.pose.bones[q].head) for q in('hand_r','hand_l','pelvis','head','ball_l','ball_r')])
        T=np.array(T);V=np.linalg.norm(np.diff(T,axis=0),axis=2)*30*1.3
        pk=int(V[:,:2].max(1).argmax())
        print('OUT',json.dumps(dict(clip=n,len=f1-f0+1,handpeak=round(float(V[:,:2].max()),1),peakframe=f0+pk,hiptravel=round(float(np.ptp(T[:,2],axis=0).max()*1.3),3),still=int((V.max(1)<.03).sum()),startspeed=round(float(V[0].max()),2),endspeed=round(float(V[-1].max()),2),lowfoot=round(float(T[:,4:,2].min()*130),1),gap=round(float(np.linalg.norm(T[-1]-T[0],axis=1).max()*130),1))))
        cx=T[:,2].mean(0)
        for k,fr in enumerate(np.linspace(f0,f1,6).round().astype(int)):
            s.frame_set(int(fr));c=Vector((cx[0],cx[1],.5));cam(co,c+Vector((1.25,-2.1,.35)),c,30);shot(f'{R}/out/skill/{h}__{n.replace("AN_"+h+"_","")}__{k}_f{fr}.png')
