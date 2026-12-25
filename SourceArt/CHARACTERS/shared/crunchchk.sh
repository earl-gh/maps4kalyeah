cd __WORK__
node bp/face_dump.js jum/site/jumong.json JumongHero bp/t/fd_jum.json nrd/site/core.js nrd/site/narda.js jum/site/jumong.js; node bp/face_dump.js nrd/site/narda.json NardaHero bp/t/fd_nrd.json nrd/site/core.js nrd/site/narda.js
for h in nrd jum; do bp/venv/bin/python bp/crunch.py $h bp/t/fd_$h.json check; done > bp/ck_crunch.txt; cat bp/ck_crunch.txt
