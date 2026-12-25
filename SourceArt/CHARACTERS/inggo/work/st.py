import sys;from PIL import Image
S='__WORK__/../';a=[Image.open(S+f'tw{i}.png').convert('RGB') for i in range(int(sys.argv[1]))];c=Image.new('RGB',(max(i.width for i in a),sum(i.height for i in a)));y=0
for i in a:c.paste(i,(0,y));y+=i.height
k=min(1,1800/max(c.size));c.resize((int(c.width*k),int(c.height*k)),Image.LANCZOS).save(S+'g4.png')
