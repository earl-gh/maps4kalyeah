# Narda's skill effects as flat cards from one picture. Every function gives the cards for one moment, in game meters. She faces -Y.
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work');sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from n import *
CELL=dict(court=(0,0,512),ring=(512,0,512),rock=(0,512,256),paper=(256,512,256),scissors=(512,512,256),pop=(768,512,256),puff=(0,768,256),star=(256,768,256),dash=(512,768,256),flag=(768,768,256))
WH,YE,PK,BL=(1,1,1),(1,.72,.12),(1,.25,.33),(.16,.5,1)
e01=lambda x:min(max(x,0),1);eo=lambda x:1-(1-e01(x))**3
def pop(x):x=e01(x);return 1+2.2*(x-1)**3+1.2*(x-1)**2 if x<1 else 1
class Cards(list):
    def add(s,cell,M,w,h=None,tint=WH,a=1.,crop=1.):s.append((cell,M,w,h or w,tint,a,crop))
flat=lambda x,y,z=.03,r=0:Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')
def bill(p,cam,r=0):
    d=(Vector(cam)-Vector(p)).normalized();return Matrix.Translation(p)@d.to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Rotation(r,4,'Z')
def dashcard(p,q,cam):
    p,q=Vector(p),Vector(q);x=(q-p).normalized();v=(Vector(cam)-p).normalized();y=v.cross(x).normalized();M=Matrix((x,y,x.cross(y))).transposed().to_4x4();M.translation=(p+q)/2;return M,(q-p).length
def piko(t,cam,D=6.):
    """0 toss, .35 the stone lands and the court draws itself back toward her, 1.0 she hops, 1.0 to 1.7 it fades."""
    C=Cards();arc=lambda u:Vector((0,-.45-(D-.45)*u,.85*(1-u)+1.5*4*u*(1-u)*.55+.06*u));tl=.35;out=1-e01((t-1.15)/.55);st=arc(e01(t/tl))
    for i in range(6):
        a,b=e01((t-.035*(i+1))/tl),e01((t-.035*i)/tl)
        if b-a>.01:M,l=dashcard(arc(a),arc(b),cam);C.add('dash',M,l*1.1,.20*(1-i/7),(1,1,1) if i%2 else YE,(1-i/6.5))
    if t>tl:
        k=eo((t-tl)/.32);C.add('court',flat(0,-D+1.5,.03,0),4.0,crop=k,a=out);u=(t-tl)/.3
        if u<1:C.add('ring',flat(0,-D,.035),.5+1.1*eo(u),a=1-u)
        for i in range(5):
            if u<1.2:an=i*1.257+.4;C.add('puff',bill((.55*eo(u)*math.cos(an),-D+.55*eo(u)*math.sin(an),.14+.1*u),cam,an),.32+.2*u,a=.8*(1-u/1.2))
    if t>=1:
        u=(t-1)/.45
        if u<1:
            for y in(0,-D):
                C.add('ring',flat(0,y,.04),.7+1.5*eo(u),tint=(1,.85,.45),a=1-u**2)
                for i in range(6):an=i*1.047+.2;r=.35+.75*eo(u);C.add('puff',bill((r*math.cos(an),y+r*math.sin(an),.2+.25*u),cam,an+u),.5+.35*u,a=.85*(1-u))
                for i in range(6):an=i*1.047+.7;r=.25+.65*eo(u);C.add('star',bill((r*math.cos(an),y+r*math.sin(an),.35+1.25*eo(u)-.5*u*u),cam,an+2*u),.24*(1-.5*u),tint=((1,1,1),(1,.55,.6),(.5,.8,1))[i%3],a=1-u**3)
            if u<.45:C.add('pop',bill((0,0,.75),cam),1.5*pop(u/.2),a=1-u/.45)
    return C,st if t<1.15 else None
