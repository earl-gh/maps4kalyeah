import json,sys,glob
from PIL import Image,ImageDraw,ImageFont
F=lambda s,b=1:ImageFont.truetype(glob.glob('/usr/share/fonts/**/DejaVuSans%s.ttf'%('-Bold' if b else ''),recursive=True)[0],s)
for h,N,ref in(('nar','Narda','../face/ref_nar.png'),('ing','Inggo','../ing/ref_big.png')):
    S=json.load(open(f'map/{h}_score.json'));sm=[k for k in S if k[:5] in('shade','mouth','glint','nostr','line ')];av=lambda K:sum(S[k][0] for k in K)/len(K);m=av(list(S));big=[k for k in S if k not in sm];print(N,round(m,1),len(big),round(av(big),1),len(sm),round(av(sm),1));o=Image.new('RGB',(2400,1960),(15,15,17));d=ImageDraw.Draw(o);O=Image.open(f'map/{h}_O.png')
    d.text((30,18),f'{N}: face silhouette map',(255,255,255),F(46));d.text((30,78),f'Face shapes: {av(big):.0f}%     Small shadows and eye shine: {av(sm):.0f}%     All {len(S)} parts: {m:.0f}%',(255,215,90),F(36))
    box=(0,115,1440,1025);f=lambda i,s:i.convert('RGB').crop(box).resize(s,Image.LANCZOS)
    for i,(im,t) in enumerate(((Image.open(f'map/{h}_A.png'),'Character sheet'),(Image.open(f'map/{h}_B.png'),'Our model'),(Image.blend(Image.open(ref).convert('RGB'),O,.5),'On top of the sheet'))):
        x=20+i*793;o.paste(f(im,(773,488)),(x,185));d.rectangle((x,140,x+773,184),fill=(40,40,46));d.text((x+12,146),t,(255,255,255),F(28))
    o.paste(f(O,(1566,990)),(20,745));d.rectangle((20,697,1586,744),fill=(40,40,46));d.text((32,704),'One on top of the other',(255,255,255),F(28))
    for x,c,t in((40,(60,170,90),'match'),(260,(255,60,60),'only on the sheet'),(660,(70,130,255),'only on our model')):d.rectangle((x,1760,x+44,1804),fill=c);d.text((x+58,1764),t,(255,255,255),F(28))
    y=704;d.text((1620,y),'Match of each part',(255,255,255),F(30));y+=56
    for k,v in sorted(S.items(),key=lambda q:-q[1][0]):
        p=v[0];c=(70,190,100) if p>=90 else (235,190,60) if p>=75 else (240,80,70);d.text((1620,y),(lambda q:q[0].upper()+q[1:])(('left ' if 'his left' in k else 'right ' if 'his right' in k else '')+k.replace(' his left','').replace(' his right','').replace('glint','eye shine')),(230,230,230),F(24,0));d.rectangle((1985,y+3,1985+270,y+26),fill=(45,45,50));d.rectangle((1985,y+3,1985+2.7*p,y+26),fill=c);d.text((2268,y),f'{p:.0f}%',(255,255,255),F(24));y+=45
    d.text((30,1860),'Hair, ribbons and lenses are hidden only for this measuring. Nothing on the model is changed.',(180,180,185),F(26,0));o.save(f'../../out/{N.lower()}_silhouette_map.png')
