// every move of the kid, short, for checks on Narda
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,W=.75,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Idle',2.5,t=>({}));
add('Combat jog',3,t=>({my:W*B(t,.4,3)}));
add('Combat jog backward',3,t=>({my:-W*B(t,.4,3)}));
add('Run',3,t=>({my:B(t,.4,3)}));
add('Run, sudden stop',3.2,t=>({my:B(t,.4,1.9)}));
add('Crouch, crouch walk',3.6,t=>({act:B(t,.4,3),my:W*B(t,1.2,2.8)}));
add('Knee slide',3.6,t=>({my:B(t,.4,3.2),act:J(t,1.5)}));
add('Quick step back',2.6,t=>({my:-W*B(t,.4,2),act:J(t,1.2)}));
add('Idle jump',2.6,t=>({jump:J(t,.8)}));
add('Running jump',3.6,t=>({my:B(t,.4,3.6),jump:J(t,1.5)}));
add('Jump backward',3,t=>({my:-W*B(t,.4,3),jump:J(t,1.2)}));
add('Turn left, right',4,t=>({my:B(t,.4,1.2)+B(t,2.4,4),mx:-B(t,1.2,2.4)}));
module.exports=C;
