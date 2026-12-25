// node face_dump.js HERO.json CLASS OUT.json core.js narda.js [hero.js]: the face as plain numbers for crunch.py and frown_wide.py
const fs=require('fs'),path=require('path'),[f,c,o,...js]=process.argv.slice(2);js.forEach(j=>require(path.resolve(j)));const N=JSON.parse(fs.readFileSync(f)),H=new global[c](N),V=H.V0||H.V;
fs.writeFileSync(o,JSON.stringify({V:Array.from(V),T:Array.from(H.T||H.D.T),uv:Array.from(H.uv||H.D.uv),src:Array.from(H.src),part:N.part,eyes:{l:N.eyes.l.c,r:N.eyes.r.c},ball:[...N.eyes.l.i,...N.eyes.r.i],grp:N.grp}));
