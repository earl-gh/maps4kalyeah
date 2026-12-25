from cloth import *
HV,HT=HD['V'],tri(HD['F']);HSK=O['skin']
z=np.arange(127,147.1,.5)
for x in(0.,2.,5.2,8.):
    a=ray(OV_,HSK,np.c_[0*z+x,0*z-60,z],np.tile([0,1.,0],(len(z),1)),'near')-60;a2=ray(OV_,HSK,np.c_[0*z-x,0*z-60,z],np.tile([0,1.,0],(len(z),1)),'near')-60;b=ray(HV,HT,np.c_[0*z+x,0*z-60,z],np.tile([0,1.,0],(len(z),1)),'near')-60
    print('x',x);print('  z  ',' '.join(f'{v:6.1f}' for v in z[::2]));print(' old ',' '.join(f'{v:6.2f}' for v in a[::2]));print(' oldR',' '.join(f'{v:6.2f}' for v in a2[::2]));print(' new ',' '.join(f'{v:6.2f}' for v in b[::2]))
