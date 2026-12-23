from PIL import Image,ImageDraw,ImageFont
import glob,sys,os
O='/opt/kalyeah-hero-study/narda/out/';F=ImageFont.truetype('DejaVuSans.ttf',20)
def J(rows,out,labels,scale=1):
    I=[[Image.open(f'{O}_{x}.png').convert('RGB') for x in r] for r in rows];w,h=I[0][0].size;im=Image.new('RGB',(w*max(map(len,I)),(h+0)*len(I)),(30,30,30));d=ImageDraw.Draw(im)
    for y,r in enumerate(I):
        for x,p in enumerate(r):im.paste(p,(x*w,y*h))
        d.rectangle([0,y*h,d.textlength(labels[y],F)+12,y*h+26],fill=(0,0,0));d.text((6,y*h+2),labels[y],fill=(255,255,255),font=F)
    if scale!=1:im=im.resize((int(im.width*scale),int(im.height*scale)),Image.LANCZOS)
    im.save(O+out,quality=88)
J([[f'{w}_c{i}' for i in(0,1,3,5)] for w in('old','new')],'BA_CLOSE.jpg',['Before','After'])
J([[f'{w}_c6',f'{w}_c7',f'{w}_wrist',f'{w}_armup'] for w in('old','new')],'BA_BODY.jpg',['Before','After'])
K=[('Run',90),('Walk',60),('CrouchWalk',60),('Slide',75),('ShootRelease',60),('Piko_Throw',50),('PitikBulag_FlickL',30),('Ult_BatoPik_CastWave',50),('Knockout',60),('Run',160),('Jump',60),('Reload',30)]
for k,g in enumerate((K[:4],K[4:8],K[8:])):J([[f'{w}_k_{c}_{a}_{i}' for i in range(7)] for c,a in g for w in('old','new')],f'BA_CLIPS{k}.jpg',[f'{t} {c}' for c,a in g for t in('Before','After')],.8)
N=[('RunBack',60),('RunStrafeL',20),('RunBoost',90),('Splitter_Plant',60),('Splitter_Pull',60),('Piko_BlinkArrive',60)];J([[f'new_k_{c}_{a}_{i}' for i in range(7)] for c,a in N],'NEW_CLIPS.jpg',[c for c,a in N],.8)
B=['Branch1896','Branch2026','Blend','Fiesta','Vacation'];J([[f'{w}_{v}_{k}' for v in'ge' for w in('old','new')] for k in B],'BA_MAPS.jpg',[k+'  before, after, before, after' for k in B],.9)
