import sys,glob,re
from PIL import Image,ImageDraw
# cast and other one-shot clips only (loops and equips go on a second sheet)
h=sys.argv[1];F={}
for f in glob.glob(f'../out/skill/{h}__*.png'):
    n=f.replace('\\','/').split('/')[-1].split('__');F.setdefault(n[1],[]).append((int(n[2].split('_')[0]),n[2].split('_')[1][:-4],f))
K=sorted(k for k in F if not re.search('Loop|Equip|Idle$',k));W,H=150,170;C=2
S=Image.new('RGB',(C*6*W+10,-(-len(K)//C)*H));d=ImageDraw.Draw(S)
for i,k in enumerate(K):
    for j,(a,fr,f) in enumerate(sorted(F[k])):
        x,y=(i%C)*(6*W+10)+j*W,i//C*H;S.paste(Image.open(f).convert('RGB').resize((W,H)),(x,y));d.text((x+3,y+2),fr if j else k+' '+fr,fill='yellow',stroke_width=1,stroke_fill='black')
S.save(f'../out/CLIPS_{h}.jpg',quality=86);print(h,len(K),S.size,[k for k in F if k not in K])
