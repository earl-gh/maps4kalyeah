# jsheet.sh out : all moving jumps from the side, three quarter and behind, new
export CL=./clips_m.js
(node look.js jd/$1a.png 9 300 330 9:26:4:14 10:60:4:14)& (node look.js jd/$1b.png 9 300 330 11:96:4:14 14:60:4:14)& (node look.js jd/$1c.png 0 300 330 9:26:4:14 10:60:4:14)& (node look.js jd/$1d.png 0 300 330 11:96:4:14 14:60:4:14)& wait
python3 -c "
from PIL import Image
for o,a,b in(('$1S','$1a','$1b'),('$1B','$1c','$1d')):
    I=[Image.open(f'jd/{k}.png') for k in(a,b)];r=Image.new('RGB',(I[0].width,I[0].height*2));r.paste(I[0],(0,0));r.paste(I[1],(0,I[0].height));r.save(f'jd/{o}.png')"
