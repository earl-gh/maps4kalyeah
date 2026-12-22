import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
import random
def mat(n,c,e=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=.9
    if e:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=e
    return m
def box(x,y,z,sx,sy,sz,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.scale=(sx,sy,sz);o.data.materials.append(m);o['bg']=1
# sky, sky strength, sun, sun color, ground, wall colors, accents
B={'Branch1896':((.75,.62,.45),.8,3.2,(1,.82,.6),(.34,.27,.2),[(.36,.2,.11),(.6,.48,.33),(.45,.3,.18)],[(.2,.12,.07)]),
'Branch2026':((.45,.55,.68),.8,2.2,(.85,.92,1),(.25,.27,.3),[(.4,.45,.5),(.28,.33,.4),(.5,.52,.53)],[(.1,.55,.6),(.7,.15,.2)]),
'Blend':((.62,.74,.8),.9,3,(1,.95,.85),(.36,.33,.27),[(.55,.6,.48),(.7,.62,.45),(.4,.5,.35)],[(.7,.2,.12)]),
'Fiesta':((.72,.76,.78),1,1.8,(1,.97,.92),(.4,.37,.34),[(.8,.3,.35),(.9,.7,.15),(.25,.5,.65),(.75,.35,.6)],[(.9,.1,.15),(.1,.6,.3),(.95,.8,.1),(.15,.3,.8),(.9,.3,.6)]),
'Vacation':((.45,.72,.92),.8,2.4,(1,.97,.88),(.62,.52,.36),[(.62,.47,.27),(.5,.38,.2)],[(.05,.55,.62)])}
def setbg(k):
    for o in [o for o in bpy.data.objects if o.get('bg')]:bpy.data.objects.remove(o)
    sky,ss,sun,sc,gr,W,A=B[k];s=bpy.context.scene
    n=next(x for x in s.world.node_tree.nodes if x.type=='BACKGROUND');n.inputs[0].default_value=(*sky,1);n.inputs[1].default_value=ss
    L=bpy.data.objects['s'].data;L.energy=sun;L.color=sc
    bpy.data.objects['ground'].data.materials[0]=mat('g',gr)
    r=random.Random(4);wm=[mat('w',c) for c in W];am=[mat('a',c) for c in A]
    # hero faces -Y and the camera is behind at +Y, so the street runs toward -Y
    if k=='Vacation':
        box(0,-24,.03,60,20,.02,am[0])
        for x in(-5,5):box(x,-9,1.2,2.6,2.6,2.4,wm[0]);box(x,-9,2.7,3.4,3.4,.5,wm[1])
    else:
        for i in range(8):
            for x in(-1,1):
                h=r.uniform(3.5,6);box(x*5,-1-3*i,h/2,3,2.9,h,r.choice(wm))
                box(x*3.45,-1-3*i,1.1,.1,1,2,r.choice(am));box(x*3.45,-1-3*i,3,.12,1.1,1,r.choice(am))
        box(0,-25,3,12,1,6,wm[0])
    if k=='Fiesta':
        for j in range(5):
            for i in range(16):box(-3.6+i*.48,-2.5-3*j,3+.02*(i-8)**2/4,.26,.03,.32,r.choice(am))
    if k=='Branch2026':
        c=mat('crack',(.1,.75,1),4)
        for i in range(9):box(-1.2+r.uniform(-.2,.2)+.3*i,-6+r.uniform(-.5,.5),.02,.5,.06,.02,c)
CAMS=dict(hip=(2.4,56),shoulder=(1.9,48),ads=(1.5,40))
