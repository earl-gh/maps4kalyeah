# bash faceall.sh nar|jum : fit, paint, crunch last, pictures. A finished hero gets the face of his sheet
# Before: a folder __WORK__/face with these scripts. In it ref_nar.png (crop.py, never in a repo), keep_nar with the untouched j.json (the HERO.json), a.png, r.png, n.png and w2.png,
# and snar, a full copy of the site of the hero. The result stands in snar. Copy HERO.json, a.png and w2.png into the site by hand after you looked at the pictures
n=$1;[ $n = nar ]&&{ d=nrd;j=narda;c=NardaHero;x="";}||{ d=jum;j=jumong;c=JumongHero;x=s$n/jumong.js;}
python3 facefit.py $n | grep -v outline
cp keep_$n/w2.png s$n/w2.png;grep -oE "class [A-Z][A-Za-z]+ extends [A-Za-z.]+" s$n/$j.js|head -3
mkdir -p cr_$n/$d;rm -f cr_$n/$d/site;ln -s ../../s$n cr_$n/$d/site
node ../n43/face_dump.js s$n/$j.json $c cr_$n/d.json s$n/core.js s$n/narda.js $x && (cd cr_$n;python3 ../../n43/crunch.py $d d.json;python3 ../../n43/crunch.py $d d.json check)
bash look.sh $n
