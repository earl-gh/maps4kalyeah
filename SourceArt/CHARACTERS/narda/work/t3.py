from loco import *;from skpy import *;from pv import *
from concurrent.futures import ProcessPoolExecutor as X
def one(c):
    k=CY[c];P,sh,S=cycle(**k);d=np.asarray(k['d'],float);v=-d*k['speed']/1.3*.33;P=skirt(P,True,windv=(v[0],v[1],0));return c,P,sh
if __name__=='__main__':
    import time,sys;t=time.time()
    with X(8) as x:R=list(x.map(one,sys.argv[1:]))
    print(round(time.time()-t,1));print([(c,round(s*130,1)) for c,_,s in R])
    sheet([strip(P,90 if abs(CY[c]['d'][0])<.5 else 0,9,w=200,h=230) for c,P,_ in R]+[strip(P,150,9,w=200,h=230) for c,P,_ in R],'loco.jpg',[c for c,_,_ in R]*2)
