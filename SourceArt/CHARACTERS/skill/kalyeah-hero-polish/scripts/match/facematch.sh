# loop.sh N : fit, paint, build, render, score
. __WORK__/sculpt/bin/activate; S=__WORK__
bash two.sh > two.log 2>&1; grep -q "in the file now: OK" two.log || { tail -5 two.log; exit 1; }; grep "gap" two.log; python3 roots.py >/dev/null; for f in jumong.json a.png w2.png; do cp sjum/$f ../jum/site/$f; done; bash $S/hs/build.sh jum:jum >/dev/null 2>&1; (KK=46 SITE=../new_jum/site timeout 80 node hcam.js m$1.png 0)& (SITE=../new_jum/site node rest.js)& wait; python3 score.py m$1.png sc$1.png $2
