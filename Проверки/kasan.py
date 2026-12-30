# ближе всего к предметам комнаты: blender -b -P kasan.py -- <папка npz>
import bpy, sys, numpy as np; from mathutils import Vector; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r'C:/Users/forpr/Downloads/Obsidian - 6 vaults 2026-12-26/pov-3d-shorts/Модели/komnata_noch.blend'); dg = bpy.context.evaluated_depsgraph_get(); D = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith(('Telo', 'Volos', 'Strizh', 'Brov', 'Shchet', 'Resn', 'Odeyalo')): continue
    B = [o.matrix_world @ Vector(c) for c in o.bound_box]; lo = Vector([min(b[i] for b in B) for i in range(3)]); hi = Vector([max(b[i] for b in B) for i in range(3)])
    if lo.z > 1.3: print('вверху', o.name, [round(x, 2) for x in (*lo, *hi)])
    D.append((o, lo, hi))
P = [(n, int(t), Vector(k[:3])) for n in ('vkl', 'hlop', 'posle') for d in [np.load(f'{sys.argv[-1]}/{n}.npz')] for t, k in zip(d['t'], d['kam'])]
for o, lo, hi in D:
    if not any(all(lo[i] - .12 < p[i] < hi[i] + .12 for i in range(3)) for _, _, p in P): continue
    e = o.evaluated_get(dg); b = BVHTree.FromObject(o, dg); I = o.matrix_world.inverted(); r = []
    for n, t, p in P:
        h = b.find_nearest(I @ p)
        if h[0] is not None: r.append(((o.matrix_world @ h[0] - p).length, n, t))
    m = min(r)
    if m[0] < .15: print('близко', o.name, round(m[0] * 100, 1), 'см', *m[1:], 'кадров ближе 12 см:', sum(x[0] < .12 for x in r))
