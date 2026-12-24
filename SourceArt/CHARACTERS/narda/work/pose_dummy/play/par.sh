for h in stick pipe post pole ball log box crate;do node hold.js $h & done
(node ground.js > gr.v6)& (node jit.js|tail -1 > jit.v6)& (node slip.js|grep -v " 0.0 cm" > slip.v6)& (node rules.js > rules.v6)& (node soak.js 7 40|tail -1 >soak.v6)&
wait; cut -c1-215 gr.v6; cat jit.v6 slip.v6 rules.v6 soak.v6
