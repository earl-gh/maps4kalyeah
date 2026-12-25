# all of Inggo from meshes to page
set -e
set -o pipefail; python3 asmi.py | tail -1
python3 rasj.py >/dev/null & python3 painthi.py & wait
python3 painti.py; python3 pagej.py
python3 dump.py >/dev/null;cd ..;python3 n43/crunch.py ing ing/facedump.json >/dev/null;python3 n43/crunch.py ing ing/facedump.json check
