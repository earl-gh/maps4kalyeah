set -e -o pipefail
python3 ras.py > ras.log
for k in 0 1 2 3; do python3 near.py $k & done; wait
python3 dens.py | grep head; (python3 paint.py | tail -8); python3 wr.py | tail -3; python3 frown.py; (python3 pouch.py | tail -2)& (python3 bend.py)& wait; python3 nk43.py
