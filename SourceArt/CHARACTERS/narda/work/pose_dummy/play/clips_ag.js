// the ready walk: same stance standing and walking. No run
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,W=.75,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Stand, walk, stop',5.6,t=>({my:W*B(t,1.1,4.4)}));
add('Stand, walk, stop, walk again',6.2,t=>({my:W*(B(t,.6,2.4)+B(t,3.4,5.4))}));
add('Walk, turn left, turn right',5.8,t=>({my:W*(B(t,.4,1.6)+B(t,3.2,5.2)),mx:-W*B(t,1.6,3.2)}));
add('Walk backward',4.2,t=>({my:-W*B(t,.6,3.4)}));
add('Standing jump',2.6,t=>({jump:J(t,.7)}));
add('Jump while walking (idle jump)',4.2,t=>({my:W*B(t,.4,3.6),jump:J(t,1.5)}));
add('Walk, turn right, idle jump',4.8,t=>({my:W*B(t,.4,1.4),mx:W*B(t,1.4,4.2),jump:J(t,2.4)}));
add('Jump while walking backward (idle jump)',4.2,t=>({my:-W*B(t,.4,3.6),jump:J(t,1.5)}));
module.exports=C;
