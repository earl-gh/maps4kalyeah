# try.sh name args : build and measure
python3 ed54.py core_$1.js "${@:2}" && node flow.js ./core_$1.js>o30/f$1
