S=__WORK__; cd $S
for a in "5 92 122" "10 160 184" "4 40 100";do node bp/drawn.js $a & done > bp/ck_drawn.txt; wait
for k in 0 1 2 3; do node bp/skinout.js $k 4 > bp/ck_s$k.txt 2>&1 & done; wait
for k in 0 1 2 3; do node jum/bag_check.js jum $k 4 > bp/ck_bj$k.txt 2>&1 & done; wait
for k in 0 1 2 3; do node bp/dchk.js jum $k 4 > bp/d_jum$k.log 2>&1 & done; wait; echo CHECKS
cd $S/jum; rm -f vid/*.mp4
for k in 0 1 2 3; do CL=./clips_j.js SEG=2 node film.js vid 1280 720 60 $k 4 >> vid/log2 2>&1 & done; wait
node spin.js vid/b_a_towel.mp4 back 5 "Good Morning towel" "Cotton loops, flat woven band, no shine" &
node spin.js vid/b_b_pouch.mp4 waist 4 "Cotton sando and shorts" "Fewer, wider folds. The hems fall like cloth" &
node ammo.js vid/b_c_berry.mp4 9.5 13 "Berry ammo" "From the pouch into the leather" &
node spin.js vid/b_d_legs.mp4 near:1:-40:125:calf_r:45 4 "Whole legs" "Full thigh up to the hip inside the shorts" & wait; echo FILM
