import sys;from PIL import Image,ImageDraw,ImageFont;from cool import ALL
n=len(ALL);w,h,c=300,340,5;f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18);im=Image.new('RGB',(w*c,2*h*((n+c-1)//c)));d=ImageDraw.Draw(im)
for i,k in enumerate(ALL):
    for v in(0,1):im.paste(Image.open(f'cp/{2*i+v:04d}.png').convert('RGB'),(w*(i%c),h*(2*(i//c)+v)))
    d.text((w*(i%c)+8,2*h*(i//c)+8),k,fill='black',font=f)
im.save('cp.png')
