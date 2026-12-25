cd __WORK__/nrd; python3 page.py; rm -f ../bp/b[12].png;(timeout 118 node sjn.js ../bp/b1.png 640 520 4 shoot:60:-10:0:upperarm_l:70 shoot:60:-50:0:upperarm_r:70 shoot:60:30:0:upperarm_l:70 run:85:-50:0:upperarm_r:70 & timeout 118 node sjn.js ../bp/b2.png 640 520 4 jump:85:-30:0:upperarm_r:80 k9:195:140:0:upperarm_l:70 idle:40:-10:0:lowerarm_r:60 idle:40:60:0:lowerarm_l:60 & wait); cd ../bp; venv/bin/python -c "
from PIL import Image
a=[Image.open(f) for f in ('b1.png','b2.png')];w,h=a[0].size;o=Image.new('RGB',(w,h*2))
for i,x in enumerate(a):o.paste(x,(0,h*i))
o.save('b.png')"
