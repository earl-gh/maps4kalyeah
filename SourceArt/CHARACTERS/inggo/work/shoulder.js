// shoulder and armpit in motion, in the space of the chest. node shoulder.js ing|jum|nrd clip,clip
// dent: how deep the top line sinks under a straight line between two places of it (x 9 to 21). drop: how far it lies under the rest line. lump: how far the skin under the armpit stands out of the straight line from ribs to arm
const h=process.argv[2],p={ing:['./site/','inggo','InggoHero'],jum:['../jum/site/','jumong','JumongHero'],nrd:['../nrd/','narda','NardaHero']}[h],fs=require('fs');for(const f of['core','narda','drape'].concat(h=='nrd'?[]:[p[1]])){const a=p[0]+f+'.js';require(fs.existsSync(a)?a:'../nrd/site/'+f+'.js')}
const N=require(p[0]+p[1]+'.json'),{mv,tr,sub,add}=KidMath,C=[...require('../nrd/clips_nf.js'),...require('../nrd/clips_shot.js')],X=[];for(let x=9;x<=21.01;x++)X.push(x);
const st={mx:0,my:0,yaw:0,pitch:-7},re=h=='nrd'?/^(shirt|arm_)/:h=='jum'?/^(tank|chest|side|arm_)/:/^(chest|arm_)/;const Z=[];for(let z=92;z<=112;z+=1)Z.push(z);
const mk=()=>{const H=new global[p[2]](N);if(H.fine&&h!='x')try{H.fine({ing:'ing',jum:'jum',nrd:'nar'}[h])}catch(e){}return H};
const cut=(T,g,ax,v,s,val,keep)=>{const m=ax?1:s;let b=null;for(let t=0;t<T.length;t+=3)for(let e=0;e<3;e++){const p=g[T[t+e]],q=g[T[t+(e+1)%3]],u=p[ax]*m-v,w=q[ax]*m-v;if(u*w>0||u==w)continue;const k=u/(u-w),r=[p[0]+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k,p[2]+(q[2]-p[2])*k];if(!keep(r))continue;const z=val(r);if(b===null||z>b)b=z}return b};
const conc=(l,X)=>{let m=[0];for(let i=1;i<l.length-1;i++)for(let a=0;a<i;a++)for(let b=i+1;b<l.length;b++){if(l[a]===null||l[b]===null||l[i]===null)continue;const d=l[a]+(l[b]-l[a])*(X[i]-X[a])/(X[b]-X[a])-l[i];if(d>m[0])m=[d,X[i]]}return m};
const vex=(l,X)=>{let m=[0];const v=[];for(let i=0;i<l.length;i++)if(l[i]!==null)v.push(i);if(v.length<4)return m;const a=v[0],b=v[v.length-1];for(const i of v){const d=l[i]-(l[a]+(l[b]-l[a])*(X[i]-X[a])/(X[b]-X[a]));if(d>m[0])m=[d,X[i]]}return m};
let base=null;
for(const n of process.argv[3].split(',')){const c=C[n],P=new KidPlayer(N.K,[]),H=mk(),V=H.V0||H.V,ix=H.ix.spine_05,T={l:[],r:[]},TT={l:[],r:[]},pt=H.D.part;
 for(let t=0;t<H.T.length;t+=3){const a=H.T[t];if(!re.test(pt[a]))continue;const z=V[a*3+2],q=V[a*3]>0?'l':'r';if(z<88||Math.abs(V[a*3])>27||Math.abs(V[a*3])<5)continue;T[q].push(a,H.T[t+1],H.T[t+2]);if(/chest|shirt|side/.test(pt[a])&&z<109)TT[q].push(a,H.T[t+1],H.T[t+2])}
 const all=[...new Set([...T.l,...T.r])],lines=g=>{const o={};for(const[q,s]of[['l',1],['r',-1]])o[q]={t:X.map(x=>cut(T[q],g,0,x,s,r=>r[2],r=>r[2]>100))};return o};
 if(!base){const g={};all.forEach(i=>g[i]=[V[i*3],V[i*3+1],V[i*3+2]]);base=lines(g);console.log(h,'rest dent',conc(base.l.t,X).map(v=>v.toFixed(1)).join('@'),base.l.t.map(v=>v&&v.toFixed(1)).join(' '))}
 for(let f=0;f<20;f++){P.update(st,1/60);H.run(P.B,1/60,(x,y,z)=>P.gz(x,y,z))}
 const w={dl:[0],dr:[0],pl:[0],pr:[0],bl:[0],br:[0]},rib=[...new Set([...TT.l,...TT.r])].filter(i=>V[i*3+2]>90&&V[i*3+2]<107&&Math.abs(V[i*3])>10.5);
 for(let f=0;f<c.T*60;f++){P.update(Object.assign({},st,c.fn(f/60+1e-7)),1/60);H.run(P.B,1/60,(x,y,z)=>P.gz(x,y,z));if(f%8)continue;const Ri=tr(H.R[ix]),g={};for(const i of all)g[i]=add(mv(Ri,sub([H.pos[i*3],H.pos[i*3+1],H.pos[i*3+2]],H.P[ix])),H.D.H[ix]);const o=lines(g);
  for(const[q,s]of[['l',1],['r',-1]]){const d=conc(o[q].t,X);if(d[0]>w['d'+q][0])w['d'+q]=[d[0],d[1],f];o[q].t.forEach((z,i)=>{if(z===null||base[q].t[i]===null||X[i]>17)return;const e=base[q].t[i]-z;if(e>w['p'+q][0])w['p'+q]=[e,X[i],f]});
   // lump: side line of the trunk for heights 92 to 112 at three depths
   for(const y of[-3,1,5]){const l=Z.map(z=>cut(TT[q],g,2,z,1,r=>r[0]*s,r=>r[0]*s>8&&Math.abs(r[1]-y)<1.8));const e=vex(l,Z);if(e[0]>w['b'+q][0])w['b'+q]=[e[0],e[1],f]}}}
 const s=a=>a.map((v,i)=>i==0?v.toFixed(1):v).join('@');console.log(h,String(n).padEnd(3),(c.n||'shots '+c.i).slice(0,26).padEnd(27),'dent',s(w.dl).padEnd(11),s(w.dr).padEnd(11),'drop',s(w.pl).padEnd(11),s(w.pr).padEnd(11),'lump',s(w.bl).padEnd(12),s(w.br))}
