# Saves points, triangles, UV and normals of one hero for shade.py and bleed.py. Run: HEROES=folder OUT=folder blender -b -P grid.py -- C01_Narda
import bpy,sys,numpy as np,os
c=sys.argv[-1]; H=os.environ['HEROES'].rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f'{H}characters/{c}/exports/{c}_Unity.fbx',use_anim=False)
b=[o for o in bpy.data.objects if o.name.endswith('LOD0') and not o.name.startswith('SM_')][0]; me=b.data; me.calc_loop_triangles(); M=np.array(b.matrix_world)
P=np.array([v.co for v in me.vertices])@M[:3,:3].T+M[:3,3]; P=(P-[0,0,P[:,2].min()])*130/np.ptp(P[:,2])
T=np.array([t.vertices for t in me.loop_triangles]); TL=np.array([t.loops for t in me.loop_triangles]); uv=np.array([u.uv for u in me.uv_layers[0].data]); nn=np.array([n.vector for n in me.corner_normals] if len(me.corner_normals) else (me.calc_normals_split(),[l.normal[:] for l in me.loops])[1])@M[:3,:3].T; nn/=np.linalg.norm(nn,axis=1)[:,None]
gn=[g.name for g in b.vertex_groups]; dom=np.array([gn[max(v.groups,key=lambda g:g.weight).group] for v in me.vertices])
np.savez(os.environ['OUT']+f'/{c}_g.npz',P=P,T=T,UV=uv[TL],N=nn[TL],dom=dom); print('OK',c)
