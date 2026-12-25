# all checks, 4 at a time. logs in ck/*.log
cd "$(dirname $0)"; rm -f ck/*.log
{ for f in reload_start left_arm slingshot_gap shoulder_check;do echo "node ck/$f.js ing > ck/$f.log 2>&1";done
for k in 0 1 2 3;do echo "node ck/cloth_check.js ing $k 4 > ck/cloth_check$k.log 2>&1";echo "node ck/skin_out.js $k 4 > ck/skin_out$k.log 2>&1";echo "node poke.js $k 4 > ck/poke$k.log 2>&1";echo "node ck/bag_check.js ing $k 4 > ck/bag$k.log 2>&1";echo "node chk.js $k 4 > ck/chk$k.log 2>&1";done; echo "node fl.js j 5 > ck/fl.log 2>&1";echo "node fl.js j 10 > ck/fl10.log 2>&1";echo "node seam.js > ck/seam.log 2>&1"; } | xargs -P4 -I{} sh -c "{}"
tail -n 60 ck/*.log | cut -c1-260
