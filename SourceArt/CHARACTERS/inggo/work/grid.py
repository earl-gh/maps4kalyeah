import subprocess,sys
from PIL import Image,ImageDraw
J,az,cx,cz,s,o=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),sys.argv[6]
import math
r=math.radians(az);subprocess.run(f"FOV=2 PX=1300 COL=1 node still.js {J} - {o} g:{az}:0:{cx*math.cos(r)}:{cx*math.sin(r)}:{cz}:{s}",shell=True,check=True)
im=Image.open(o).convert('RGB');d=ImageDraw.Draw(im);n=im.width;k=n/s
for i in range(-60,220):
    if i%2==0:
        u=n/2+(i-cx)*k;v=n/2-(i-cz)*k;c=(120,20,20) if i%10==0 else (150,150,190)
        if 0<u<n:d.line([u,0,u,n],fill=c);d.text((u+2,2),str(i),fill=(0,0,120),font_size=18)
        if 0<v<n:d.line([0,v,n,v],fill=c);d.text((2,v),str(i),fill=(0,0,120),font_size=18)
im.save(o)
