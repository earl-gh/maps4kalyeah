from PIL import Image,ImageDraw,ImageFont
import json,os,shutil
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);M=json.load(open('a3.json'));shutil.rmtree('v4',ignore_errors=True);os.makedirs('v4');k=0;o=0;I=lambda v,i:Image.open(f'F{v}/{i:04d}.png').convert('RGB');HANDS=('toss','flick','duel','round','sling');keep={}
for key,n,nm in M:
    fr=[]
    for f in range(n):
        c=Image.new('RGB',(800,904),(18,20,23));d=ImageDraw.Draw(c);d.text((12,12),nm,fill='white',font=F(24))
        m=I(0,o+f);e=ImageDraw.Draw(m);e.ellipse((397,222,403,228),fill='white');c.paste(m,(0,52));c.paste(I(1,o+f),(0,506));c.paste(I(2,o+f),(402,506));d.text((12,62),'player camera, Deadlock style',fill='white',font=F(17));d.text((12,514),'front',fill='white',font=F(17));d.text((414,514),'hand' if key in HANDS else 'side',fill='white',font=F(17));fr.append(c)
    keep[key]=fr
    for rep in((1,1,3) if key not in('idle','run') else (1,1)):
        for c in fr:
            if rep>1:c=c.copy();ImageDraw.Draw(c).text((725,16),'slow',fill='white',font=F(20))
            for _ in range(rep):c.save(f'v4/{k:04d}.png',compress_level=1);k+=1
    o+=n
print(k/30,'s');s=Image.new('RGB',(1600,5*452))
for i,(a,f) in enumerate((('toss',13),('flick',12),('duel',15),('round',33),('sling',22),('idle',10),('run',12),('jump',12),('slide',14))):
    if i<10:s.paste(keep[a][f].crop((0,52,800,904)).resize((424,452)),((i%3)*533+54,(i//3)*452))
s.crop((0,0,1600,3*452)).save('moves.png')
