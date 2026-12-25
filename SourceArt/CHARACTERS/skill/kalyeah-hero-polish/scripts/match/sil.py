from cloth import *
import pickle
P=pickle.load(open('parts.pkl','rb'))['P']
for nm,(V,T) in dict(old_shirt=(OV_,SH),old_skin=(OV_,O['skin']),old_towel=(OV_,O['towel']),tank=(P['tank'][0],tri(P['tank'][1])),chest=(P['chest'][0],tri(P['chest'][1])),head=(P['head'][0],tri(P['head'][1])),arm=(P['arm_l'][0],tri(P['arm_l'][1]))).items():
    o=[]
    for x in(0,4,6,7,8,9,10,12,14,16,17,18,19,20,21,22):
        ys=np.arange(-8,9,1.);h=ray(V,T,np.c_[0*ys+x,ys,0*ys+131],np.tile([0,0,-1.],(len(ys),1)),'near');h=np.where(np.isfinite(h)&(h<25),131-h,-1);k=h.argmax();o.append(f'{h[k]:.1f}@{ys[k]:.0f}')
    print(nm.ljust(10),' '.join(o))
print('front collar', [round(float(121-0),1)])
for nm,(V,T) in dict(old=(OV_,SH),new=(P['tank'][0],tri(P['tank'][1]))).items():
    for z in(108,110,112,114,116,118,120,121):print(nm,z,[round(float(v),1) for v in ray(V,T,[[x,-40,z] for x in(0,2,4,6,8,10,12,14,16,18)],np.tile([0,1.,0],(10,1)),'near')-40])
