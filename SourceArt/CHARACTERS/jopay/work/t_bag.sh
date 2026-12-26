(timeout 100 node eye.js t/e1.png 640 560 3 "back@1.2:20:12:bag_01:110" "shoot@.8:75:10:bag_01:110" run@1.3:60:5:spine_03:320 & timeout 100 node eye.js t/e2.png 480 400 4 idle@.5:-100:25:hand_r:40 reload@3.9:-120:25:hand_r:40 run@1.2:-90:25:hand_r:40 jump@1.95:-60:35:hand_r:40 & timeout 100 node eye.js t/e3.png 640 560 3 idle@.5:0:5:spine_03:300 idle@.5:90:5:spine_03:300 slide@1.9:60:5:spine_03:330 & wait)
python3 -c "
from PIL import Image
a=[Image.open(f't/e{i}.png') for i in(1,2,3)];o=Image.new('RGB',(1920,sum(x.height for x in a)));y=0
for x in a:o.paste(x,(0,y));y+=x.height
o.save('t/e.png')"
