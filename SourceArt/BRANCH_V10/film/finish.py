"""Joins the frames of a film run: python3 finish.py <folder of frames> <film.mp4>. Fades in, and lets the light of the crack take the end."""
import subprocess,sys,numpy as np
from PIL import Image
folder,out,N=sys.argv[1],sys.argv[2],720
p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','-','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',out],stdin=subprocess.PIPE)
glow=np.array([150,238,244],np.float32)
for i in range(6,N+6): # six frames off the start, six of light going out at the end: still 30 seconds
    a=np.asarray(Image.open(f'{folder}/{min(i,N-1):05}.jpg')).astype(np.float32)
    if i<18: a*=((i-5)/13)**1.5
    k=max(0,(i-713)/6)
    if k>0:
        a=a+(glow-a)*min(k,1)**1.6
        if i>=N: a*=(1-(i-N+1)/6)**1.5
    p.stdin.write(np.clip(a+.5,0,255).astype(np.uint8).tobytes())
p.stdin.close(); sys.exit(p.wait())
