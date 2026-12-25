# two.sh out a... -- pictures at the same time, 2 each
S=__WORK__/..;o=$1;shift;i=0;W=${W:-800};H=${H:-700}
for q in "$@";do node sj.js $S/tw$i.png $W $H 1 $q & i=$((i+1));[ $((i%4)) = 0 ]&&wait;done;wait
python3 - $o $i $W $H ${C:-2} <<'P'
import sys;from PIL import Image
o,n,W,H,C=sys.argv[1],*map(int,sys.argv[2:]);S='__WORK__/../';c=Image.new('RGB',(W*C,H*-(-n//C)))
for i in range(n):c.paste(Image.open(S+f'tw{i}.png').convert('RGB'),((i%C)*W,(i//C)*H))
c.save(o)
P
