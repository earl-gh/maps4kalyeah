# cmp.sh name : jump from the camera and the side, run from the camera and the side
cp core.js site/core.js; export CL=./clips_p.js
node look.js o27/j0.png 0 640 640 1:96:4:14 & node look.js o27/j9.png 9 640 640 1:96:4:14 & node look.js o27/r0.png 0 640 640 1:64:2:14 & node look.js o27/r9.png 9 640 640 1:64:2:14 & wait
python3 - <<'P'
from PIL import Image,ImageDraw
for n,b in(('j0',(60,150,400,640)),('j9',(100,40,620,640)),('r0',(60,150,400,640)),('r9',(100,40,620,640))):
    im=Image.open(f'o27/{n}.png');w,h=b[2]-b[0],b[3]-b[1];o=Image.new('RGB',(w*7,h*2))
    for k in range(14):
        c=im.crop((k*640+b[0],b[1],k*640+b[2],b[3]));ImageDraw.Draw(c).text((6,4),f'{k*4/53:.2f}' if n[0]=='j' else str(k),fill='red',font_size=30);o.paste(c,(k%7*w,k//7*h))
    o.save(f'o27/{n}c.png')
P
