S=__WORK__; V=$S/bp/v4; mkdir -p $V; cd $S/bp
cat > $V/jobs.txt <<'J'
jum|1|13|0.4|3.2|-14|0|head|80|Aiming with one eye shut|Nose crunch, iris in the middle
jum|2|R1|2.8|6.8|-20|0|head|100|Eyes while reloading|Only the head bows, the eyes stay normal
jum|3|R2|3.1|7.1|40|0|spine_03|225|Reload while jogging|The left arm keeps its own swing
jum|4|R3|3.0|7.0|-50|0|spine_03|230|Reload while running|The left arm keeps its own swing
jum|5|13|6.4|10.6|0|0|spine_03|205|Reload after the last shot|No reload pose for the left hand
nrd|6|13|0.4|3.2|-14|0|head|80|Narda: aiming with one eye shut|Her nose crunch is back
nrd|7|R1|2.8|6.8|-20|0|head|100|Narda: eyes while reloading|Same fix
nrd|8|R2|3.1|7.1|40|0|spine_03|225|Narda: reload while jogging|Same fix
J
one(){ IFS='|' read -r h n k a b az el bo d l s <<< "$1"; (cd $S/$h; node take.js $V/$n.mp4 $k $a $b $az $el $bo $d "$l" "$s"); }; export -f one; export S V
[ -n "$1" ] && grep -E "^[a-z]+\|($1)\|" $V/jobs.txt > $V/j.txt || cp $V/jobs.txt $V/j.txt
tr '\n' '\0' < $V/j.txt | xargs -0 -P 4 -I{} bash -c 'one "$1"' _ {}
for i in 1 2 3 4 5 6 7 8; do echo "file '$V/$i.mp4'"; done > $V/l.txt; ffmpeg -y -loglevel error -f concat -safe 0 -i $V/l.txt -c copy $S/Eyes_and_left_hand.mp4; echo FILM
