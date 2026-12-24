# the slingshot stretched: shape change first, then the pouch bone
import numpy as np
z=np.load('../tirout/slingshot.npz');co=z['co'];w=z['pouch'];Mr,Mp=z['rest_pouch'],z['pulled_pouch'];Q=Mp@np.linalg.inv(Mr)
def pulled(k=1.):
    v=co+z['pull']*k;b=v@Q[:3,:3].T+Q[:3,3];return v*(1-w[:,None])+b*w[:,None]
if __name__=='__main__':
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(1500,900),(230,230,230));d=ImageDraw.Draw(im);q=z['quad']
    for j,(V,oy) in enumerate(((co,0),(pulled(),0))):
        for f in q:
            f=[a for a in f if a>=0]
            d.line([(100+V[a,1]*14+j*400,400-V[a,2]*14) for a in f],fill=(40,40,40));d.line([(300+V[a,0]*14+j*300,800-V[a,1]*8) for a in f],fill=(160,40,40))
    im.save('slp.png');V=pulled();e=np.array([[a,b] for f in q for a,b in zip(f,np.roll(f,-1)) if a>=0 and b>=0]);r=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)/np.maximum(np.linalg.norm(co[e[:,0]]-co[e[:,1]],axis=1),1e-6);print(V.min(0),V.max(0),'stretch',np.percentile(r,[1,50,99,100]));t=co[(co[:,2]>16.5)&(w<.01)];print('tips',t[t[:,0]>0].mean(0),t[t[:,0]<0].mean(0))
