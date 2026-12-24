// backward jump with the walking jump physics, and the camera rules: the camera leads, the body follows. Hold look: the camera turns alone
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},Y=(t,a,d,g)=>g*sm((t-a)/d),C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Backward jump, same physics as the walking jump',5.0,t=>({my:-.75*B(t,.2,4.6),jump:J(t,1.0)||J(t,2.9)}));
add('Walking jump, to compare',3.2,t=>({my:.75*B(t,.2,2.8),jump:J(t,1.0)}));
add('Standing: camera turns, head and chest first, then feet',4.4,t=>({yaw:Y(t,.5,1.1,120)+Y(t,2.4,1.1,-120)}));
add('Run to the side: camera stays, kid looks where it points',3.6,t=>({mx:B(t,.2,3.2)}));
add('Run and turn the camera: kid follows the camera',4.4,t=>({my:B(t,.2,4.0),yaw:Y(t,1.1,1.2,110)}));
add('Hold LOOK while running: only camera and head turn',5.4,t=>({my:B(t,.2,5.0),yaw:Y(t,1.0,.8,130),look:t>=1.0&&t<3.0}));
add('Hold LOOK while walking: look behind, let go',5.4,t=>({my:.75*B(t,.2,5.0),yaw:Y(t,1.0,.9,-170),look:t>=1.0&&t<3.0}));
add('Hold LOOK in a running jump',4.0,t=>({my:B(t,.2,3.6),jump:J(t,1.2),yaw:Y(t,1.2,.5,90),look:t>=1.2&&t<2.1}));
module.exports=C;
