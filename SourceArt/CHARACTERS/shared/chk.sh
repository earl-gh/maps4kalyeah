cd __WORK__
bash bp/all.sh > bp/chk_all.txt 2>&1
for k in 0 1 2 3; do node bp/skinout.js $k 4 > bp/ck_s$k.txt 2>&1 & done; wait
for k in 0 1 2 3; do node bp/poke.js $k 4 > bp/ck_p$k.txt 2>&1 & done; wait
for k in 0 1 2 3; do node jum/bag_check.js jum $k 4 > bp/ck_bj$k.txt 2>&1 & done; wait
for k in 0 1 2 3; do node jum/bag_check.js narda $k 4 > bp/ck_bn$k.txt 2>&1 & done; wait
(cd jum; node sc.js > ../bp/ck_scj.txt 2>&1)& (cd nrd; node sc.js > ../bp/ck_scn.txt 2>&1)& (node bp/rl.js > bp/ck_rl.txt 2>&1)& wait; echo ALL DONE
