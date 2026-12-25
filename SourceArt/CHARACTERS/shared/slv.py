import json,numpy as np,sys,base64
N=json.load(open('nrd/narda.json'));print({k:(type(v).__name__,len(v) if hasattr(v,'__len__') else v) for k,v in N.items()})
