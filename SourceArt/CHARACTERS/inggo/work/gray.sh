# his head without paint, soft and game light: shape faults show here. gray.sh out.png
S=__WORK__/..;rm -rf site_g;cp -r site site_g;python3 -c "
from PIL import Image
for n in('a.png',):
    im=Image.open('site_g/'+n);Image.new(im.mode,im.size,(176,150,130,255)[:len(im.getbands())]).save('site_g/'+n)"
i=0;for a in 0 35 -35 65;do SITE=site_g node hcam.js $S/gg$i.png $a game & node hcam.js $S/gc$i.png $a game & i=$((i+1));[ $i = 2 ]&&wait;done;wait
python3 - $1 <<'P'
import sys;from PIL import Image
S='__WORK__/../';c=Image.new('RGB',(2880,1080))
for i in range(4):
    for j,n in enumerate('gc'):c.paste(Image.open(S+f'g{n}{i}.png').convert('RGB').resize((720,540),3),(i*720,j*540))
c.save(sys.argv[1])
P
