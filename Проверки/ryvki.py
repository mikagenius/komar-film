# рывок = изменение скорости за кадр. python ryvki.py <папка npz>
import sys, glob, os, numpy as np
for f in sorted(glob.glob(sys.argv[1] + '/*.npz')):
    d = np.load(f); t, k = d['t'], d['kam']; mm = .001 if 'ruka' in f or 'glaz' in f else 1; p = k[:, :3] * 1000 * mm; q = k[:, 3:].copy()
    for i in range(1, len(q)): q[i] *= np.sign(q[i] @ q[i - 1]) or 1
    v = np.diff(p, axis=0); a = np.linalg.norm(np.diff(v, axis=0), axis=1); w = 2 * np.degrees(np.diff(q, axis=0)); aw = np.linalg.norm(np.diff(w, axis=0), axis=1); im = lambda x: [(int(t[i + 1]), round(float(x[i]), 2)) for i in np.argsort(-x)[:4]]
    print(os.path.basename(f)[:-4], f'камера: скорость до {np.linalg.norm(v, axis=1).max():.0f} мм/кадр, рывок средний {a.mean():.2f}, худшие {im(a)} | поворот до {np.linalg.norm(w, axis=1).max():.1f} гр/кадр, рывок средний {aw.mean():.3f}, худшие {im(aw)}')
    if len(d['tr']):
        r = d['ruki'] * 1000; tr = d['tr']
        for j, n in ((1, 'кисть Л'), (4, 'кисть П')):
            v = np.diff(r[:, j], axis=0); sk = np.linalg.norm(v, axis=1); a = np.linalg.norm(np.diff(v, axis=0), axis=1); print('   ', n, f'скорость до {sk.max():.0f}, стоит намертво {(sk < .05).mean() * 100:.0f}% кадров, худшие рывки', [(int(tr[i + 1]), round(float(a[i]), 1)) for i in np.argsort(-a)[:4]])
