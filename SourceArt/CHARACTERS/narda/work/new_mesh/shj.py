# the shoulder joint where a body has it: 3 to 4 cm under the skin of the shoulder, not 7. The elbow stays, the twist joints move along
import json
d=json.load(open('narda.json'));n=d['names'];H=d['H'];o={}
for q,s in(('l',1),('r',-1)):
    h=lambda b:H[n.index(b+q)];A,E=h('upperarm_'),h('lowerarm_');N=[A[0]-s*.3,A[1]-.4,A[2]+2.4];o['upperarm_'+q]=N
    for t in('upperarm_twist_01_','upperarm_twist_02_'):
        p=h(t);L=sum((E[k]-A[k])**2 for k in range(3));u=sum((p[k]-A[k])*(E[k]-A[k]) for k in range(3))/L;o[t+q]=[p[k]+(N[k]-A[k])*(1-u) for k in range(3)]
json.dump(o,open('shj.json','w'));print(o)
