s=open('../ing/asmi.py').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]);s=s.replace(a,b)
def cut(a,b,new=''):
    global s
    i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
r('own sheets for hair and towel','own sheets for hair and creature bag')
r('from clothi import *','from clothp import *');r('from hairlocks import CH','from hairlocksp import CH')
r("GR=pickle.load(open('gear.pkl','rb'));","BGC=pickle.load(open('bag.pkl','rb'));BUV.update(Q['BUV']);STRC=Q['STRC'];")
r("for k_ in('upper','tank'):","for k_ in('upper','tee'):")
r("fa=(.14+.86*sm((v_[:,2]-94)/11))","fa=np.where(np.abs(v_[:,0])>17.5,1.,.14+.86*sm((v_[:,2]-94)/11))")
cut("for k_ in('gasket'","import hips;")
r("import hips;P['hips']=hips.hips(P,SHN);P['leg_cap']=hips.caps(P);","import hipsp as hips;P['hips']=hips.hips(P,SHN);P['leg_cap']=hips.caps(P);P['tank']=P.pop('tee');")
r("import trace as TR;PFA=TR.face(HD);","import tracep as TR;PFA=np.zeros_like(HD['V']);")
r("import pocket;pv_,pf_,pu_=pocket.pockets","import pocketp as pocket;pv_,pf_,pu_=pocket.pockets")
r("from scalp import scalp","from scalpp import scalp")
cut("V,F=P['tank'][:2];a=az(V,.4);par=","import time;kc")
r("[(P[k][0].round(4),P[k][1]) for k in [*GR,'hips','leg_cap']]","[(P[k][0].round(4),P[k][1]) for k in ['tank','shorts','band_w','band_r','strap_b','hips','leg_cap']]")
r("for k in('chest','gasket','frame','lens','bridge','strap_g','ribbon','hips','leg_cap'):","for k in('chest','tank','shorts','band_w','band_r','strap_b','hips','leg_cap'):")
r("'teeth','gasket','frame','lens','bridge','strap_g','ribbon','sole_l'","'teeth','band_w','band_r','strap_b','sole_l'")
r("strap=1.3,frame=1.2,lens=1.2,gasket=.9,bridge=.9,strap_g=.9,ribbon=.9,","strap=1.3,band_w=1.2,band_r=1.2,strap_b=.9,")
r('tank=1.05,shorts=.92','tank=1.3,shorts=.95')
cut("v_=GR['ribbon'][0]","N=json.load")
r("json.load(open('old/site/hero.json'));D={","json.load(open('old/site/hero.json'));K['S']=S if 'S' in globals() and np.ndim(S)==0 else K['S'];D={")
cut("rv,rf,rw,rww=P['rope'][:4]","# pouch and slingshot")
r("BG=BG_.hang(P['rope'][0],float((P['rope'][0][:,1].min()+P['rope'][0][:,1].max())/2),-74.)","BG=BG_.hang(CORD,0.,-74.)")
r("# pouch and slingshot are","""# a short cord loop sewn to the shorts under the shirt holds the pouch: it hangs just below the hem, the shirt stays loose
ca_=np.linspace(0,2*np.pi,8,False);a_=np.radians(-74.);o_=np.array([np.sin(a_),-np.cos(a_),0]);t_=np.array([-o_[1],o_[0],0]);x_=np.linspace(-1,1,11);m_c=o_*(14.6+2.3*np.sqrt(np.maximum(1-x_**4,0)))[:,None]+t_*(x_*2.3)[:,None]+[0,0,73.3];nn_=o_*np.cos(ca_)[:,None]*.30+np.array([0,0,.42])*np.sin(ca_)[:,None];CORD=(m_c[:,None]+nn_[None]).reshape(-1,3);cf_=np.array([[i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j] for i in range(10) for j in range(8)]);cu_=np.array([[[(j+a)/8*.5,(i+b)*.4] for a,b in((0,0),(1,0),(1,1),(0,1))] for i in range(10) for j in range(8)]);q_=CORD[cf_]
if (np.cross(q_[:,2]-q_[:,0],q_[:,3]-q_[:,1])*(q_.mean(1)-np.repeat((m_c[1:]+m_c[:-1])/2,8,0))).sum()<0:cf_=cf_[:,::-1];cu_=cu_[:,::-1]
G.append(('rope',pk(CORD,cf_,cu_,*W({'pelvis':np.ones(len(CORD))},len(CORD)),np.full(len(CORD),-1))))
# pouch and slingshot are""")
r("k_=.45*sm((129.5-hv[:,2])/6);hw=W({'head':1-k_,'neck_02':k_},len(hv))","hw=W({'head':np.ones(len(hv))},len(hv))")
r("G.append(('hair',HP))","""G.append(('hair',HP))
# the creature bag: own sheet, one bone. jopay.js lets it swing under the strap
n_=len(BGC['V']);G.append(('bag',pk(BGC['V'],BGC['F'],BGC['UV'],np.tile([IX['bag_01'],0,0,0],(n_,1)),np.tile([1.,0,0,0],(n_,1)),np.full(n_,-1),weld=False,nn=BGC['N'])))
np.savez('bagmesh.npz',V=BGC['V'],F=BGC['F'],UV=BGC['UV'],part=BGC['part'],tid=BGC['tid'])""")
r("eye=[-5.37,float(HD['CJ'][1]-4.2),137.25]","eye=[-float(HD['CJ'][0])*.965,float(HD['CJ'][1]-4.2),float(HD['CJ'][2])-.2]")
r("d=TR.blink(HD,PFA);","d=HD['bl'].sum(0);")
r("part[off[gi['rope']]:off[gi['rope']+1]]='rope';","part[off[gi['rope']]:off[gi['rope']+1]]='rope';part[off[gi['bag']]:off[gi['bag']+1]]='bag';")
cut("D['nt']=int(NT);","# rope ends lie","""D['nt']=int(NT);nl_=len(SHN['rings'][0]);D['roll']=dict(p='shorts',i=[]);SRG=np.full(len(P['shorts'][0]),-1);m_=SHN['cols'];fo=SHN['first'];nr_=(len(P['shorts'][0])-fo)//(2*m_);SRG[fo:fo+2*nr_*m_]=np.tile(np.repeat(np.arange(nr_),m_),2);D['roll']['i']=(np.where(SRG>=SHN['NL']+2)[0]+of['shorts']).tolist();np.savez('srg.npz',r=SRG,NL=SHN['NL'],cols=m_);print('rings of a leg of the shorts',nr_)
# hair for the motion: which lock and which row every point has. The strap: its middle line and frame at rest
D['lk']=dict(M=int(HZ['M']),cv=int(HZ['cv']),nv=HZ['nv'].tolist(),grp=[int(x) if not isinstance(x,str) else x for x in HZ['grp'].tolist()],id=b64(HP['id'].astype('i4')),o=int(off[gi['hair']]))
C_,u_,w_=STRC;D['stp']=dict(C=np.round(C_,3).tolist(),u=np.round(u_,4).tolist(),w=np.round(w_,4).tolist(),o=int(of['strap_b']),n=len(P['strap_b'][0]),M=10);_g=dict(G)['bag'];D['fur']=b64(BGC['COL'][_g['id']].astype('f4'));D['cb']=dict(C=BGC['C0'].tolist(),fw=BGC['fw'].tolist(),rt=BGC['rt'].tolist(),o=int(off[gi['bag']]))
""")
r("site/inggo.json","site/jopay.json",2)
r("off[-1]<65536","off[-1]<65536,off[-1]")
r("D['FC']=FC;","D['FC']=FC;D['al'].update(bag_root='spine_02',bag_01='spine_02',bag_02='spine_02');")
r("for k in('leg','head'):","for k in('leg','head','sole_l','sole_r','strap'):")
r("hand=hd,sl=ns)","hand=dict(hd,stiff=1),sl=ns)")
r("names_=D['names'];","names_=D['names'];from stiff import stiff;[g_[1].update(stiff(g_[1],names_,H)) for g_ in G if g_[0]=='body'];")
open('asmp.py','w').write(s)
