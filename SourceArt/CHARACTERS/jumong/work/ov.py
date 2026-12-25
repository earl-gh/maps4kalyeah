# the sheet, the original model and mine through one front camera, with a ruler. python3 ov.py out.png
import os,sys,subprocess
from PIL import Image,ImageDraw
W=720;SC=30.252;os.environ['PX']=str(W);os.environ['FOV']='3';subprocess.run(['python3','cmp.py','ovc.png',f'u:0:0:0:0:136.614:{SC}',f't:0:0:0:0:136.614:{SC}'])
c=Image.open('ovc.png');r=Image.open('ref_big.png').resize((W,W*3//4));H=W*3//4;y=(W-H)//2
P=[r,c.crop((0,y,W,y+H)),c.crop((0,W+y,W,W+y+H)),c.crop((W,W+y,2*W,W+y+H))];o=Image.new('RGB',(W*2,H*2))
for i,p in enumerate(P):
    p=p.convert('RGB');d=ImageDraw.Draw(p)
    if '-n' not in sys.argv:
        for py in(355,655,750,1025):d.line([0,py/2,W,py/2],fill=(0,255,255))
        for px in(303,578,862,1133,720):d.line([px/2,0,px/2,H],fill=(255,0,255))
    o.paste(p,((i%2)*W,(i//2)*H))
o.save(sys.argv[1])
