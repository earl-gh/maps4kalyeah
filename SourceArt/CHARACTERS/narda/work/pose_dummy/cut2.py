from PIL import Image,ImageDraw,ImageFont
import json,os,shutil
from act2 import CL
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);M=json.load(open('c2.json'));shutil.rmtree('v3',ignore_errors=True);os.makedirs('v3');k=0;o=0;I=lambda i:Image.open(f'c2/{i:04d}.png').convert('RGB')
for key,n in M:
    fr=[]
    for f in range(n):
        c=Image.new('RGB',(884,580),(18,20,23));d=ImageDraw.Draw(c);d.text((12,12),CL[key]['name'],fill='white',font=F(24));c.paste(I(2*(o+f)),(0,56));c.paste(I(2*(o+f)+1),(444,56));d.text((12,66),'hero camera',fill='white',font=F(17));d.text((456,66),'player camera',fill='white',font=F(17));fr.append(c)
    for rep in(1,1,3):
        for c in fr:
            if rep>1:c=c.copy();ImageDraw.Draw(c).text((780,16),'slow',fill='white',font=F(20))
            for _ in range(rep):c.save(f'v3/{k:04d}.png',compress_level=1);k+=1
    o+=n
print(k/30,'s')
NM=['Idle','Toss: wind up','Toss: hit','Toss: piko finish','Flick: hide','Flick: finish','Duel: charge','Duel: call','Duel: stare','Rock','Paper','Scissors'];s=Image.new('RGB',(1200,4*480));d=ImageDraw.Draw(s)
for i,t in enumerate(NM):x,y=400*(i%3),480*(i//3);s.paste(Image.open(f'st/{i:04d}.png').convert('RGB'),(x,y));d.text((x+12,y+10),t,fill='white',font=F(22))
s.save('kid_cool_poses.png')
