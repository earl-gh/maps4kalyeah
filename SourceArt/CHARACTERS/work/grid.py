import sys,glob
from PIL import Image,ImageDraw
# grid.py out width cols files...
o,w,c=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);fs=sum([sorted(glob.glob(x)) for x in sys.argv[4:]],[])
I=[Image.open(f).convert('RGB') for f in fs];I=[i.resize((w,i.height*w//i.width)) for i in I];h=max(i.height for i in I)
S=Image.new('RGB',(w*c,h*-(-len(I)//c)))
for k,(f,i) in enumerate(zip(fs,I)):
    x,y=k%c*w,k//c*h;S.paste(i,(x,y));ImageDraw.Draw(S).text((x+5,y+4),f.replace('\\','/').split('/')[-1].rsplit('.',1)[0],fill='yellow')
S.save(o,quality=85)
