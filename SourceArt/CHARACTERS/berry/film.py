# One slow turn, normal speed. python3 film.py FOLDER   writes berry.mp4 (8 seconds, 30 pictures a second)
import sys, os, subprocess, glob
out = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__)); n = 240; V = [f'{360 * i / n:.3f},{12 + 8 * (1 - abs(2 * i / n - 1)):.3f},3.3,0,0,.32,0,0,{i / 30:.4f}' for i in range(n)]
P = [subprocess.Popen(['node', here + '/shot.js', out, f'{out}/f{k}.png', '720', '720', '0'] + V[k * 80:k * 80 + 80], stdout=subprocess.DEVNULL) for k in range(3)]; [p.wait() for p in P]
F = sorted(glob.glob(out + '/f[012].*.png')); assert len(F) == n, len(F)
for i, f in enumerate(F): os.rename(f, f'{out}/film_{i:04d}.png')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', out + '/film_%04d.png', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out + '/berry.mp4']); [os.remove(f) for f in glob.glob(out + '/film_*.png')]; print('film', os.path.getsize(out + '/berry.mp4'))
