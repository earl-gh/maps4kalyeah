from pv import *;import sys
from concurrent.futures import ProcessPoolExecutor as X
def one(a):
    c,az=a;return strip(clip(c),az,9,w=200,h=230,props=('sling','pouch','rope','stone') if 'Piko' in c else ('sling','pouch','rope'))
if __name__=='__main__':
    o=sys.argv[1];L=[(x.split(':')[0],int((x.split(':')+['50'])[1])) for x in sys.argv[2:]]
    with X(8) as x:sheet(list(x.map(one,L)),o,[f'{c} {len(D["Q_"+c])}f' for c,_ in L])
