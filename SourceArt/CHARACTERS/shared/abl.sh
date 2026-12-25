# abl.sh dir out "shots" : rows: now | live creases off | all picture creases off | also cloth motion off (guide)
cd __WORK__/$1; n=$(echo $3 | wc -w); i=0
for A in '{}' '{"w":0}' '{"w":0,"n":0}' '{"w":0,"n":0,"d":{"on":0,"k":0}}'; do i=$((i+1)); AB="$A" node abl.js ../bp/_ab$1$i.png 640 540 $n $3 & [ $((i%2)) = 0 ] && wait; done; wait
cd ../bp; venv/bin/python - "$1" "$2" <<'P'
import sys;from PIL import Image
a=[Image.open(f'_ab{sys.argv[1]}{i}.png') for i in (1,2,3,4)];w,h=a[0].size;o=Image.new('RGB',(w,h*4))
for i,x in enumerate(a):o.paste(x,(0,h*i))
o.save(sys.argv[2])
P
