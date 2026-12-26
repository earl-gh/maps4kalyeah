// a short stand in for the film: the same three states, so a look takes one minute
const mv=t=>t<1.2?{}:t<3?{my:1}:{fire:t>3.4,aim:t>3.2};module.exports=[{i:0,T:5,fn:mv,lab:t=>t<1.2?'Idle':t<3?'Combat jog':'Idle + shot'}];