def flick(t,cam,side=1):
    """0 flick, path bends round a corner at .35, bursts .5 s after rounding it, then clears in .4."""
    C=Cards();tc,tb=.35,.85
    def path(x):
        if x<tc:return Vector((-.1*side,-.5-5.2*x/tc,.95+.12*math.sin(x/tc*math.pi)))
        u=(x-tc)/(tb-tc);an=min(u*2.2,1)*math.pi/2;R_=.9;return Vector((-.1*side+side*(R_*(1-math.cos(an))+max(0,u-.4545)*3.2),-5.7-R_*math.sin(an),.95+.15*u))
    if t<tb:
        p=path(t);C.add('pop',bill(p,cam,t*9),.42+.06*math.sin(t*50));C.add('pop',bill(p,cam,-t*6),.62,tint=(1,.6,.2),a=.45)
        for i in range(8):
            a,b=path(max(0,t-.03*(i+1))),path(max(0,t-.03*i))
            if (a-b).length>.02:M,l=dashcard(a,b,cam);C.add('dash',M,l*1.15,.22*(1-i/9),((1,1,1),YE,PK)[i%3],1-i/8.5)
        if t>tb-.18:u=(t-tb+.18)/.18;C.add('ring',bill(p,cam),1.3*(1-u)+.35,tint=(1,.8,.3),a=u)
    else:
        u=(t-tb)/.4;p=path(tb-.001)
        if u<1:
            C.add('pop',bill(p,cam,.2),2.6*pop(u/.18),a=1-e01((u-.3)/.5));C.add('pop',bill(p,cam,.6),1.7*pop(u/.22),tint=(1,1,1),a=1-e01((u-.2)/.6));C.add('ring',bill(p,cam),1.2+2.0*eo(u),a=1-u)
            for i in range(9):an=i*.698;r=.5+1.3*eo(u);q=Vector((math.cos(an)*r,0,math.sin(an)*r));C.add('star',bill(p+q,cam,an+3*u),.30*(1-.4*u),tint=((1,1,1),(1,.5,.55),(.45,.75,1))[i%3],a=1-u**2)
    return C,None
def duel(t,cam,R_=4.,them='scissors',me='rock'):
    """The ring draws itself in .4 s, flags drop in one after another, the two hands bob until the duel ends."""
    C=Cards();k=eo(t/.4);C.add('ring',flat(0,-3,.03),2*R_*1.075*k,a=1)
    for i in range(28):
        an=i/28*2*math.pi+.11;u=pop(e01((t-.25-.012*i)/.2))
        if t>.25+.012*i:
            p=Vector((R_*math.cos(an),-3+R_*math.sin(an),2.15-.12*abs(math.sin(an*7))));d=Vector((-math.cos(an),-math.sin(an),0));x=Vector((-math.sin(an),math.cos(an),0));z=Vector((0,0,1));sw=.12*math.sin(t*5+i);M=(Matrix((x,z,x.cross(z))).transposed().to_4x4());M=Matrix.Translation(p)@Matrix.Rotation(sw,4,x)@M;C.add('flag',M,.46*u,.40*u,tint=(YE,PK,BL,(.35,.85,.45))[i%4])
    for y,h in((0,me),(-6,them)):
        if t>.5:b=.05*math.sin(t*7+y);s=pop((t-.5)/.22);C.add(h,bill((0,y,1.72+b),cam),.62*s)
    return C,None
_m={}
def fxmat():
    if _m:return _m['m']
    m=bpy.data.materials.new('MAT_FX_Narda');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();N_=nt.nodes.new;o=N_('ShaderNodeOutputMaterial');mx=N_('ShaderNodeMixShader');tr=N_('ShaderNodeBsdfTransparent');em=N_('ShaderNodeEmission');tx=N_('ShaderNodeTexImage');oc=N_('ShaderNodeObjectInfo');mu=N_('ShaderNodeVectorMath');mu.operation='MULTIPLY';ma=N_('ShaderNodeMath');ma.operation='MULTIPLY'
    tx.image=bpy.data.images.load(N+'/fx/T_FX_Narda_Sheet.png',check_existing=True);tx.image.alpha_mode='CHANNEL_PACKED';L=nt.links.new;L(tx.outputs['Color'],mu.inputs[0]);L(oc.outputs['Color'],mu.inputs[1]);L(mu.outputs[0],em.inputs['Color']);L(tx.outputs['Alpha'],ma.inputs[0]);L(oc.outputs['Alpha'],ma.inputs[1]);L(ma.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(em.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs['Surface'])
    m.surface_render_method='BLENDED';_m['m']=m;return m
def quad(cell,w,h,crop=1.):
    x,y,s=CELL[cell];e=.004;u0,u1,v1,v0=x/1024+e,(x+s)/1024-e,1-y/1024-e,1-(y+s)/1024+e;me=bpy.data.meshes.new('q');me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,-h/2+h*crop,0),(-w/2,-h/2+h*crop,0)],[],[(0,1,2,3)]);uv=me.uv_layers.new();vt=v0+(v1-v0)*crop
    if cell=='court':me.transform(Matrix.Rotation(math.pi,4,'Z'))     # box 1 is nearest to her, the moon is where she lands
    for l,c in zip(uv.data,((u0,v0),(u1,v0),(u1,vt),(u0,vt))):l.uv=c
    me.materials.append(fxmat());return me
def show(C):
    clear();T=0
    for i,(cell,M,w,h,tint,a,crop) in enumerate(C):
        if a<=.01:continue
        o=bpy.data.objects.new('fxq',quad(cell,w,h,crop));o.matrix_world=M;o.color=(*tint,a);o['fx']=1;o.visible_shadow=False;bpy.context.scene.collection.objects.link(o);T+=2
    return T
def clear():
    for o in [o for o in bpy.data.objects if o.get('fx')]:me=o.data;bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
