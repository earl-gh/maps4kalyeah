from PIL import Image,ImageDraw,ImageFont
import glob,sys
F=ImageFont.truetype(sorted(glob.glob('/usr/share/fonts/**/*Bold*.ttf',recursive=True),key=lambda x:('Sans' not in x,len(x)))[0],34)
L=[Image.open(f'bp/t/p{i}.png').convert('RGB') for i in(1,2)];w,h=L[0].size;o=Image.new('RGB',(w,h*2));d=ImageDraw.Draw(o)
for i,m in enumerate(L):
    o.paste(m,(0,h*i))
    for k,t in enumerate(('relaxed','aiming')):
        s=('Jumong','Narda')[i]+': '+t;b=d.textbbox((w//2*k+28,h*i+22),s,font=F);d.rectangle((b[0]-12,b[1]-10,b[2]+12,b[3]+10),fill=(35,35,35));d.text((w//2*k+28,h*i+22),s,font=F,fill='white')
o.save(sys.argv[1])
