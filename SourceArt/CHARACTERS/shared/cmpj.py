import json,sys
a,b=[json.load(open(f)) for f in sys.argv[1:3]]
def d(x,y,p):
    if type(x)!=type(y):print(p,type(x),type(y));return
    if isinstance(x,dict):
        for k in sorted(set(x)|set(y)):
            if k not in x or k not in y:print(p+'.'+k,'only in',1 if k in x else 2)
            else:d(x[k],y[k],p+'.'+k)
    elif x!=y:print(p,'differs',str(x)[:60],'|',str(y)[:60])
d(a,b,'')
