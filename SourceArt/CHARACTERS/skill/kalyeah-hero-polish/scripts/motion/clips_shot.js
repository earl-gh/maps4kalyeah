// two takes without a cut: every move once, a shot in every move, seven berries, then the reload
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.05?1:0,W=.75,any=(t,L)=>L.some(a=>J(t,a))?1:0;
const lab=L=>t=>{let r=L[0][1];for(const[a,n]of L)if(t>=a)r=n;return r};
const A=[.45,1.75,3.0,4.35,5.62,6.85,7.95],C_=[.50,1.95,3.15,4.15,5.55,6.58,8.72];
module.exports=[
{i:0,T:13.1,at:[200,-3000],t0:0,inset:'front',shots:A,fn:t=>({my:W*(B(t,1.45,2.75)+B(t,7.75,8.75)+B(t,10.1,13.1))-W*B(t,4.05,6.0),mx:W*B(t,2.75,4.05),act:B(t,5.55,5.60)||B(t,6.55,9.3),fire:any(t,A)}),
 lab:lab([[0,'Idle + shot'],[1.45,'Combat jog + shot'],[2.75,'Turn right + shot'],[4.05,'Jog backward + shot'],[5.5,'Quick step back + shot'],[6.5,'Crouch + shot'],[7.75,'Crouch walk + shot'],[8.8,'Reload, crouched'],[9.3,'Reload, stand up'],[10.1,'Reload on the jog'],[12.55,'Combat jog']])},
{i:1,T:9.75,at:[600,-3000],t0:6,inset:'front',shots:C_,fn:t=>({my:W*B(t,1.6,2.9)+B(t,2.9,3.95)+B(t,4.9,8.5),mx:-B(t,3.95,4.9),jump:J(t,.72)||J(t,2.15)||J(t,5.72),act:J(t,6.95),fire:any(t,C_)}),
 lab:lab([[0,'Idle jump + shot'],[1.6,'Jog jump + shot'],[2.9,'Run + shot'],[3.95,'Run, turn left + shot'],[5.3,'Running jump + shot'],[6.85,'Knee slide + shot'],[8.45,'Sudden stop + shot']])},
// all seven berries one after the other, then the reload from the waist pouch, seen from the front
{i:2,T:11.0,at:[200,-3000],t0:0,inset:'swap',shots:[.5],fn:t=>({fire:B(t,.5,6.9)}),
 lab:t=>{const n=Math.floor((t-.5)/.9)+1;return t<.5?'7 berries ready':t<6.80?'Shot '+Math.min(n,7)+' of 7':t<10.32?'Reload from the pouch':'Ready, 7 berries'}}];
