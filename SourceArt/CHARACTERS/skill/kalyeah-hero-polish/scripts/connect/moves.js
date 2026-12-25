// the moves of the game as input over time. my 1 is a run, .75 a combat jog, act is crouch, or the knee slide in a run
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>B(t,a,a+.05);
module.exports=[
{n:'Idle',T:2,fn:t=>({})},
{n:'Combat jog',T:3,fn:t=>({my:.75*B(t,.4,2.3)})},
{n:'Run and sudden stop',T:3.2,fn:t=>({my:B(t,.4,2.2)})},
{n:'Turns',T:3.4,fn:t=>({mx:B(t,.4,1.5)-B(t,1.5,2.6)})},
{n:'Jog backward, quick step back',T:3,fn:t=>({my:-.75*B(t,.4,2.4),act:J(t,1.5)})},
{n:'Crouch, crouch walk',T:3,fn:t=>({act:B(t,.4,2.5),my:.75*B(t,1.1,2.2)})},
{n:'Idle jump',T:1.8,fn:t=>({jump:J(t,.4)})},
{n:'Running jump',T:3,fn:t=>({my:B(t,.4,2.6),jump:J(t,1.2)})},
{n:'Knee slide',T:3.2,fn:t=>({my:B(t,.4,2.8),act:J(t,1.3)})}];
