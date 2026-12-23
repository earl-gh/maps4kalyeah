for i in 0 1 2 3; do timeout 110 blender -b --factory-startup --python-exit-code 1 --python rend.py -- $1 $2 $3 $4 $i 4 $5 2>&1 | grep -E "Error" & done; wait
