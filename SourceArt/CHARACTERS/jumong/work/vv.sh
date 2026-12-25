# vv.sh SETA SETB views...  : two settings under each other, 380x400 each
A="$1";B="$2";shift 2;node quick.js || exit 1
(SET="$A" timeout 60 node sj.js v0.png 380 400 5 "$@" & SET="$B" timeout 60 node sj.js v1.png 380 400 5 "$@" & wait)
python3 -c "
from PIL import Image
a=[Image.open(f'v{i}.png') for i in(0,1)];o=Image.new('RGB',(a[0].width,a[0].height*2));[o.paste(x,(0,a[0].height*i)) for i,x in enumerate(a)];o.save('v.png')"
