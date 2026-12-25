rm -f _d*.json;for g in 0,5,9 1,6,8 2,4,7 3,10;do ONLY=$g node depth.js ${1:-6} & done;wait;python3 depth.py
