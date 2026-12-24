# sheet.sh out view w h rows... : splits rows over 3 browsers and stacks
export CL=${CL:-./clips_n.js};rm -f $1;o=$1;v=$2;w=$3;h=$4;shift 4;i=0;n=$#;rm -f _p*.png;for r in "$@";do ((i++));(timeout 115 node look.js _p$i.png $v $w $h $r)& ((i%4==0)) && wait;done;wait
python3 - $o $n <<'P'
import sys;from PIL import Image
I=[Image.open(f'_p{i+1}.png').convert('RGB') for i in range(int(sys.argv[2]))];o=Image.new('RGB',(max(i.width for i in I),sum(i.height for i in I)));y=0
for i in I:o.paste(i,(0,y));y+=i.height
o.save(sys.argv[1]);print(o.size)
P
