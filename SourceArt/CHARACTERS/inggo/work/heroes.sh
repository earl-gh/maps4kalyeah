# heroes.sh out.png hero:shot-args ...   pictures of any hero, W H C as in two.sh
S=__WORK__/..;o=$1;shift;i=0;W=${W:-700};H=${H:-560}
for q in "$@";do h=${q%%=*};a=${q#*=};d=$h;f=sjc.js;[ $h = ing ]&&f=sj.js;(cd ../$d;node $f $S/tw$i.png $W $H 1 $a)& i=$((i+1));[ $((i%4)) = 0 ]&&wait;done;wait
python3 - $o $i $W $H ${C:-4} <<'P'
import sys;from PIL import Image
o,n,W,H,C=sys.argv[1],*map(int,sys.argv[2:]);S='__WORK__/../';c=Image.new('RGB',(W*C,H*-(-n//C)))
for i in range(n):c.paste(Image.open(S+f'tw{i}.png').convert('RGB'),((i%C)*W,(i//C)*H))
c.save(o)
P
