import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
src=open('/opt/kalyeah-hero-study/work/far2.py').read();exec(src[:src.index("for k in B:")])
RED=(1,.06,.10,1);base_mats=[m for m in me.materials]
def variant(m,kind):
    m=m.copy();t=m.node_tree
    p=next((x for x in t.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if not p:return m
    if kind=='rim':
        lw=t.nodes.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.5;pw=t.nodes.new('ShaderNodeMath');pw.operation='POWER';pw.inputs[1].default_value=2.2;mu=t.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=2.2
        t.links.new(lw.outputs['Facing'],pw.inputs[0]);t.links.new(pw.outputs[0],mu.inputs[0])
        for l in list(p.inputs['Emission Color'].links)+list(p.inputs['Emission Strength'].links):t.links.remove(l)
        p.inputs['Emission Color'].default_value=RED;t.links.new(mu.outputs[0],p.inputs['Emission Strength'])
    if kind=='tint':
        p.inputs['Emission Color'].default_value=RED;p.inputs['Emission Strength'].default_value=.35
    return m
om=bpy.data.materials.new('ol');om.use_nodes=True;T=om.node_tree;T.nodes.clear();e=T.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=RED;tr=T.nodes.new('ShaderNodeBsdfTransparent');mx=T.nodes.new('ShaderNodeMixShader');g=T.nodes.new('ShaderNodeNewGeometry');ou=T.nodes.new('ShaderNodeOutputMaterial')
T.links.new(g.outputs['Backfacing'],mx.inputs[0]);T.links.new(e.outputs[0],mx.inputs[2]);T.links.new(tr.outputs[0],mx.inputs[1]);T.links.new(mx.outputs[0],ou.inputs[0])
# inverted hull, about 1.5 pixels at 18 m
hm=me.copy();hm.materials.clear();hm.materials.append(om);n=len(hm.vertices);c=np.empty(n*3);hm.vertices.foreach_get('co',c);nn=np.empty(n*3);hm.vertices.foreach_get('normal',nn)
sc=base.to_scale().x;hm.vertices.foreach_set('co',c+nn*(.03/sc));hm.polygons.foreach_set('material_index',np.zeros(len(hm.polygons),int));hm.update()
hull=bpy.data.objects.new('hull',hm);s.collection.objects.link(hull);hull.visible_shadow=False
V={k:[variant(m,k) if m else None for m in base_mats] for k in('none','rim','tint')};V['outline']=V['none']
d,f=CAMS['hip'];cam(co,(.45,d,1.35),(.45,-6,.95),f);y=-16
for k in B:
    setbg(k)
    for x in(o,hull):x.matrix_world=Matrix.Translation((-.6,y,0))@base
    bpy.context.view_layer.update()
    p=wv(s,co,Vector((-.6,y,.65)));H=wv(s,co,Vector((-.6,y,1.3))).y-wv(s,co,Vector((-.6,y,0))).y
    s.render.border_min_x=p.x-H*.75;s.render.border_max_x=p.x+H*.75;s.render.border_min_y=p.y-H*.75;s.render.border_max_y=p.y+H*.75
    E=f'{R}/work/_empty.png';o.hide_render=hull.hide_render=True;shot(E);v=px(E);o.hide_render=False
    for q in('none','rim','outline','tint'):
        for i,m in enumerate(V[q]):me.materials[i]=m
        hull.hide_render=q!='outline';A=f'{R}/out/mark_{h}_{k}_{q}.png';shot(A);u=px(A)
        D=np.sqrt(((u-v)**2).sum(2));m=np.abs(u-v).sum(2)>.06
        print('OUT',h,k,q,'color gap',round(float(D[m].mean()),2))
