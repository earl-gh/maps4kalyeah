# cut check over 4 cores, whole result at the end
rm -f _c*.txt;for g in 0,5,9 1,6,8 2,4,7 3,10;do ONLY=$g node cut.js ./clips_nf.js ${1:-4} > _c${g%%,*}.txt & done;wait;cat _c[0-9]*.txt
