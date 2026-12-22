import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/work')
from rl import *
from fixtex import fix
J={'C01_Narda':'C01_Narda_Skill1_Piko','C11_Pamela':'C11_Pamela_Props_VFX_Master','C12_Domeng':'C12_Domeng_Props_VFX_Master'}
for h,f in J.items():
    bpy.ops.wm.open_mainfile(filepath=f'{R}/repo/characters/{h}/source/{f}.blend',load_ui=False,use_scripts=False);fix(R)
    a=bpy.data.objects[h+'_Armature'];sl=bpy.data.objects['ARM_Prop_Slingshot'];s=bpy.data.scenes.new('r');bpy.context.window.scene=s
    keep=[a,sl]+[o for o in bpy.data.objects if (o.parent in(a,sl)) and ('LOD0' in o.name or o.type=='EMPTY')]
    for o in keep:
        s.collection.objects.link(o);o.hide_render=False
        for m in o.material_slots:
            for n in (m.material.node_tree.nodes if m.material and m.material.node_tree else []):
                if n.type=='BSDF_PRINCIPLED':
                    for q,v in(('Metallic',0),('Roughness',.85)):
                        for l in list(n.inputs[q].links):m.material.node_tree.links.remove(l)
                        n.inputs[q].default_value=v
    co=studio(300,300)
    P=sorted(x.name for x in bpy.data.actions if x.name.startswith('AN_Prop_Slingshot') and not x.name[-1].isdigit())
    if h=='C01_Narda':print('OUT prop clips',P)
    def setact(o,act):
        for b in o.pose.bones:b.matrix_basis.identity()
        o.animation_data_create();o.animation_data.use_nla=False;o.animation_data.action=act;o.animation_data.action_slot=[x for x in act.slots if x.target_id_type=='OBJECT'][0]
    for k in('ShootCharge','ShootHold','ShootRelease','Reload','Run_ShootHold'):
        act=bpy.data.actions[f'AN_{h}_{k}'];setact(a,act);p=next((x for x in P if x.endswith(k.replace('Run_',''))),None)
        if p:setact(sl,bpy.data.actions[p])
        f0,f1=[int(v) for v in act.frame_range];T=[]
        for fr in range(f0,f1+1):
            s.frame_set(fr);w=a.matrix_world;T.append([list(w@a.pose.bones[q].head) for q in('hand_l','hand_r','head','pelvis')])
        T=np.array(T)*1.3;V=np.linalg.norm(np.diff(T,axis=0),axis=2)*30;g=np.linalg.norm(T[:,0]-T[:,1],axis=1)
        print('OUT',h,k,'len',f1-f0+1,'prop',p,'hand gap cm',round(g.min()*100,1),'to',round(g.max()*100,1),'max hand m/s',round(V[:,:2].max(),1),'at',f0+int(V[:,:2].max(1).argmax()),'body move cm',round(np.ptp(T[:,3],axis=0).max()*100,1))
        for i,fr in enumerate(np.linspace(f0,f1,6).round().astype(int)):
            s.frame_set(int(fr));c=Vector((0,-.1,.68));cam(co,c+Vector((1.1,-1.5,.2)),c,28);shot(f'{R}/out/skill/SLING_{h}__{k}__{i}_f{fr}.png')
