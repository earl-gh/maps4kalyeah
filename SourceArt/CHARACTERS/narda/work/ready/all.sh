# every check of the finished hero, four at a time. Results in _r_*.txt
rm -f _r_*.txt;run(){ n=$1;shift;echo "( $* ) > _r_$n.txt 2>&1"; }
{ for g in 0,5,9 1,6,8 2,4,7 3,10;do run cut_${g%%,*} "ONLY=$g node cut.js ./clips_nf.js 4";done
for g in 0,5,9 1,6,8 2,4,7 3,10;do run see_${g%%,*} "node see.js $g 8";done
for f in hj slip kn samek2 jolt vol vol2 colf;do run $f "node $f.js";done
for c in 0 1 2 3 4 5 6 7 8 9 10;do run sl2_$c "node sl2.js $c";done; } | xargs -d '\n' -P 4 -I{} bash -c '{}'
