S=__WORK__; rm -f $S/bp/b?.png $S/bp/b.png
(cd $S/nrd; [ -n "$1" ] && timeout 118 node sjn.js ../bp/b1.png 640 520 4 $1) & (cd $S/jum; [ -n "$2" ] && timeout 118 node sj.js ../bp/b2.png 640 520 4 $2) & wait
cd $S/bp; venv/bin/python -c "
from PIL import Image,os
" 2>/dev/null; venv/bin/python -c "
from PIL import Image
import os
a=[Image.open(f) for f in ('b1.png','b2.png') if os.path.exists(f)];w,h=a[0].size;o=Image.new('RGB',(w,h*len(a)))
for i,x in enumerate(a):o.paste(x,(0,h*i))
o.save('b.png')"
