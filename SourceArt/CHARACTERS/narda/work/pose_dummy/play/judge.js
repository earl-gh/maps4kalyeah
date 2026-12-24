// response timings, read from the frozen build of the delivered video
require(''+(process.env.CORE||'./core.js')+'');const K=require('./kid.json');
const mk=()=>new KidPlayer(K,[]),dt=1/60;
function run(fn,T){const P=mk(),L=[];for(let f=0;f<60+T*60;f++){const t=(f-60)/60+1e-7;P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},t<0?{}:fn(t)),dt);const B=P.B;const g=n=>B.P[n].slice();L.push({t,p:P.p.slice(),h:g('head'),pe:g('pelvis'),s:g('spine_03'),hl:g('hand_l'),hr:g('hand_r'),fl:g('foot_l'),fr:g('foot_r')})}return L}
const v=(L,i)=>Math.hypot(L[i].p[0]-L[i-1].p[0],L[i].p[1]-L[i-1].p[1])*60;
function rep(n,fn,T,ev){const L=run(fn,T);let mx=0;for(let i=1;i<L.length;i++)mx=Math.max(mx,v(L,i));
 const at=k=>{for(let i=61;i<L.length;i++)if(v(L,i)>k*mx)return L[i].t.toFixed(2)};
 let stop='';if(ev){for(let i=60+Math.round(ev*60);i<L.length;i++)if(v(L,i)<8){stop=(L[i].t-ev).toFixed(2);break}}
 const z=L.map(l=>l.p[2]),a=L.slice(90);const rg=(k,x)=>{const q=a.map(l=>l[k][x]-(x<2?l.p[x]:0));return (Math.max(...q)-Math.min(...q)).toFixed(0)};
 console.log(n.padEnd(18),'max',mx.toFixed(0),'cm/s 50%',at(.5),'90%',at(.9),'stop',stop,'dist',Math.hypot(L.at(-1).p[0],L.at(-1).p[1]).toFixed(0),'rootZ',Math.max(...z).toFixed(0),'headZ range',rg('h',2),'pelvZ range',rg('pe',2),'head side',rg('h',0));
 return L}
console.log(Object.getOwnPropertyNames(KidPlayer.prototype).join(' '));
const src=require('fs').readFileSync('./clips.js','utf8');console.log((src.match(/(jump|dash|crouch|run|sprint|walk)\s*:/g)||[]).filter((x,i,a)=>a.indexOf(x)==i).join(' '));
module.exports={rep,run,v};
