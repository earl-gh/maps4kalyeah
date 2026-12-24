// one button: what it does depends on the movement. Checks every branch
require(process.argv[2]||'./core.js');const K=require('./kid.json');let bad=0;
const go=(n,fn,want,o)=>{const P=new KidPlayer(K,[]);if(o)P.take(KidThing[o]);let got=new Set();for(let f=0;f<150;f++){P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},fn(f)),1/60);if(P.dash)got.add(P.dash.slide?(P.dash.two?'slide':'slide1'):P.dash.roll?'roll':'step');if(P.cro)got.add('crouch')}const g=[...got].join('+')||'none';if(g!=want)bad++;console.log(g==want?'ok  ':'BAD ',n.padEnd(38),g,g==want?'':'wanted '+want)};
const b=(f,a=60,z=80)=>f>=a&&f<z,S=.7071;
for(const[n,x,y]of[['forward',0,1],['left',-1,0],['right',1,0],['forward right',S,S],['forward left',-S,S]]){go('run '+n,f=>({mx:x,my:y,act:b(f)}),y>0?'slide':'roll');go('walk '+n,f=>({mx:x*.75,my:y*.75,act:b(f)}),'crouch')}
for(const[n,x,y]of[['back',0,-1],['back right',S,-S],['back left',-S,-S]]){go('walk '+n,f=>({mx:x*.75,my:y*.75,act:b(f)}),'step');go('full stick '+n,f=>({mx:x,my:y,act:b(f)}),'step');go('idle, then '+n+' and button',f=>({mx:f<60?0:x,my:f<60?0:y,act:b(f)}),'step')}
go('idle',f=>({act:b(f)}),'crouch');go('idle, then forward and button',f=>({my:f<60?0:1,act:b(f)}),'crouch');
go('crouched, then back',f=>({act:f>=60,my:f<80?0:-1}),'crouch');go('crouched, then run stick',f=>({act:f>=60,my:f<80?0:1}),'crouch');
go('run, turn right to left, button',f=>({mx:f<56?1:-1,act:b(f)}),'roll');go('button held in a slide',f=>({my:1,act:f>=60}),'slide');go('slide, jump',f=>({my:1,act:f>=60&&f<80,jump:f==78}),'slide');go('button in the air, run',f=>({my:1,jump:f==50,act:b(f,60,75)}),'none');
go('walk, button held',f=>({my:.75,act:f>=60}),'crouch');go('crouched, then walk stick',f=>({act:f>=60,my:f<80?0:.75}),'crouch');go('walk with a box',f=>({my:.75,act:b(f)}),'crouch','box');go('run with a box',f=>({my:1,act:b(f)}),'crouch','box');
console.log(bad?'BAD total '+bad:'all branches ok');
