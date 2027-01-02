// Every move the game needs, as input for the heroes' own motion code. Runs inside the page.
// loop: one step cycle, cut at the same foot each time, so loops can be mixed. once: from the first frame to the last.
// i(t): input at time t. lead: seconds before the first kept frame. hook(P,t): a pose the motion code does not have yet.
(()=>{const W=.75,d=Math.SQRT1_2,C=[],dirs={F:[0,1],FR:[d,d],R:[1,0],BR:[d,-d],B:[0,-1],BL:[-d,-d],L:[-1,0],FL:[-d,d]};
for(const k in dirs){const[x,y]=dirs[k];C.push({n:'jog_'+k,loop:24,lead:2.2,i:()=>({mx:x*W,my:y*W})})}
for(const k of['F','FR','R','L','FL']){const[x,y]=dirs[k];C.push({n:'run_'+k,loop:20,lead:2.2,i:()=>({mx:x*1.001,my:y*1.001})})}
for(const k of['F','R','B','L']){const[x,y]=dirs[k];C.push({n:'creep_'+k,loop:24,lead:2.2,i:t=>({act:t>.3?1:0,mx:t>.8?x*W:0,my:t>.8?y*W:0})})}
C.push({n:'idle',cycle:3,lead:1.5,i:()=>({})});
C.push({n:'crouch',cycle:2,lead:1.8,i:t=>({act:t>.3?1:0})});
for(const[k,p]of[['dn',-40],['up',40]])C.push({n:'look_'+k,once:.07,lead:1.6,i:()=>({pitch:p})});
C.push({n:'jump',once:1,lead:1,i:t=>({jump:t>=1&&t<1.02})});
C.push({n:'leap',once:1,lead:2,i:t=>({my:1.001,jump:t>=2&&t<2.02})});
C.push({n:'slide',once:1.35,lead:2,i:t=>({my:1.001,act:t>=2&&t<2.9?1:0})});
for(const[k,p]of[['dn',-38],['mid',0],['up',38]])C.push({n:'shoot_'+k,once:1.9,lead:1.2,i:t=>({pitch:p,fire:t>=1.2})});
C.push({n:'reload',once:3.6,lead:1,ammo:1,i:t=>({fire:t>=1&&t<1.75})});
C.push({n:'plant',once:16/30,lead:1.9,plant:1,i:t=>({act:t>.3?1:0})});
window.HEROCLIPS=C})();
