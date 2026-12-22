import bpy
def fix(R):
    """Loads the color textures I have and gives every map I do not have a neutral flat color, so nothing renders magenta."""
    import os,re
    for i in bpy.data.images:
        if i.packed_file or i.source in('VIEWER','GENERATED'):continue
        n=re.sub(r'\.\d+$','',i.name).replace('.png','')
        m=re.search(r'(C\d\d_[A-Za-z]+)_Albedo',n);p=f'{R}/repo/characters/{m[1]}/textures/T_{m[1]}_Albedo.png' if m else f'{R}/repo/characters/C02_Jumong/textures/{n}.png'
        if os.path.exists(p):i.filepath=p;i.reload();continue
        if i.has_data and i.size[0]:continue
        c=(1,1,1,1)
        if 'Normal' in n or n.endswith('_N'):c=(.5,.5,1,1)
        elif 'Metallic' in n:c=(0,0,0,.15)
        elif 'ORM' in n:c=(1,.85,0,1)
        elif 'Rough' in n or n.endswith('_R'):c=(.8,.8,.8,1)
        elif 'Albedo' in n or n.endswith('_BC'):c=(.6,.45,.3,1)
        i.source='GENERATED';i.generated_width=i.generated_height=8;i.generated_color=c
