from PIL import Image,ImageDraw,ImageFont
import json,subprocess
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);M=json.load(open('a4.json'));k=0;o=0;V=subprocess.Popen('ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 800x932 -r 30 -i - -vf eq=gamma=1.3 -c:v libx264 -preset veryfast -pix_fmt yuv420p -crf 21 kid_combo.mp4'.split(),stdin=subprocess.PIPE)
I=lambda v,i:Image.open(f'H{v}_{i//210*210:03d}/{i%210:04d}.png').convert('RGB');keep={}
for key,n,nm in M:
    fr=[]
    for f in range(n):
        c=Image.new('RGB',(800,932),(18,20,23));d=ImageDraw.Draw(c);d.text((12,12),nm,fill='white',font=F(24));m=I(0,o+f);e=ImageDraw.Draw(m);e.ellipse((397,217,403,223),fill='white');c.paste(m,(0,48));c.paste(I(1,o+f),(0,492));d.text((12,56),'player camera, Deadlock style',fill='white',font=F(16));d.text((12,500),'front' if key in('dash_L','dash_R') else 'side',fill='white',font=F(16));fr.append(c)
    keep[key]=fr;loop_=key in('walk','run')
    for rep in((1,1) if loop_ else (1,1,3)):
        for c in fr:
            if rep>1:c=c.copy();ImageDraw.Draw(c).text((725,16),'slow',fill='white',font=F(20))
            for _ in range(rep):V.stdin.write(c.tobytes());k+=1
    o+=n
V.stdin.close();V.wait();print(k/30,'s')
W=[('walk',20),('run',24),('runjump',28),('dash_F',11),('dash_R',11),('dash_L',11),('dash_B',12),('dashjump',29),('walkflick',29),('runtoss',29),('runsling',24),('duel',18)]
s=Image.new('RGB',(3*540,4*330),(18,20,23))
for i,(a,f) in enumerate(W):
    c=keep[a][f];t=c.crop((100,492,700,932)).resize((409,300));s.paste(c.crop((190,150,390,450)).resize((131,197)),((i%3)*540+405,(i//3)*330+70));s.paste(t,((i%3)*540,(i//3)*330+26));ImageDraw.Draw(s).text(((i%3)*540+6,(i//3)*330+4),{m[0]:m[2] for m in M}[a],fill='white',font=F(14))
s.point(lambda v:min(255,int(255*(v/255)**.77))).save('kid_combo.png')
