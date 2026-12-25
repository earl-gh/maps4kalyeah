S=__WORK__; while pgrep -f film2.sh >/dev/null;do sleep 3;done
cd $S/jum; CL=./clips_j.js SEG=2 node film.js vid 1280 720 60 0 1 50 & CL=./clips_j.js SEG=2 node film.js vid 1280 720 60 0 1 51 & wait
