cd __WORK__/nrd; rm -f ../bp/b[12].png;(timeout 118 node sjn.js ../bp/b1.png 640 520 4 $1 & timeout 118 node sjn.js ../bp/b2.png 640 520 4 $2 & wait); cd ../bp; venv/bin/python -c "
from PIL import Image
a=[Image.open(f) for f in ('b1.png','b2.png')];w,h=a[0].size;o=Image.new('RGB',(w,h*2))
for i,x in enumerate(a):o.paste(x,(0,h*i))
o.save('b.png')"
