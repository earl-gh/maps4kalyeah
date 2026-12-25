cd __WORK__
bash bp/crunchchk.sh
for g in "0 4 8 12" "1 5 9 13" "2 6 10" "3 7 11"; do Q=1 node bp/towc.js $g > "bp/ck_t${g%% *}.txt" 2>&1 & done; wait
bash bp/chk.sh
