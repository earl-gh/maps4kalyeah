python3 hand45.py && python3 -c "
import numpy as np
z=np.load('hand.npz');V,F=z['Ll'],z['Fl'];k=(V[F][:,:,0]>-4).all(1);np.savez('hv.npz',V=V,F=F[k],ce=[5.4,.3,-1.5],sz=17.5)"
blender -b -P hv.py -- hv.npz hv.png "0,0,1;1,0,0" "0,0,-1;1,0,0" "0,1,0;1,0,0" "0,-1,0;1,0,0" "0.3,.7,.6;1,0,0" "1,0.2,.2;0,0,1" "-.2,.8,-.6;1,0,0" "0.4,-.7,.6;1,0,0" 2>&1 | grep -iE "error"
