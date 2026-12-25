S=__WORK__; cd $S/jum; rm -f vid/*.mp4; mkdir -p $S/nrd/vidn; rm -f $S/nrd/vidn/*.mp4
for k in 0 1 2 3; do CL=./clips_j.js SEG=2 node film.js vid 1280 720 60 $k 4 >> vid/log2 2>&1 & done; wait
(node spin.js vid/b_a_towel.mp4 back 5 "Good Morning towel" "Cotton loops, flat woven band, no shine"; node spin.js vid/b_b_pouch.mp4 waist 4 "Cotton sando and shorts" "Fewer, wider folds. The hems fall like cloth") &
(node ammo.js vid/b_c_berry.mp4 $1 $2 "Berry ammo" "From the pouch into the leather"; node spin.js vid/b_d_legs.mp4 near:1:-40:125:calf_r:45 4 "Whole legs" "Full thigh up to the hip inside the shorts") &
(cd $S/nrd; CL=./clips_n.js SEG=2 node film.js vidn 1280 720 60 0 2) & (cd $S/nrd; CL=./clips_n.js SEG=2 node film.js vidn 1280 720 60 1 2) & wait
cd $S/nrd; (node spin.js vidn/a1.mp4 near:7:-35:80:neck_01:70 4 "Shoulders and collar" "Raised to the original height, chest skin in the collar") & (node spin.js vidn/a2.mp4 near:aim:35:75:upperarm_l:-45 4 "Open sleeves" "One layer of cotton, whole arm inside, no seam") & (node spin.js vidn/b.mp4 waist 5 "Shirt hem and berry pouch" "Soft cotton, open below") & wait; echo ALL
