# sheet, ours, and half of each: hcmp.sh out.png
S=__WORK__/..; node hcam.js $S/h0.png 0 ${2:-soft} && (node hcam.js $S/s1.png 90 & node hcam.js $S/s2.png 45; wait) && python3 - $1 <<'P'
import sys;from PIL import Image
S='__WORK__/../';a=Image.open(S+'w/ing/ref_big.png').convert('RGB');b=Image.open(S+'h0.png').convert('RGB');c=Image.new('RGB',(2880,1080));c.paste(a,(0,0));c.paste(b,(1440,0));c.save(sys.argv[1]);Image.blend(a,b,.5).save(S+'hb.png')
P
python3 - <<'P'
# the four corners and the nose from near, one picture
from PIL import Image
S='__WORK__/../';b=Image.open(S+'h0.png').convert('RGB');c=Image.new('RGB',(1500,1000))
for i,(x,y) in enumerate(((865,400),(572,400),(1120,350),(830,540),(950,690),(520,720))):c.paste(b.crop((x-50,y-50,x+50,y+50)).resize((500,500),3),(i%3*500,i//3*500))
c.save(S+'z.png')
P
python3 - <<'P'
from PIL import Image
S='__WORK__/../';c=Image.new('RGB',(2000,1500));f=lambda n,b,s:Image.open(S+n).convert('RGB').crop(b).resize(s,3)
c.paste(f('s1.png',(0,300,500,800),(800,800)),(0,0));c.paste(f('s2.png',(300,200,1050,1000),(1200,800)),(800,0));c.paste(f('z.png',(0,0,1500,1000),(1050,700)),(0,800));c.paste(f('h0.png',(200,80,1240,1060),(743,700)),(1100,800));c.save(S+'all.png')
P
