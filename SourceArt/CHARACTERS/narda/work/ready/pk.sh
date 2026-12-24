# pk.sh : poke check of all moves on 4 cores
f=${1:-./clips_n.js}; for g in 0,4,8 1,5,9 2,6,10 3,7,11;do ONLY=$g node poke.js $f ${2:-3} & done|sort;wait
