import sys;from PIL import Image
d,w,h,n,out=sys.argv[1],*map(int,sys.argv[2:5]),sys.argv[5];import os
c=len(os.listdir(d));im=Image.new('RGB',(w*n,h*((c+n-1)//n)))
for i in range(c):im.paste(Image.open(f'{d}/{i:04d}.png').convert('RGB'),(w*(i%n),h*(i//n)))
im.save(out)
