one(){ SA=../before2/$3/a.png;[ $1 = nar ]&&SA=../face/snar/a.png;[ $1 = jum ]&&SA=../face/sjum/a.png; python3 profile.py $1 $2.orig.json t$1/$2.json; cp tone.js t$1/; python3 skin.py $1 t$1/$2.json $SA t$1/a.png ../before2/$3/n.png t$1/n.png; if [ $1 = ing ];then cp ../before2/ing/r.png ting/r.png;python3 shoulder.py ting/inggo.json ting/inggo.json 1.7 1.7;python3 goggles.py ting/inggo.json ting/inggo.json ting;fi; }
one nar narda nrd & (cp jumong.orig.json tjum/jumong.json;cp ../before2/jum/a.png ../before2/jum/n.png tjum/;cp tone.js tjum/) & one ing inggo ing & wait

# one body, no doll joints: Jumong gets the closed net of Inggo on his own surface, then the paint is blended over every ring where parts meet
joints(){ python3 under.py $1 $2 $3 $4;for n in 1 2 3;do python3 seamfix.py $1 $2 6;done;python3 seam.py $1 $2; }
python3 lidkeep.py tjum/jumong.json 1.25 1.75
python3 net.py tjum/jumong.json ting/inggo.json tjum/jumong.json tjum/a.png
joints ting/inggo.json ting 127 > ting/joints.log 2>&1 & (cp -n ../jum/site/r.png tjum/r.png;joints tjum/jumong.json tjum 122 .6) > tjum/joints.log 2>&1 & wait;cat t*/joints.log
cp ting/{a.png,n.png,r.png,inggo.json,tone.js,gog_c.png,gog_n.png,gog_r.png} armpit.js ../ing/site/;cp ../before2/jum/w2.png tjum/;cp tjum/{a.png,n.png,w2.png,jumong.json,tone.js} armpit.js ../jum/site/;cp tnar/{a.png,n.png,narda.json,tone.js} ../nrd/site/;cp tnar/narda.json ../nrd/narda.json
