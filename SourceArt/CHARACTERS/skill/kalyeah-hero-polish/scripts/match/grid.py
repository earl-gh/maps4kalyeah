# zoom with ruler: python3 grid.py in.png out.png x0 y0 x1 y1 zoom
import sys
from PIL import Image,ImageDraw
i,o,*b=sys.argv[1:];x0,y0,x1,y1,z=map(int,b);a=Image.open(i).convert('RGB').crop((x0,y0,x1,y1)).resize(((x1-x0)*z,(y1-y0)*z),Image.BICUBIC);d=ImageDraw.Draw(a)
for x in range((x0+19)//20*20,x1,20):d.line([((x-x0)*z,0),((x-x0)*z,a.height)],fill=(0,255,255) if x%100==0 else (0,110,110),width=1);d.text(((x-x0)*z+2,2),str(x),fill=(255,255,0)) if x%40==0 else 0
for y in range((y0+19)//20*20,y1,20):d.line([(0,(y-y0)*z),(a.width,(y-y0)*z)],fill=(0,255,255) if y%100==0 else (0,110,110),width=1);d.text((2,(y-y0)*z+1),str(y),fill=(255,255,0))
a.save(o)
