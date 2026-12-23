from PIL import Image,ImageDraw,ImageFont
import json,os,shutil
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s);M=json.load(open('an.json'));NM=dict(toss='HOPSCOTCH BLINK: toss',hop='HOPSCOTCH BLINK: hop',duel='ROCK PAPER DUEL: call');tot=sum(n for _,n in M)
shutil.rmtree('v2',ignore_errors=True);os.makedirs('v2');k=0;I=lambda i:Image.open(f'fin/{i:04d}.png').convert('RGB')
def put(a,b,t,la,lb,rep=1):
    global k
    c=Image.new('RGB',(884,580),(18,20,23));d=ImageDraw.Draw(c);d.text((12,12),t,fill='white',font=F(24));c.paste(a,(0,56));c.paste(b,(444,56));d.text((12,66),la,fill='white',font=F(17));d.text((456,66),lb,fill='white',font=F(17))
    for _ in range(rep):c.save(f'v2/{k:04d}.png',compress_level=1);k+=1
nt=M[0][1]
for rep,l in((1,2),(3,1)):
    for _ in range(l):
        for f in range(nt):put(I(2*tot+min(f,29)),I(2*f+1),'SAME SKILL'+('  slow' if rep>1 else ''),'before: stiff','now: real motion + anime',rep)
        put(I(2*tot+29),I(2*(nt-1)+1),'SAME SKILL','before: stiff','now: real motion + anime',8)
o=0
for key,n in M:
    for rep,l in((1,2),(3,1)):
        for _ in range(l):
            for f in range(n):put(I(2*(o+f)+1),I(2*(o+f)),NM[key]+('  slow' if rep>1 else ''),'front','player camera',rep)
            put(I(2*(o+n-1)+1),I(2*(o+n-1)),NM[key],'front','player camera',8)
    o+=n
print(k,'frames',k/30,'s')
s=Image.new('RGB',(5*300,4*354))
o=0;rows=[('toss',(3,9,12,15,20),1),('toss',(3,9,12,15,20),0),('hop',(3,8,16,24,36),1),('duel',(2,9,13,16,28),1)];st={};q=0
for a,n in M:st[a]=q;q+=n
for r,(a,fs,v) in enumerate(rows):
    for c,f in enumerate(fs):s.paste(I(2*(st[a]+f)+v).resize((300,354)),(300*c,354*r))
s.save('fin.png')
