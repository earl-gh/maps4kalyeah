S=__WORK__; cd $S/jum; rm -f vid/*.mp4; mkdir -p $S/nrd/vidn; rm -f $S/nrd/vidn/*.mp4
for k in 0 1 2 3; do CL=./clips_j.js SEG=2 node film.js vid 1280 720 60 $k 4 >> vid/log2 2>&1 & done; wait
(node spin.js vid/b_a_towel.mp4 back 5 "Good Morning towel" "Cotton loops, flat woven band, no shine"; node spin.js vid/b_b_pouch.mp4 waist 4 "Cotton sando and shorts" "Fewer, wider folds. The hems fall like cloth") &
(node ammo.js vid/b_c_berry.mp4 $1 $2 "Berry ammo" "From the pouch into the leather") &
(cd $S/nrd; CL=./clips_n.js SEG=2 node film.js vidn 1280 720 60 0 2) & (cd $S/nrd; CL=./clips_n.js SEG=2 node film.js vidn 1280 720 60 1 2) & wait
cd $S/nrd; node spin.js vidn/b.mp4 waist 5 "Narda" "New cotton shirt hem, berry pouch"; echo ALL
