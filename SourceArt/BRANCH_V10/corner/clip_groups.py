import re,collections,sys
g={}
for l in sys.stdin:
    m=re.match(r'\s+CUT (\d+) (\S+) into (\S+) \[?(.*)',l)
    if not m: print(l.rstrip()[:180]); continue
    a,b=[x.split('__')[0].replace('V10_','')for x in m.group(2,3)]
    e=g.setdefault((a,b),[0,set(),m.group(4)[:44]]); e[0]+=int(m[1]); e[1].add(m[2].split('__')[1]+'>'+m[3].split('__')[1])
for (a,b),e in sorted(g.items(),key=lambda q:-q[1][0]):
    if a.startswith('booth@') and not a.startswith('booth@pylon'): continue
    print(e[0],a,'|',b,'|',','.join(sorted(e[1])[:5]),e[2])
