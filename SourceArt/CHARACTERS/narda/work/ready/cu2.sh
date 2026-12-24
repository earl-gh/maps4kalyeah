# cu2.sh out.png view... : close-ups split over 3 browsers, 6 a row
o=$1;shift;n=$#;rm -f _q*.png;i=0;while [ $# -gt 0 ];do i=$((i+1));CL=${CL:-./clips_nf.js} node cu.js _q$i.png ${M:-tex} "${@:1:6}" & shift $(( $#>6?6:$# ));[ $((i%4)) = 0 ] && wait;done;wait
python3 - $o $i <<'P'
import sys
from PIL import Image
L=[Image.open(f'_q{i+1}.png') for i in range(int(sys.argv[2]))];o=Image.new('RGB',(max(a.width for a in L),sum(a.height for a in L)));y=0
for a in L:o.paste(a,(0,y));y+=a.height
o.save(sys.argv[1]);print(o.size)
P
