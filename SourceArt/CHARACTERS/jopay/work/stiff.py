"""the back of the hand is one stiff plate. Only the wrist, the knuckles and the finger joints bend: palm bones give their share to the hand, and a finger pulls on no point before its knuckle"""
import numpy as np
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def stiff(g,names,H):
    n=len(names);W=np.zeros((len(g['v']),n));np.add.at(W,(np.repeat(np.arange(len(W)),4),g['wi'].ravel()),g['ww'].ravel());ix={b:i for i,b in enumerate(names)}
    for q in'lr':
        o=np.array(H['hand_'+q],float);h=ix['hand_'+q]
        for f in('index','middle','ring','pinky'):
            k=np.array(H[f+'_01_'+q],float)-o;t=(g['v']-o)@k/(k@k);a=ix[f+'_01_'+q];s=W[:,a]*(1-sm((t-.88)/.13));W[:,a]-=s;W[:,h]+=s;m=ix[f+'_metacarpal_'+q];W[:,h]+=W[:,m];W[:,m]=0
    o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);return dict(wi=o.astype(g['wi'].dtype),ww=w/w.sum(1)[:,None])
