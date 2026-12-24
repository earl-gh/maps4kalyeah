for f in h?_*.npz; do b=${f%.npz}; bash go.sh $f H${b#h} 800 440 fast; done; touch H.done
