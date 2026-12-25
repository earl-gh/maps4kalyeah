f=${1:-./clips_nf.js};for g in 0,4,8 1,5,9 2,6,10 3,7,11;do ONLY=$g WH2=1 node cut.js $f ${2:-4}& done|sort;wait
