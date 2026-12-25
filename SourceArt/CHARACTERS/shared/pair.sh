cd __WORK__
(cd jum; timeout 100 node face.js ../bp/t/p1.png 900 720 2 13 -8 -4 head 36 15 60 >/dev/null)& (cd nrd; timeout 100 node face.js ../bp/t/p2.png 900 720 2 13 -8 -4 head 36 15 60 >/dev/null)& (cd jum; timeout 100 node face.js ../bp/t/p3.png 900 720 2 13 "25,-50" -2 head 44 60 >/dev/null)& (cd nrd; timeout 100 node face.js ../bp/t/p4.png 900 720 2 13 "25,-50" -2 head 44 60 >/dev/null)& wait
ffmpeg -y -v error -i bp/t/p1.png -i bp/t/p2.png -i bp/t/p3.png -i bp/t/p4.png -filter_complex "[0][1]vstack[a];[2][3]vstack[b];[a][b]hstack,scale=2400:-1" bp/t/p.png
