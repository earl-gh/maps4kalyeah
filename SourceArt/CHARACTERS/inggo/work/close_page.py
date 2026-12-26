# page for the close film of face and ribbons: the camera goes along with the head, at a fixed angle to him. SITE=site_close
import shutil,os
if os.path.exists('site_close'):shutil.rmtree('site_close')
shutil.copytree('site','site_close');p='site_close/film.html';s=open(p).read()
s=s.replace('ox.arc(w/2,h/2,2.6*u,0,7);ox.fill()','')      # no aim dot, it would lie on his face
js="""<script>{const wait=setInterval(()=>{if(!window.ready||!window.shoot||window.CL_)return;window.CL_=1;clearInterval(wait);const sS=window.setup,s1=window.shoot;window.setup=c=>{sS(c);window.CM=null;window.CA=c.wall};
window.upS=()=>{const B=P.B.P,h=B.head,c=[h[0],h[1],h[2]-1];let M=window.CM;if(!M||Math.hypot(M.p[0]-c[0],M.p[1]-c[1])>150)M=window.CM={p:c,y:P.cy};const k=[.6,.6,.45];M.p=M.p.map((v,i)=>v+(c[i]-v)*k[i]);M.y+=(((P.cy-M.y+540)%360+360)%360-180)*.15};
window.shoot=()=>{if(!window.CC){const r=R_.render;R_.render=(a,c)=>{window.CC=c.clone()};s1();R_.render=r}const cam2=window.CC;if(!window.CM)upS();const M=window.CM,a=(M.y+(window.CANG||0))*Math.PI/180,d=175;cam2.aspect=innerWidth/innerHeight;cam2.fov=26;cam2.updateProjectionMatrix();cam2.up.set(0,0,1);cam2.position.set(M.p[0]+Math.sin(a)*d,M.p[1]-Math.cos(a)*d,M.p[2]+8);cam2.lookAt(...M.p);R_.render(S_,cam2)}},20)}</script>"""
s=s.replace('</body>',js+'</body>') if '</body>' in s else s+js;open(p,'w').write(s)
