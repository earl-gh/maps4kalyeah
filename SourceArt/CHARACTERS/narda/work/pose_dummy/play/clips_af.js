// walking and jumping only
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,W=.75,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Walk',4.4,t=>({my:W*B(t,.3,3.9)}));
add('Walk, turn left, turn right',6.4,t=>({my:W*(B(t,.3,1.8)+B(t,3.6,5.9)),mx:-W*B(t,1.8,3.6)}));
add('Walk backward',3.8,t=>({my:-W*B(t,.3,3.3)}));
add('Standing jump',2.6,t=>({jump:J(t,.7)}));
add('Walking jump',4.2,t=>({my:W*B(t,.3,3.7),jump:J(t,1.5)}));
add('Walking jump, walk on, jump again',5.8,t=>({my:W*B(t,.3,5.3),jump:J(t,1.2)||J(t,3.2)}));
add('Walk, turn right, jump',5.0,t=>({my:W*B(t,.3,1.4),mx:W*B(t,1.4,4.5),jump:J(t,2.6)}));
add('Backward walking jump',4.2,t=>({my:-W*B(t,.3,3.7),jump:J(t,1.5)}));
module.exports=C;
