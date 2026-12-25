import json,sys
v=float(sys.argv[1])
for p in('../nrd/narda.json','../nrd/site/narda.json'):
    d=json.load(open(p));d['K']['shr']=v;json.dump(d,open(p,'w'),separators=(',',':'))
