// face and ribbons from near: the moves from the front, the same moves from the side, then a shot. SITE=site_close
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.05?1:0,W=.75,A=require('../nrd/clips_shot.js')[0];
const L=[[0,'Idle'],[1.2,'Combat jog'],[2.6,'Run'],[4.4,'Sudden stop'],[5.2,'Run'],[6.0,'Running jump'],[7.4,'Knee slide'],[8.6,'Idle']],lab=t=>{let r='';for(const[a,n]of L)if(t>=a)r=n;return r};
const fn=t=>({my:W*B(t,1.2,2.6)+B(t,2.6,4.4)+B(t,5.2,8.2),jump:J(t,6.1),act:J(t,7.5)}),at=[200,-3000];
module.exports=[{i:0,T:9.4,at,t0:0,ang:18,fn,lab:t=>lab(t)+', front'},{i:1,T:9.4,at,t0:0,ang:75,fn,lab:t=>lab(t)+', side'},{i:2,T:5,at,t0:0,ang:-28,fn:A.fn,lab:t=>A.lab(t)}];
if(process.env.ONE)module.exports=module.exports.filter(c=>c.i==process.env.ONE);
