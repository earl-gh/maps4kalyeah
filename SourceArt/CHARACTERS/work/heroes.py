import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
H='C01_Narda C02_Jumong C03_Inggo C04_Jopay C05_Oriang C06_Paeng C07_Kikay C08_Karding C09_Manoy C10_Tere C11_Pamela C12_Domeng'.split()
for h in H:
    a,b=load(h);co=studio(420,560)
    P=a.pose.bones;W=lambda n:a.matrix_world@P[n].head
    for t,az in(('front',0),('side',90),('back',180)):orbit(co,az+(25 if t=='front' else 0),2.35,.5,27);shot(f'{R}/out/hero/{h}_{t}.png')
    hd=W('head')+Vector((0,0,.07));bpy.context.scene.render.resolution_y=420
    cam(co,hd+Vector((.22,-.75,.03)),hd,24);shot(f'{R}/out/hero/{h}_zface.png')
    k=W('hand_l');cam(co,k+Vector((.2,-.45,.22)),k,24);shot(f'{R}/out/hero/{h}_zhand.png')
    print('OUT',h)
