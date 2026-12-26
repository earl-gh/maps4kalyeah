// how much of the motion is shared. Same inputs, every joint, every clip. node same.js
const S=__dirname+'/../',fs=require('fs');require(S+'nrd/site/core.js');require(S+'nrd/site/narda.js');require(S+'jum/site/jumong.js');require(S+'ing/site/inggo.js');
const C=[...require(S+'nrd/clips_nf.js').map(c=>({n:c.n,T:c.T,fn:c.fn})),...require(S+'nrd/clips_shot.js').map(c=>({n:'shots '+c.i,T:c.T,fn:c.fn}))];
const rd=f=>JSON.parse(fs.readFileSync(S+f)),NS={nar:rd('nrd/site/narda.json'),jum:rd('jum/site/jumong.json'),ing:rd('ing/site/inggo.json')},CL={nar:NardaHero,jum:JumongHero,ing:InggoHero};
const ang=(a,b)=>{let t=0;for(let i=0;i<9;i++)t+=a[i]*b[i];return Math.acos(Math.max(-1,Math.min(1,(t-1)/2)))*57.2958};
// modes: core = same code, same limits, same tempo. own = as they are now
const run=(k,c,core)=>{const N=JSON.parse(JSON.stringify(NS[k]));if(core){N.K.speed=N.K.tempo=1;N.K.knee=70;N.K.heel=30;N.K.low=4;N.K.shr=6.5}const P=new KidPlayer(N.K,[]),H=new CL[k](N),g=(x,y,z)=>P.gz(x,y,z),o=[];const st=i=>{P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},i),1/60);(H.bones||H.run).call(H,P.B,1/60,g)};for(let f=0;f<120;f++)st({});
 for(let f=0;f<c.T*60;f++){st(c.fn(f/60+1e-7));if(f%3)continue;const B={},F={};for(const n of N.K.names)if(P.B.R[n])B[n]=[...P.B.R[n]].flat();N.names.forEach((n,i)=>{if(H.R[i])F[n]=[...H.R[i]]});const s=P.sh||{};o.push({B,F,st:[P.ground?1:0,P.dash||P.D?1:0,s.s||0,P.gear||0,P.cro?1:0,P.back?1:0].join(),z:P.B.P.pelvis[2]/N.S})}return o};
const G={hips:/^pelvis$/,spine:/^spine/,head:/^(neck|head)/,legs:/^(thigh|calf|foot|ball)_[lr]$/,'left arm':/^(clavicle|upperarm|lowerarm|hand)_l$/,'right arm':/^(clavicle|upperarm|lowerarm|hand)_r$/};
const cmp=(a,b,q)=>{const r={};let same=0;a.forEach((x,i)=>{const y=b[i];if(x.st==y.st)same++;for(const g in G)for(const n in x[q])if(G[g].test(n)&&y[q][n]){const e=ang(x[q][n],y[q][n]);(r[g]=r[g]||[]).push(e)}});return{r,same:same/a.length}};
const med=a=>{a=[...a].sort((x,y)=>x-y);return a[a.length>>1].toFixed(0)+'/'+a[a.length*.95|0].toFixed(0)};
const part=+process.argv[2]||0,parts=+process.argv[3]||1,out=[];
C.forEach((c,ci)=>{if(ci%parts!=part)return;for(const core of[1,0]){const N=run('nar',c,core);for(const k of['jum','ing']){const M=run(k,c,core);for(const q of core?['B']:['B','F']){const z=cmp(N,M,q);out.push([core?'same settings':'as now, '+(q=='B'?'motion code':'on the body'),k,c.n,z])}}}});
for(const[m,k,n,z]of out)console.log([m,k,n.slice(0,34).padEnd(34),'state '+(z.same*100).toFixed(0)+'%',...Object.entries(z.r).map(([g,a])=>g+' '+med(a))].join(' | '));
