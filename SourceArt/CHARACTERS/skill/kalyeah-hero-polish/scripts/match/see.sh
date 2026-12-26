# see.sh SITE out : sheet, model, both; side views
. __WORK__/sculpt/bin/activate
for a in 0 45 90; do KK=46 SITE=$1 timeout 80 node hcam.js $2.$a.png $a 2>&1|grep -i err & done; wait
python3 - $2 <<'P'
import sys;from PIL import Image
n=sys.argv[1];o=lambda f:Image.open(f).convert('RGB').resize((1080,810));a,b=o('ref_jum.png'),o(n+'.0.png');c=Image.new('RGB',(2160,1620));c.paste(a,(0,0));c.paste(b,(1080,0));c.paste(Image.blend(a,b,.5),(0,810))
for i,q in enumerate(('45','90')):c.paste(o(f'{n}.{q}.png').resize((540,405)),(1080+i*540,810))
c.save(n+'.png')
P
