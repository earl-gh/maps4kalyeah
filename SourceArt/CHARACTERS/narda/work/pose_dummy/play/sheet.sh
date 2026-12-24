# sheet.sh out cols clip:start:step ...  one row for each clip
o=$1;n=$2;shift 2;i=0;rm -f /tmp/rw_*.png
for a in "$@";do IFS=: read c s d<<<"$a";ffmpeg -y -loglevel error -ss 0$s -i $DIR/c$c.mp4 -vf "fps=1/0$d,scale=${W:-400}:-1,tile=${n}x1:padding=2" -frames:v 1 /tmp/rw_$(printf %02d $i).png & i=$((i+1));done;wait
ffmpeg -y -loglevel error -i /tmp/rw_%02d.png -vf "tile=1x$i" -frames:v 1 $o
