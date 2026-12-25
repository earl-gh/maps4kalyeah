bash all.sh; python3 ov.py ov.png -n; PX=640 python3 cmp.py c1.png t:0:12:0:0:122:40 t:-40:25:-8:0:122:26 t:0:5:0:0:148:32 t:180:8:0:0:125:62
node sj.js m1.png 640 640 4 idle:60:0:8:118:85 idle:60:-40:12:128:50 idle:60:180:5:134:50 idle:60:180:8:75:190 run:66:-60:8:spine_05:150 run:66:200:20:spine_05:150 shoot:60:0:12:112:70 shoot:60:60:15:112:70; echo done
