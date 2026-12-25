// numbers of one connected hero in every move, no pictures. node check_hero.js core.js hero.js hero.json
// PLANT=1 breaks the hero on purpose (one twisted bone, one shifted joint): the check must fail then, or it is worthless
const p=require('path'),[,,co,he,js]=process.argv;require(p.resolve(co));require(p.resolve(he));const N=require(p.resolve(js)),M=require('./moves.js'),{angv,sub,len}=KidMath;let bad=0;
const tell=(n,v,lim,u)=>{const f=v>lim;bad+=f;console.log((f?'FAULT ':'ok    ')+n.padEnd(44),v.toFixed(2),u,'(limit '+lim+')')};
const loose=new Set(N.names.map((b,i)=>/^(skirt|cape|hair|bag|pigtail)/.test(b)?i:-1));let place=0,stretch=0,under=[0,''],jump=[0,''],nan=0,twist=0;const T0=Date.now();let frames=0;
for(const c of M){const P=new KidPlayer(N.K,[]),H=new AnyHero(N),st=i=>{P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},i),1/60);H.run(P.B,1/60,(x,y,z)=>P.gz(x,y,z))};for(let f=0;f<120;f++)st({});let last=null;
 for(let f=0;f<c.T*60;f++){st(c.fn(f/60+1e-7));frames++;if(process.env.PLANT){const i=H.ix.hand_l;H.P[i]=[H.P[i][0]+6,H.P[i][1],H.P[i][2]]}
  for(const k in N.al){const b=N.al[k],a=P.B.P[b],q=H.P[H.ix[k]];if(!a||!q||/finger|thumb|index|middle|ring|pinky|ball/.test(k))continue;place=Math.max(place,len(sub(a,q)))}
  H.P.forEach((q,i)=>{const o=N.pa[i];if(o>0)stretch=Math.max(stretch,Math.abs(len(sub(q,H.P[o]))-len(sub(N.H[i],N.H[o]))))});
  for(let i=2,k=0;i<H.pos.length;i+=3,k++){if(H.pos[i]!==H.pos[i])nan++;if(-H.pos[i]>under[0]&&!loose.has(H.wi[k*4]))under=[-H.pos[i],c.n+' '+(f/60).toFixed(2)+' s '+N.names[H.wi[k*4]]]}
  // steps against the pelvis: hands, elbows, head
  const pe=H.P[H.ix.pelvis],now=['hand_l','hand_r','lowerarm_l','lowerarm_r','head','calf_l','calf_r'].map(b=>sub(H.P[H.ix[b]],pe));if(last)now.forEach((x,i)=>{const d=len(sub(x,last[i]));if(d>jump[0])jump=[d,c.n+' '+(f/60).toFixed(2)+' s '+['hand_l','hand_r','lowerarm_l','lowerarm_r','head','calf_l','calf_r'][i]]});last=now;
  for(const q of'lr')twist=Math.max(twist,Math.abs(P.B.TW[q][2]))}}
tell('joints away from the motion body',place,.5,'cm');tell('bones that change their length',stretch,.05,'cm');tell('skin under the floor, gray kid 2.1',under[0],5,'cm  '+under[1]);tell('largest step of a joint, gray kid 17.6',jump[0],22,'cm  '+jump[1]);tell('broken numbers',nan,0,'');tell('forearm roll',twist,111,'degrees');
const tw=N.names.map((b,i)=>/twist/.test(b)?i:-1).filter(i=>i>=0),wi=Buffer.from(N.wi,'base64'),wb=Buffer.from(N.ww,'base64'),ww=new Float32Array(wb.buffer.slice(wb.byteOffset,wb.byteOffset+wb.length));let live=new Set;for(let i=0;i<wi.length;i++)if(ww[i]>.01&&tw.includes(wi[i]))live.add(wi[i]);
console.log('note  twist bones that carry skin:',live.size,'of',tw.length,live.size<tw.length?'  give them weight, or wrists and shoulders twist like a candy wrapper':'');if(N.loose.length)console.log('note  these parts stay stiff until they get their own rule:',N.loose.join(', '),'. Do not film them yet, legs may come through');
console.log(frames,'frames',((Date.now()-T0)/frames).toFixed(1),'ms each.',bad?bad+' FAULTS':'all in order');process.exit(bad?1:0);
