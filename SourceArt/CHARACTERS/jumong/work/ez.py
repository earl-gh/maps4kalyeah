# eyes enlarged: sheet and new at one scale
import os,subprocess
from PIL import Image,ImageDraw
SC=30.252/2.2;os.environ['PX']='1100';os.environ['FOV']='3'
subprocess.run(['python3','cmp.py','ezc.png',f'u:0:0:5.3:0:141.2:{SC}',f't:0:0:5.3:0:141.2:{SC}'])
c=Image.open('ezc.png');W=1100;k=W/(SC*47.6);w=SC*47.6;r=Image.open('ref_big.png');cx=720+5.3*47.6;cy=355-.7*47.6
r=r.crop((int(cx-w/2),int(cy-w/2),int(cx+w/2),int(cy+w/2))).resize((W,W),3);r2=Image.open('ref_big.png');cx=720-5.3*47.6;r2=r2.crop((int(cx-w/2),int(cy-w/2),int(cx+w/2),int(cy+w/2))).transpose(0).resize((W,W),3)
o=Image.new('RGB',(W*3,760));[o.paste(p.crop((0,130,W,890)),(i*W,0)) for i,p in enumerate((r2,c.crop((0,W,W,2*W)),c.crop((W,W,2*W,2*W))))];o.save('ez.png')
