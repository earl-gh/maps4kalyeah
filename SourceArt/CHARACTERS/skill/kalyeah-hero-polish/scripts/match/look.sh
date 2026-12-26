# look.sh nar|jum : sheet, model, both; side views; blink
n=$1;[ $n = nar ]&&K=54||K=46
(KK=$K SITE=s$n node hcam.js $n.0.png 0)&(KK=$K SITE=s$n node hcam.js $n.45.png 45)&(KK=$K SITE=s$n node hcam.js $n.90.png 90)&wait
python3 - $n <<'P'
import sys;from PIL import Image
n=sys.argv[1];o=lambda f:Image.open(f).convert('RGB').resize((1080,810));a,b=o('ref_%s.png'%n),o(n+'.0.png');c=Image.new('RGB',(2160,1620));c.paste(a,(0,0));c.paste(b,(1080,0));c.paste(Image.blend(a,b,.5),(0,810))
for i,q in enumerate(('45','90')):c.paste(o(f'{n}.{q}.png').resize((540,405)),(1080+i*540,810))
c.save(n+'.png')
P
