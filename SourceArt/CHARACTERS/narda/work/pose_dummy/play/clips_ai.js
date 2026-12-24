// the last combat jog is back in place of the walk
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,W=.75,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Combat jog, sudden stop',4.8,t=>({my:W*(B(t,.4,1.75)+B(t,2.6,3.87))}));
add('Run, sudden stop',5.8,t=>({my:B(t,.4,2.0)+B(t,3.0,4.68)}));
add('Combat jog backward, sudden stop',3.6,t=>({my:-W*B(t,.4,2.2)}));
add('Run, stop, run again',4.6,t=>({my:B(t,.4,1.9)+B(t,2.2,3.7)}));
add('Combat jog',5.0,t=>({my:W*B(t,.6,4.0)}));
add('Combat jog, turn left, turn right',5.8,t=>({my:W*(B(t,.4,1.5)+B(t,2.4,5.0)),mx:-W*B(t,1.5,2.4)}));
add('Combat jog, run, combat jog',6.0,t=>({my:t<.4||t>=5.4?0:t<1.9?W:t<3.5?1:W}));
add('Combat jog backward',4.2,t=>({my:-W*B(t,.6,3.4)}));
add('Combat jog, crouch, combat jog',4.8,t=>({my:W*B(t,.4,4.1),act:B(t,1.5,2.8)}));
add('Combat jog backward, quick step back',3.6,t=>({my:-W*B(t,.4,3.0),act:J(t,1.5)}));
add('Idle jump while jogging',4.2,t=>({my:W*B(t,.4,3.4),jump:J(t,1.5)}));
add('Idle jump while jogging backward',4.2,t=>({my:-W*B(t,.4,3.4),jump:J(t,1.5)}));
module.exports=C;
