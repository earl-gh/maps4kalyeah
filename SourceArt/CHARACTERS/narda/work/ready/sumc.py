import re,glob,collections
T=collections.OrderedDict()
for f in sorted(glob.glob('_h_*.txt')):
    s=open(f).read();ci=None
    if 'Error' in s:print(s[:500])
    for l in s.split('\n'):
        m=re.match(r'== (\d+)',l)
        if m:ci=int(m[1])
        for k,a,b,fr,j in re.findall(r'([\w> ]+?) (-?\d+)\.\.(-?\d+)@(\d+) j(\d+)',l):T.setdefault(k.strip(),[]).append((ci,int(a),int(b),int(fr),int(j)))
        if l.startswith('girth'):
            for k,a,b in re.findall(r'([\w\. ]+?) (-?\d+)\.\.(-?\d+)(?: \||$)',l[8:]):T.setdefault('G '+k.strip(),[]).append((ci,int(a),int(b),0,0))
for k,v in T.items():j=max(v,key=lambda x:x[4]);print(f"{k:18s}{min(x[1] for x in v):5d} ..{max(x[2] for x in v):4d}  jolt {j[4]:2d} clip {j[0]}",end='   ' if list(T).index(k)%2==0 else '\n')
