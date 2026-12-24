sed "s/slHip:26/slHip:$1/" core.js > tq_$1.js; sed "s#require('./core.js')#require(process.argv[2])#" sl.js > slq.js; echo "$1
$(node slq.js ./tq_$1.js | cut -c1-140|grep -E 'hold|down|rough|hill up|stairs')"; rm tq_$1.js
