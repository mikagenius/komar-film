# путь камеры и рук без рендера: blender -b -P dvizh.py -- <сцена> <с> <по> <куда.npz> [модуль]
import sys, bpy, importlib, numpy as np; sys.path.insert(0, r'C:/Users/forpr/Downloads/Obsidian - 6 vaults 2026-12-26/pov-3d-shorts/Код/komar')
a = sys.argv[sys.argv.index('--') + 1:]; sc, f0, f1, out = a[0], int(a[1]), int(a[2]), a[3]; kadry = importlib.import_module(a[4] if len(a) > 4 else 'kadry')
kam, ruki = {}, {}; k0, kk0 = kadry.klyuch, kadry.klyuch_kosti; s = kadry.SBOR[sc][0]()
def klyuch(o, t, masht=False):
    k0(o, t, masht)
    if o == s['cam']: M = o.matrix_basis; kam[t] = [*M.translation, *M.to_quaternion()]
def klyuch_kosti(r, t):
    kk0(r, t); W = r.matrix_basis; ruki[t] = [list((W @ r.pose.bones[b + z].bone.matrix_local @ r.pose.bones[b + z].matrix_basis).translation) for z in 'LR' for b in ('pr0', 'kist', 'ukaz3')]
kadry.klyuch, kadry.klyuch_kosti = klyuch, klyuch_kosti
kadry.SBOR[sc][1](s, list(range(f0, f1 + 1))); T = sorted(kam); np.savez(out, t=T, kam=[kam[t] for t in T], tr=sorted(ruki), ruki=[ruki[t] for t in sorted(ruki)])
