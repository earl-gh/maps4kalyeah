// the kid faces the way it goes, the camera settles behind it, the player can swing the camera and the kid takes no notice
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},Y=(t,a,d,g)=>g*sm((t-a)/d),C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Run, turn right: camera comes behind',5.2,t=>({my:B(t,.2,1.95),mx:B(t,1.95,4.8)}));
add('Walk, turn left: camera comes behind',5.2,t=>({my:.75*B(t,.2,1.6),mx:-.75*B(t,1.6,4.8)}));
add('Swing the camera while running: kid does not look',5.6,t=>({my:B(t,.2,5.2),yaw:Y(t,1.0,.8,110),look:t>=1.0&&t<2.9}));
add('Look behind while walking, let go: camera returns',5.8,t=>({my:.75*B(t,.2,5.4),yaw:Y(t,1.0,.9,-170),look:t>=1.0&&t<3.1}));
add('Standing: swing the camera, kid stays',4.6,t=>({yaw:Y(t,.4,1.0,140),look:t>=.4&&t<2.4}));
add('Backward walk and jump: camera stays behind',4.0,t=>({my:-.75*B(t,.2,3.6),jump:J(t,1.5)}));
add('Running jump, turn, knee slide',5.6,t=>({my:B(t,.2,1.9),mx:-B(t,1.9,5.2),jump:J(t,1.0),act:J(t,3.4)}));
add('Run a zigzag',5.4,t=>({my:.7*B(t,.2,5.0),mx:.72*(t<.2||t>=5?0:t<1.5?1:t<2.8?-1:t<4?1:-1)}));
module.exports=C;
