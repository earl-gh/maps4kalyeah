. __WORK__/sculpt/bin/activate
python3 facefit.py jum || exit 1
cp ../jum/accepted_face/w2.png sjum/w2.png; mkdir -p cr_jum/jum;rm -f cr_jum/jum/site;ln -s ../../sjum cr_jum/jum/site
node ../n43/face_dump.js sjum/jumong.json JumongHero cr_jum/d.json sjum/core.js sjum/narda.js sjum/jumong.js && (cd cr_jum;python3 ../../n43/crunch.py jum d.json|tail -3;python3 ../../n43/crunch.py jum d.json check|tail -4)
bash see.sh sjum new
