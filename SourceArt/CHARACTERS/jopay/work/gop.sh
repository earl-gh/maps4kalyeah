# all of Jopay from meshes to page
set -e
set -o pipefail; python3 -W ignore asmp.py | tail -1
python3 -W ignore rasp.py >/dev/null & python3 -W ignore painthp.py & python3 -W ignore paintbag.py & wait
python3 -W ignore paintp.py; python3 mkjs.py; python3 pagep.py
python3 dumpp.py >/dev/null;cd ..;python3 n43/crunch.py jop jop/facedump.json >/dev/null;python3 n43/crunch.py jop jop/facedump.json check
