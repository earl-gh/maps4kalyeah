set -e; S=__WORK__; K=$S/sk/kalyeah-hero-polish; G=/home/user/maps4kalyeah/SourceArt/CHARACTERS
put(){ sed "s#$S#__WORK__#g" "$1" > "$2"; }
for f in drape.js narda.js page.py spin.js berry.js film.js;do put $S/nrd/$f $K/scripts/motion/$f;done
for f in sleeve.py shoulder.py mats.py;do put $S/n43/$f $K/scripts/mesh/$f;done
put $S/bp/shom.py $K/scripts/mesh/shom.py; put $S/jum/waist.py $K/scripts/match/waist.py; put $S/bp/skinout.js $K/scripts/measure/skin_out.js; put $S/bp/poke.js $K/scripts/measure/poke_shirt.js; put $S/bp/onew.py $K/scripts/measure/old_and_new.py
cp $S/nrd/narda.json $K/assets/kit/narda/film/; cp $S/nrd/site/a.png $S/nrd/site/n.png $K/assets/kit/narda/film/; cp $S/bp/bk/narda_lid.json $S/n43/shoulder.npz $K/assets/kit/narda/mesh/
cp $G/CHARACTER_GUIDE.md $K/references/guide.md
grep -rl "$S" $K || true
put $S/nrd/core.js $K/scripts/motion/core.js; put $S/jum/site/jumong.js $K/scripts/match/jumong.js
put $S/bp/shl.js $K/scripts/measure/shoulder_measure.js; sed "s#'./shl.js'#'./shoulder_measure.js'#" $S/bp/shsum.js > $K/scripts/measure/shoulder_check.js; put $S/bp/towc.js $K/scripts/measure/towel_check.js
grep -rl "$S" $K || true
sed "s#'./shl.js'#'./shoulder_measure.js'#" $S/bp/start.js > $K/scripts/measure/reload_start.js

sed "s#'./shl.js'#'./shoulder_measure.js'#" $S/bp/left.js > $K/scripts/measure/left_arm.js
