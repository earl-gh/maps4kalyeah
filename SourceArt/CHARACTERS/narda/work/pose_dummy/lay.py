from PIL import Image,ImageDraw,ImageFont
import os,shutil
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);NM=['HOPSCOTCH BLINK  toss',"BLINDMAN'S FLICK  right",'ROCK PAPER DUEL  call'];N=30
w,h=520,600;im=Image.new('RGB',(2*w+6,3*(2*h+6+52)),'white');d=ImageDraw.Draw(im);y=0;i=0
for s in range(3):
    d.text((12,y+8),NM[s],fill=(20,20,20),font=F(32));y+=52
    for v in('front','your camera'):
        for c in range(2):
            im.paste(Image.open(f'ps/{i:04d}.png').convert('RGB'),(c*(w+6),y));d.text((c*(w+6)+12,y+10),('wind up','hit')[c]+', '+v,fill='white',font=F(20));i+=1
        y+=h+(6 if v=='front' else 0)
im.save('kid_poses.png')
shutil.rmtree('v',ignore_errors=True);os.makedirs('v');k=0
def fr(s,f,t):
    global k
    a=Image.new('RGB',(684,446),(20,22,25));q=ImageDraw.Draw(a);q.text((10,10),NM[s]+t,fill='white',font=F(20))
    for j in(0,1):a.paste(Image.open(f'pf/{2*(s*N+f)+j:04d}.png').convert('RGB'),(j*344,44))
    return a
for s in range(3):
    I=[fr(s,f,'') for f in range(N)];L=[fr(s,f,'   slow') for f in range(N)]
    for x in (I+[I[-1]]*12)*2+[z for z in L for _ in range(4)]+[L[-1]]*12:x.save(f'v/{k:04d}.png',compress_level=1);k+=1
sh=Image.new('RGB',(10*170,6*200))
for s in range(3):
    for j in(0,1):
        for c in range(10):sh.paste(Image.open(f'pf/{2*(s*N+c*3)+j:04d}.png').convert('RGB').resize((170,200)),(c*170,(2*s+j)*200))
sh.save('strip.png');print(k)
