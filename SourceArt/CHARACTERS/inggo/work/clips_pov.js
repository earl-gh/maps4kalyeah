// one take without a cut from the game camera: all moves, then a shot in every move, with both reloads
const [A,C_]=require('../nrd/clips_shot.js'),B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.05?1:0,W=.75,M=14,E1=M+A.T,E2=E1+9.0;
const L=[[0,'Idle'],[1,'Combat jog'],[2.6,'Turn left'],[3.6,'Turn right'],[4.6,'Run'],[6.6,'Sudden stop'],[7.5,'Run'],[8.5,'Running jump'],[10.1,'Knee slide'],[11.0,'Run'],[11.6,'Jog backward'],[12.5,'Quick step back'],[13.3,'Idle']];
const lab=t=>{let r='';for(const[a,n]of L)if(t>=a)r=n;return r};
const mv=t=>({my:W*B(t,1,2.6)+B(t,4.6,6.6)+B(t,7.5,11.5)-W*B(t,11.6,13.1),mx:W*(-B(t,2.6,3.6)+B(t,3.6,4.6)),jump:J(t,8.6),act:J(t,10.2)||J(t,12.5)});
module.exports=[{i:0,T:E2+3.9,at:(process.env.AT||'200,-3000').split(',').map(Number),t0:0,inset:'upper',fn:t=>t<M?mv(t):t<E1?A.fn(t-M):t<E2?C_.fn(t-E1):{},lab:t=>t<M?lab(t):t<E1?A.lab(t-M):t<E2?C_.lab(t-E1):t<E2+3.25?'Reload from the pouch':'Ready, 7 berries'}];
