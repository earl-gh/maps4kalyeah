cd __WORK__; rm -f bp/d_*.log
for w in jum nar; do for p in 0 1 2 3; do echo "$w $p"; done; done | xargs -P 4 -L1 sh -c 'node bp/dchk.js $0 $1 4 > bp/d_$0$1.log 2>&1'
