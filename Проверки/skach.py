import sys, glob, numpy as np
from PIL import Image
F = sorted(glob.glob(sys.argv[1] + '/*.[jp][pn]g')); A = [np.asarray(Image.open(f).convert('L'), np.float32) for f in F]
d = np.array([0] + [np.abs(a - b).mean() for a, b in zip(A, A[1:])]); m = np.array([np.median(d[max(1, i - 6):i + 7]) for i in range(len(d))])
print('скачки', [(i, round(float(d[i]), 1), round(float(m[i]), 1)) for i in range(1, len(d)) if d[i] > 2.2 * m[i] + 2]); print('стоячие', [i for i in range(1, len(d)) if d[i] < .15 * m[i]][:40])
