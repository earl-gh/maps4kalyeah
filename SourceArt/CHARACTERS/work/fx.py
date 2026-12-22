import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from bg import *
h=sys.argv[-1]
# effect: (scale to the doc size, height in meters)
F={'C06_Paeng':{'SM_FX_Paeng_GagambaWebWatch':(3,0),'SM_FX_Paeng_TumbangBurst':(1.5,0),'SM_FX_Paeng_CardboardDustRise':(1,0),'SM_Prop_BahayCardboardWall':(1,0)},
'C07_Kikay':{'SM_FX_Kikay_PogFlashBurst':(1,1),'SM_FX_Kikay_PlaneScoutWave':(4,0),'SM_FX_Kikay_GarterSnapRing':(1,.3)},
'C09_Manoy':{'SM_FX_Manoy_KarilingCrash':(1,0),'SM_FX_Manoy_RacerDustTrail':(1,0),'SM_FX_Manoy_TayaBuffOrbit':(1.3,.7)},
'C10_Tere':{'SM_FX_Tere_KwakTetherZone':(2,0),'SM_FX_Tere_SleepZzzHalo':(1.3,1.6),'SM_FX_Tere_TrumpoDizzyVortex':(2.5,0),'SM_FX_Tere_DizzyHeadSpiral':(1.3,1.35)},
'C11_Pamela':{'SM_FX_Pamela_HolensSpillField':(1.5,0),'SM_FX_Pamela_PatinteroTrapLine':(1,0),'SM_FX_Pamela_PatinteroWall':(1,0),'SM_FX_Pamela_BoatWakeRipple':(1.3,0)},
'C12_Domeng':{'SM_FX_Domeng_PulbosPerimeter':(4,0),'SM_FX_Domeng_PulbosCloudLobe':(1,.85),'SM_FX_Domeng_KabayoSlamBurst':(1,0),'SM_FX_Domeng_LubidYankBurst':(1,0)},
'C03_Inggo':{'FX_Inggo_RecoilGustRing':(1,.7),'FX_Inggo_WindSlipstreamRibbon':(1,1),'FX_Inggo_PaperScrapsCluster':(1,.8),'FX_Inggo_ThermalUpdraftSwirl':(1,0),'FX_Inggo_TargetMarkHalo':(1.3,1),'FX_Inggo_KiteBuntotTail':(1,2)},
'C04_Jopay':{'FX_Jopay_WaterSplashWave':(5/2.4,0),'FX_Jopay_WaterDropletArc':(5/2.4,.2),'FX_Jopay_CleanseAuraRing':(1.3,0),'FX_Jopay_RescueRipplePool':(1,0),'FX_Jopay_SiliTagBurst':(1,.9),'FX_Jopay_FreezeLockRing':(1.3,0)},
'C05_Oriang':{'FX_Oriang_JackstoneField':(2,0),'FX_Oriang_KadangClopEcho':(1,0),'FX_Oriang_LangitCloudPillar':(1,0),'FX_Oriang_JackSlowRing':(1.3,0)}}[h]
a,b=load(h);a.scale=a.scale*1.3;co=studio(400,225);s=bpy.context.scene
for o in s.collection.all_objects:
    if o.type=='MESH' and 'WaistRope' in o.name:o.hide_render=True
src=f'{R}/work/{h}_fx.blend' if h[:3] in('C03','C04','C05') else f'{R}/repo/characters/{h}/source/{h}_Props_VFX_Master.blend'
with bpy.data.libraries.load(src,link=False) as(fr,to):to.objects=[n for n in F if n in fr.objects]
O={o.name.split('.')[0]:o for o in to.objects if o};print('OUT',h,'missing',[n for n in F if n not in O])
for n,o in O.items():
    o.parent=None;s.collection.objects.link(o);sc,z=F[n];o.matrix_world=Matrix.Translation((0,-6.5,z))@Matrix.Rotation(math.pi if 'Wall' in n else 0,4,'Z')@Matrix.Scale(sc,4);o.hide_render=True;o.hide_viewport=False
a.location=(0,-7.1,0);a.rotation_euler=(0,0,math.pi)
for k in B:
    setbg(k);d,f=CAMS['hip'];cam(co,(.45,d,1.35),(.1,-6,.7),f)
    for n,o in O.items():o.hide_render=False;shot(f'{R}/out/fx/{h}__{n.split("_",2)[-1]}__{k}.png');o.hide_render=True
setbg('Branch1896')
for n,o in O.items():
    r=max(o.dimensions[:2])/2;o.hide_render=False;c=Vector((0,-6.5,min(1.2,o.dimensions.z/2)+F[n][1]*.5));cam(co,c+Vector((.6,max(2.2,r*1.9),max(.9,r*.8))),c,45);shot(f'{R}/out/fx/{h}__{n.split("_",2)[-1]}__xnear.png');o.hide_render=True
