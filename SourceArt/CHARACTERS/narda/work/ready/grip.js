require('../pose_dummy/play/core.js');require('./narda.js');const N=require('./narda.json'),{sub,add,mul,mv,tr,len,nz,dot,cross}=KidMath;const P=new KidPlayer(N.K,[]),H=new NardaHero(N);for(let f=0;f<200;f++){P.update({mx:0,my:0,yaw:0,pitch:-7},1/60);H.run(P.B,1/60)}
const h=H.ix.hand_l,Ri=tr(H.R[h]),P0=H.P[h],loc=p=>mv(Ri,sub(p,P0)),g=N.grp.find(g=>g[2]=='sling'),v=[...new Set(H.T.slice(g[0],g[0]+g[1]))].map(i=>loc([H.pos[i*3],H.pos[i*3+1],H.pos[i*3+2]]));
const A=N.K.A.l,pn=A.pn,gd=A.g,k=A.k;console.log('palm normal',pn.map(x=>+x.toFixed(2)),'along',gd.map(x=>+x.toFixed(2)),'index side k',k.map(x=>+x.toFixed(2)));
const F=p=>[dot(p,gd),dot(p,k),dot(p,pn)].map(x=>+x.toFixed(1));for(const f of['thumb','index','middle','ring','pinky'])console.log(f,[1,2,3].map(i=>F(loc(H.P[H.ix[f+'_0'+i+'_l']])).join(',')).join(' | '));
// handle: slices across k
const w=v.map(F);for(let z=-8;z<=14;z+=2){const s=w.filter(p=>Math.abs(p[1]-z)<1);if(s.length){const mn=[0,2].map(c=>Math.min(...s.map(p=>p[c]))),mx=[0,2].map(c=>Math.max(...s.map(p=>p[c])));console.log('k',z,'along',mn[0],mx[0],'out',mn[1],mx[1],s.length)}}
console.log('wood only');for(let z=-6;z<=4;z+=1){const s=w.filter(p=>Math.abs(p[1]-z)<.6&&p[2]>-6.2);if(s.length){const mn=[0,2].map(c=>Math.min(...s.map(p=>p[c]))),mx=[0,2].map(c=>Math.max(...s.map(p=>p[c])));console.log(z,mn.concat(mx).join(' '),s.length)}}
require('fs').writeFileSync('grip.json',JSON.stringify({w,V:v.map(p=>p)}))
