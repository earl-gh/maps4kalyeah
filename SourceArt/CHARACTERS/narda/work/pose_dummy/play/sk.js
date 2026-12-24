// true gap between the skin and the floor in a roll
require('./core.js');const K=require('./kid.json'),C=require('./clips.js');const S=new KidSkin(K);
for(const i of (process.argv[2]||'15,17').split(',')){const c=C[i],P=new KidPlayer(K,[]);let o=[];for(let f=-40;f<c.T*60;f++){const t=f/60+1e-7;P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},f<0?{}:c.fn(t)),1/60);if(P.dash&&P.dash.roll||P.rolled){S.run(P.B);const v=S.pos;let lo=1e9;const a=v||S.out||S.pos;for(let k=2;k<a.length;k+=3)lo=Math.min(lo,a[k]);o.push(lo.toFixed(0))}}console.log(c.n,'skin low cm:',o.join(' '))}
