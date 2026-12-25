// does a change of the motion code move anything else? node same.js old_core.js new_core.js [num of a hero as JSON, moves Narda on purpose]
// plays the gray kid's takes and Narda's shooting takes with both and prints the largest difference of a joint in cm
const vm=require('vm'),fs=require('fs');const load=f=>{const g={console,Math,Float32Array,Uint8Array,Uint16Array,Buffer,atob,Object,Array,JSON};g.globalThis=g;vm.createContext(g);vm.runInContext(fs.readFileSync(f,'utf8'),g);return g};
const[,,o_,n_,num]=process.argv,a=load(o_),b=load(n_),k=fs.readFileSync('../play/kid.json','utf8'),N=JSON.stringify(JSON.parse(fs.readFileSync('./narda.json','utf8')).K);
const run=(name,K,takes,ch)=>{let o='';for(const c of takes){let m=0,bad=0;const K2=JSON.parse(K);if(ch)K2.sl.num=JSON.parse(ch);const p=new a.KidPlayer(JSON.parse(K),[]),q=new b.KidPlayer(K2,[]);
for(let f=0;f<c.T*60;f++){const i=()=>Object.assign({mx:0,my:0,yaw:0,pitch:-7},c.fn(f/60+1e-7));p.update(i(),1/60);q.update(i(),1/60);for(const n in p.B.P)for(let x=0;x<3;x++){const d=Math.abs(p.B.P[n][x]-q.B.P[n][x]);if(d!==d)bad++;else m=Math.max(m,d)}}o+=c.i+': '+m.toFixed(2)+(bad?' BROKEN '+bad:'')+'  '}console.log(name,o)};
run('gray kid',k,require('./clips_nf.js'));run('Narda shooting',N,require('./clips_shot.js'),num);
