# the whole build after a change of clothes or bag
set -e; python3 -W ignore clothp.py | tail -1; python3 -W ignore bagp.py; python3 mkasm.py; python3 mkpaint.py; bash gop.sh 2>&1 | grep -v "^$" | tail -5
