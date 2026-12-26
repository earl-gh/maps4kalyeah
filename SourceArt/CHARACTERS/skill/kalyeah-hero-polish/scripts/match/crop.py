# the face of the sheet at a known ruler, 1440 x 1080, so that sheet and model lie on top of each other
# python3 crop.py sheet.jpg out.png u v s K
# u, v: dot of the sheet between the two irises. s: dots of the sheet for one cm of the model. K: dots for one cm in the picture, the same number as KK of hcam.js
# find s: way from iris to iris on the sheet divided by the way on the model, then check the chin. Narda 533.4 505 22.2 54, Jumong 541.8 453 16.8 46 (sheets 2752 dots wide)
import sys
from PIL import Image,ImageOps
i,o,u,v,s,K=sys.argv[1:];u,v,s,K=map(float,(u,v,s,K));f=K/s;a=ImageOps.exif_transpose(Image.open(i)).convert('RGB');a.transform((1440,1080),Image.AFFINE,(1/f,0,u-720/f,0,1/f,v-355/f),Image.BICUBIC).save(o)
