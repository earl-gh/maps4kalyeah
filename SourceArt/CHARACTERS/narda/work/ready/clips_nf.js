// Narda film: every current move, no slow motion
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,W=.75,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Combat jog, sudden stop',4.4,t=>({my:W*B(t,.5,3)}));
add('Run, sudden stop',4.4,t=>({my:B(t,.5,3)}));
add('Combat jog, turn left, turn right',5,t=>({my:W*(B(t,.4,1.5)+B(t,3.6,5)),mx:W*(-B(t,1.5,2.5)+B(t,2.5,3.6))}));
add('Combat jog backward',3.4,t=>({my:-W*B(t,.4,3)}));
add('Crouch, crouch walk',4,t=>({act:B(t,.5,3.3),my:W*B(t,1.2,2.9)}));
add('Run, knee slide',4,t=>({my:B(t,.4,4),act:J(t,1.6)}));
add('Combat jog backward, quick step back',3.4,t=>({my:-W*B(t,.4,2.4),act:J(t,1.5)}));
add('Idle jump',2.8,t=>({jump:J(t,.8)}));
add('Idle jump while jogging',3.6,t=>({my:W*B(t,.4,3.6),jump:J(t,1.6)}));
add('Running jump',4,t=>({my:B(t,.4,4),jump:J(t,1.7)}));
add('Running jump, knee slide',4.6,t=>({my:B(t,.4,4.6),jump:J(t,1.4),act:J(t,2.7)}));
module.exports=C;
