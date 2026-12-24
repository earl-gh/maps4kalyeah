# run the solver, store the pose and the closing path, make six pictures
OMP_NUM_THREADS=1 python3 fist45.py || exit 1
python3 - <<'P'
import json
p,c=json.load(open('fist45.json'));d=json.load(open('poses.json'));d['fist']=p;json.dump(d,open('poses.json','w'))
s=open('hpose.py').read();i=s.index("CONV={");j=s.index("}",i)+1;open('hpose.py','w').write(s[:i]+"CONV="+repr(dict(zip(['index','middle','ring','pinky'],c)))+s[j:])
P
CE='[6,0,-1]' SZ=13 python3 hpose.py fist "0,0,1;1,0,0" "1,0,.3;0,0,1" "0.1,1,.1;1,0,0" >/dev/null 2>&1; cp hp.png hpa.png; CE='[6,0,-1.5]' SZ=13 python3 hpose.py fist "0.05,0,-1;1,0,0" "0.8,.2,-.6;0,0,1" ".6,.6,.5;0,0,1" >/dev/null 2>&1; python3 -c "
from PIL import Image
a=[Image.open(x) for x in('hpa.png','hp.png')];o=Image.new('RGB',(a[0].width,a[0].height*2));o.paste(a[0],(0,0));o.paste(a[1],(0,a[0].height));o.save('hpb.png')"
python3 -c "
from PIL import Image
a=[Image.open(x) for x in('hpb.png','void_fist.png')];o=Image.new('RGB',(max(i.width for i in a),sum(i.height for i in a)));o.paste(a[0],(0,0));o.paste(a[1],(0,a[0].height));o.save('hpc.png')"
