# ab.sh out script...   first row: the guide only, second row: the cloth
cd __WORK__/jum; o=$1; shift; (SET='{"on":0,"k":0}' node sjd.js ../bp/c0.png 700 560 $# "$@")& (node sjd.js ../bp/c1.png 700 560 $# "$@")& wait; python3 -c "
from PIL import Image
a,b=Image.open('../bp/c0.png'),Image.open('../bp/c1.png');o=Image.new('RGB',(a.width,a.height*2));o.paste(a,(0,0));o.paste(b,(0,a.height));o.save('../bp/$o')"
