// ground and grip test: label, small line, seconds, input by time. All at normal speed
const B=(t,a,b)=>t>=a&&t<b?1:0,once=(t,a)=>t>=a&&t<a+1/60-1e-6,C=[],add=(n,sub,T,fn,o)=>C.push(Object.assign({n,sub,T,fn},o));
add('Walk up and over a hill','18 degree slope',10.6,t=>({my:.75*B(t,.3,10)}),{terr:'hill',inset:'feet'});
add('Run up and down a hill','18 degree slope',5.2,t=>({my:B(t,.2,4.6)}),{terr:'hill',inset:'feet'});
add('Walk across a slope','15 degrees to the side',4.2,t=>({my:.75*B(t,.2,3.4)}),{terr:'side',inset:'back'});
add('Walk on uneven ground','Bumps up to 13 cm',5.2,t=>({my:.75*B(t,.2,4.4)}),{terr:'rough',inset:'feet'});
add('Stop on uneven ground','Each foot finds its own height',5.6,t=>({my:.75*(B(t,.2,1)+B(t,2.2,3)+B(t,4.2,4.7))}),{terr:'rough',inset:'feet'});
add('Run on uneven ground','Bumps up to 13 cm',3.8,t=>({my:B(t,.2,2.8)}),{terr:'rough',inset:'feet'});
add('Running jump up a hill','Lands on the slope',3.6,t=>({my:B(t,.1,2.8),jump:once(t,1.1)}),{terr:'hill',inset:'body'});
add('Stairs, up and down','15 cm steps',11.4,t=>({my:.75*(B(t,.2,3.4)+B(t,4.2,8.2)+B(t,9,10.8))}),{terr:'stair',inset:'feet'});
for(const [h,n,s,sp] of [['stick','Thin stick','1.8 cm thick, 0.2 kg',1],['pipe','Pipe','4.8 cm thick, 2 kg',1],['post','Thick post','8.4 cm thick, 5 kg',1],['pole','Pole, two hands','3.4 cm thick, 2 kg',1],['ball','Big ball','26 cm wide, 0.5 kg',1],['log','Log','17 cm thick, 9 kg',1],['box','Light box','30 cm wide, 4 kg',1],['crate','Heavy crate','38 cm wide, 14 kg',1]])
 add(n,s,4.4,t=>({my:t<.8?0:t<2.3?.75:t<3.6?1:0}),{hold:h,inset:'hands'});
add('Heavy crate up a hill','14 kg, 18 degree slope',6,t=>({my:.8*B(t,.2,5.6)}),{hold:'crate',terr:'hill',inset:'body'});
C.forEach((c,i)=>{c.i=i;c.t0=i*2.7});module.exports=C;
