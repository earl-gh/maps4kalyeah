# Effect pictures: her real clips, real sizes, game camera, five backgrounds.
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from fxb import *
import bg
from bg import setbg,B as BGS
a,b=opn('m2.blend');co=review(400,225);s=bpy.context.scene;s.eevee.taa_render_samples=8
for o in s.objects:
    if o.name in('ground',):o.data.transform(Matrix.Identity(4))
root=bpy.data.objects.new('root',None);s.collection.objects.link(root);a.parent=root;root.scale=(1.3,)*3
sl=bpy.data.objects.get('ArmSling')
T=[('piko',piko,'Piko_Throw',(.12,.36,.62,.98)),('hop',piko,'Piko_BlinkArrive',(1.04,1.18,1.4)),('flick',flick,'PitikBulag_FlickL',(.1,.45,.80,.88,1.0)),('duel',duel,'Ult_BatoPik_CastWave',(.2,.5,1.2))]
P=[];mx=0
for (nm,fn,cl,ts),k in zip(T,('Branch1896','Branch2026','Blend','Fiesta')):
    setbg(k);act(cl);f1=bpy.data.actions['AN_C01_Narda_'+cl].frame_end
    for t in ts:
        y=-6 if nm=='hop' else 0;root.location=(0,y,0);f=1+(t-1)*30+5 if nm=='hop' else 9+t*30;s.frame_set(int(min(f,f1)));pos=(1.5,2.7,1.75) if nm!='duel' else (.45,4.6,2.6);cam(co,pos,(.0,-3.6,.55),56);C,st=fn(t,pos);mx=max(mx,show(C));p=f'{N}/out/_fx{len(P)}.png';shot(p);P.append(p)
# the same three moments on every background, from the normal game camera
for k in BGS:
    setbg(k)
    for nm,fn,cl,t in(('piko',piko,'Piko_Throw',.7),('flick',flick,'PitikBulag_FlickL',.89),('duel',duel,'Ult_BatoPik_CastWave',1.2)):
        root.location=(0,0,0);act(cl);s.frame_set(20);pos=(.45,2.4,1.35);cam(co,pos,(.1,-6,.7),56);mx=max(mx,show(fn(t,pos)[0]));p=f'{N}/out/_fx{len(P)}.png';shot(p);P.append(p)
jsheet(P[:15],5,N+'/out/fx_time.jpg');jsheet(P[15:],3,N+'/out/fx_bg.jpg');print('OUT most triangles on screen for one skill',mx,'materials 1')
# files for the game: still meshes and the timing recipe
clear();cam0=(0,20,1.2);R_={}
def out(name,C,note):
    show(C);Q=[o for o in bpy.data.objects if o.get('fx')]
    for o in Q:
        ca=o.data.color_attributes.new('Color','BYTE_COLOR','CORNER')
        for d in ca.data:d.color=o.color
    with bpy.context.temp_override(active_object=Q[0],object=Q[0],selected_objects=Q,selected_editable_objects=Q):
        bpy.ops.object.join()
    o=Q[0];o.name=name;o['keep']=1;del o['fx'];t=sum(len(p.vertices)-2 for p in o.data.polygons);R_[name]=dict(triangles=t,note=note);return o
O=[out('SM_FX_Narda_PikoCourt',[c for c in piko(.9,cam0)[0] if c[0]=='court'],'lands .35 s after the toss, draws in .32 s, gone by 1.7 s'),out('SM_FX_Narda_HopPop',[c for c in piko(1.12,cam0,0)[0] if c[0]!='court'][:13],'at 1.0 s, at both ends, .45 s long'),out('SM_FX_Narda_FlickSpark',flick(.6,cam0)[0],'curves .35 s after the flick'),out('SM_FX_Narda_FlickBurst',flick(.95,cam0)[0],'.5 s after rounding the corner, .4 s long, blinds 1.5 s'),out('SM_FX_Narda_DuelRing',[c for c in duel(2,cam0)[0] if c[0] in('ring','flag')],'draws in .4 s, flags follow, stays up to 10 s')]+[out('SM_FX_Narda_Hand_'+h.title(),[(h,Matrix(),.62,.62,WH,1,1)],'over the player head, .62 m') for h in('rock','paper','scissors')]
os.makedirs(N+'/final',exist_ok=True)
for o in s.objects:o.select_set(False)
for o in O:o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=O[0];bpy.ops.export_scene.fbx(filepath=N+'/final/FX_C01_Narda.fbx',use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_ALL',colors_type='SRGB')
import shutil;shutil.copy(N+'/fx/T_FX_Narda_Sheet.png',N+'/final/T_FX_Narda_Sheet.png');json.dump(R_,open(N+'/final/FX_C01_Narda_recipe.json','w'),indent=1);print('OUT',R_)
