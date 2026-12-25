set -e
t(){ local s=$(date +%s);"$@" >/dev/null;echo "$2 $(($(date +%s)-s))s"; }
t python3 headj.py; t python3 cloth.py; t python3 hair.py; t python3 asm.py
t python3 rasj.py & t python3 painth.py & t python3 towelp.py & wait
t python3 paintj.py
python3 pagej.py >/dev/null 2>&1
