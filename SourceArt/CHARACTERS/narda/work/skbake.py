import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
import skirt,solve,subprocess,glob
from skirt import *
import n
def runall(sk,clips,procs=8):
    J=N+'/work/jobs';os.makedirs(J,exist_ok=True)
    for f in glob.glob(J+'/*'):os.remove(f)
    np.savez(J+'/geo.npz',rest=sk.rest,pel=sk.pel,rad=np.array([sk.R['thigh_l'],sk.R['calf_l'],sk.R['thigh_r'],sk.R['calf_r']]),tl=np.array(sk.bones['calf_l'].head_local-sk.bones['thigh_l'].head_local),tr=np.array(sk.bones['calf_r'].head_local-sk.bones['thigh_r'].head_local))
    SS={};fs=[]
    hidemesh(True)
    for c,k in clips.items():
        f0,f1=act(c);SS[c]=(sk.sample((f0,f1)),f0);p=f'{J}/{c}.npz';np.savez(p,kw=json.dumps(k),**{b:np.array([m[b] for m in SS[c][0]]) for b in SS[c][0][0]});fs.append((f1-f0+(3*(f1-f0) if k.get('loop') else 22),p))
    fs.sort(reverse=True);G=[[] for _ in range(procs)];ld=[0]*procs
    for w,p in fs:i=ld.index(min(ld));G[i].append(p);ld[i]+=w
    py=glob.glob(os.path.dirname(bpy.app.binary_path)+'/5.3/python/bin/python.exe')[0]
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
    P=[subprocess.Popen([py,N+'/work/solve.py',J+'/geo.npz']+g,env=env) for g in G if g]
    if any(p.wait() for p in P):raise SystemExit('Error: a solver failed')
    for c in clips:
        act(c);sk.S,f0=SS[c];sk.bake(c,np.load(f'{J}/{c}_out.npy'),f0)
    hidemesh(False)
def report(sk,clips,tag=''):
    ck=Check(sk);T=[]
    for c in clips:
        f0,f1=act(c);R=[]
        for f in range(f0,f1+1):bpy.context.scene.frame_set(f);R.append(ck.frame())
        R=np.array(R);T.append((R[:,0].mean(),R[:,0].max(),R[:,1].max(),c));print('OUT',tag,c.ljust(30),'leg tris in cloth mean %.1f max %d  hem over mid thigh %.3f'%T[-1][:3])
    T=np.array([t[:3] for t in T]);print('OUT',tag,'ALL mean %.1f worst %d hem %.3f'%(T[:,0].mean(),T[:,1].max(),T[:,2].max()))
