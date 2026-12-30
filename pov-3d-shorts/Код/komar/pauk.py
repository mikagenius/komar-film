"""Паук с костями в лапах и большая ловчая сеть. Паук в единицах скана: смотрит в -Y, лапы стоят на z = -1.62."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix
from uzly import Uzly
MODELI = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Модели'))
POL = -1.62
# вид сверху: корень, колено, дальше до конца лапы; P - правая сторона, от передних к задним
LAPY = dict(P0=((.42, -.85), (1.1, -.82), (1.35, -1.2), (1.38, -2.2), (.87, -3.03)), P1=((.55, -.5), (1., -.22), (1.5, -.25), (2.2, -.72), (2.05, -1.32)), P2=((.55, -.2), (1., .25), (2.25, 1.05), (2.55, 1.5)), P3=((.4, .15), (.9, 1.1), (1.95, 2.7), (2.35, 3.35)),
            L0=((-.5, -.95), (-.8, -.78), (-1.1, -1.15), (-1.45, -2.1), (-1.38, -2.8)), L1=((-.55, -.55), (-1.1, -.42), (-1.6, -.45), (-2.5, -.85), (-2.65, -1.22)), L2=((-.5, -.15), (-.95, .1), (-1.65, 1.), (-1.97, 1.85)), L3=((-.4, .15), (-.75, 1.1), (-1.1, 2.7), (-1., 3.73)))


def sozdat():
    """Скан охотничьего паука Dolomedes (CC0): крепим кости к лапам и сажаем щетину."""
    bylo = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MODELI + '/pauk/dolomedes.glb'); nov = [o for o in bpy.data.objects if o not in bylo]; kus = [o for o in nov if o.type == 'MESH' and len(o.data.vertices) > 100]; pust = [o for o in nov if o not in kus]          # мелкая сетка - цветной кубик со съёмки
    bpy.ops.object.select_all(action='DESELECT')
    for o in kus: o.select_set(True)
    bpy.context.view_layer.objects.active = kus[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.join(); p = bpy.context.object; p.matrix_world = Matrix.Scale(1.286, 4) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ p.matrix_world; bpy.ops.object.transform_apply(); p.name = 'Pauk'
    for o in pust: bpy.data.objects.remove(o)
    kart = next(n for n in p.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE').image; u = Uzly('Pauk'); t = u.t; tx = t.nodes.new('ShaderNodeTexImage'); tx.image = kart; sp = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tx.outputs[0], sp.inputs[0])
    bel = t.nodes.new('ShaderNodeMapRange'); bel.inputs[1].default_value = .10; bel.inputs[2].default_value = .22; t.links.new(sp.outputs[2], bel.inputs[0])                     # белая краска коллекционера на лапах -> бурый
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(bel.outputs[0], mx.inputs[0]); hs = t.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .72; hs.inputs['Value'].default_value = .40; t.links.new(tx.outputs[0], hs.inputs['Color']); t.links.new(hs.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.030, .016, .009, 1); u.itog(cvet=(.05, .03, .02), sher=.62, blik=.22); t.links.new(mx.outputs[2], u.bsdf.inputs['Base Color'])
    sh = t.nodes.new('ShaderNodeTexNoise'); sh.inputs['Scale'].default_value = 60; bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .10; bu.inputs['Distance'].default_value = .012; t.links.new(sh.outputs[0], bu.inputs['Height']); t.links.new(bu.outputs[0], u.bsdf.inputs['Normal'])
    p.data.materials.clear(); p.data.materials.append(u.mat); v = Uzly('Shchetina'); v.itog(cvet=(.030, .017, .010), sher=.55, blik=.25); p.data.materials.append(v.mat)
    shchetina(p)
    n = len(p.data.vertices); P = np.empty(n * 3); p.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); rasst = np.full(n, 9.); ch = np.zeros(n, int); mesto = np.zeros(n); vys = lambda q: float(np.median(P[np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]) < .10][:, 2]))
    A = bpy.data.objects.new('KostiPauka', bpy.data.armatures.new('KostiPauka')); bpy.context.scene.collection.objects.link(A); bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT'); eb = A.data.edit_bones
    te = eb.new('telo'); te.head = (0, 0, 0); te.tail = (0, 1, 0)
    for j, (im, l) in enumerate(LAPY.items()):
        q = np.array(l); b = eb.new(im + 'a'); b.head = (*q[0], vys(q[0])); b.tail = (*q[1], vys(q[1])); b.parent = te; b2 = eb.new(im + 'b'); b2.head = b.tail; b2.tail = (*q[-1], POL); b2.parent = b
        for s in range(len(q) - 1):
            ab = q[s + 1] - q[s]; f = np.clip(((P[:, :2] - q[s]) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(P[:, :2] - q[s] - f[:, None] * ab, axis=1); m = d < rasst; rasst[m] = d[m]; ch[m] = j; mesto[m] = s + f[m]
    bpy.ops.object.mode_set(mode='OBJECT')
    telo = ((P[:, 0] / .55) ** 2 + ((P[:, 1] - .85) / .70) ** 2 < 1) | ((P[:, 0] / .50) ** 2 + ((P[:, 1] + .50) / .75) ** 2 < 1); svoya = (rasst < .36) & ~telo
    pl = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    wb = pl(mesto, .82, 1.18) * svoya; wa = pl(mesto, .0, .45) * svoya * (1 - wb)
    def grup(im, w):                                                    # веса ступенями по 1/24: поштучно полмиллиона точек слишком долго
        g = p.vertex_groups.new(name=im); u = np.round(w * 24).astype(int)
        for k in range(1, 25):
            i = np.nonzero(u == k)[0]
            if len(i): g.add(i.tolist(), k / 24, 'REPLACE')
    for j, im in enumerate(LAPY): grup(im + 'a', wa * (ch == j)); grup(im + 'b', wb * (ch == j))
    grup('telo', 1 - wa - wb); m = p.modifiers.new('K', 'ARMATURE'); m.object = A; p.parent = A
    return p, A


def shchetina(p, skolko=70000, zer=3):
    """Щетинки треугольниками в той же сетке: гнутся вместе с лапами. Глаза и клыки голые."""
    r = np.random.default_rng(zer); me = p.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; N = np.cross(b - a, c - a); S = np.linalg.norm(N, axis=1); i = r.choice(len(T), skolko, p=S / S.sum()); w = r.dirichlet((1, 1, 1), skolko); Q = a[i] * w[:, :1] + b[i] * w[:, 1:2] + c[i] * w[:, 2:]; N = N[i] / S[i][:, None]
    k = ~((np.abs(Q[:, 0]) < .30) & (Q[:, 1] < -.80)); Q, N = Q[k], N[k]; n = len(Q); os_ = np.hypot(Q[:, 0], Q[:, 1] + .2)[:, None]
    naruzhu = np.c_[Q[:, 0], Q[:, 1] + .2, -np.ones(n) * .9] / np.maximum(os_, .3); telo = os_[:, 0] < .75; naruzhu[telo] = (0, 1, -.1); D = N * r.uniform(.35, 1.1, (n, 1)) + naruzhu * .8 + r.normal(0, .22, (n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    dl = np.where(telo, r.uniform(.03, .09, n), r.uniform(.05, .13, n) * (1 + 1.1 * (r.random(n) < .12)))[:, None]; B = np.cross(D, r.normal(size=(n, 3))); B /= np.linalg.norm(B, axis=1)[:, None]; B *= .0035
    X = np.stack([Q - B - N * .004, Q + B - N * .004, Q + D * dl], 1).reshape(-1, 3); s = bpy.data.meshes.new('Shchetina'); s.from_pydata(X.tolist(), [], np.arange(n * 3).reshape(-1, 3).tolist()); s.materials.append(me.materials[0]); s.materials.append(me.materials[1]); s.polygons.foreach_set('material_index', np.ones(n, int)); o = bpy.data.objects.new('Shchetina', s); bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); p.select_set(True); bpy.context.view_layer.objects.active = p; bpy.ops.object.join()


def shag(A, put, t, razmah=1., zamah=0.):
    """Походка: по две лапы наискосок; zamah - передние лапы вскинуты. put - пройденный путь в единицах скана; возвращает список костей для ключей."""
    r = []
    for j in range(8):
        zn = 1 if j < 4 else -1; i = j % 4; f = (put / 1.9 + (i % 2) * .5 + (0 if zn > 0 else .5) + i * .06) % 1.
        opora = f < .62; u = 1 - 2 * f / .62 if opora else -1 + 2 * (f - .62) / .38; vz = 0 if opora else math.sin(math.pi * (f - .62) / .38)
        for s, ug, pod in (('a', .23 * u, .30 * vz), ('b', .05 * u, -.12 * vz)):
            b = A.pose.bones[f"{'P' if zn > 0 else 'L'}{i}{s}"]; R = b.bone.matrix_local.to_3x3()
            # поворот в осях паука: вокруг вертикали (шаг) и вокруг оси вперёд (подъём)
            M = Matrix.Rotation(-zn * ug * razmah, 3, 'Z') @ Matrix.Rotation(-zn * pod * razmah, 3, 'Y') @ Matrix.Rotation(-zamah * (i == 0 and s == 'a'), 3, 'X'); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (R.inverted() @ M @ R).to_quaternion(); r.append(b)
    return r


TOL = .000034          # полтолщины нити, м


def set_(centr, ex, ey, stena, mat, matk, glaz, zer=5, N=96):
    """Ловчая сеть паука-кругопряда от стены до стены. centr - середина, ex/ey - оси плоскости,
    stena(угол) - расстояние до стены или потолка, glaz - где застрял комар: рядом с ним на нитях видны капли клея."""
    r = random.Random(zer); C, ex, ey, glaz = Vector(centr), Vector(ex), Vector(ey), Vector(glaz); nz = ex.cross(ey); T = []
    ug = [2 * math.pi * (i + r.uniform(-.22, .22)) / N for i in range(N)]
    # рама: якорные нити к стенам и многоугольник между ними
    yak = [(i, stena(ug[i])) for i in range(0, N, N // 8)]; rama = {}
    tk = lambda a, q, h=0.: C + (ex * math.cos(a) + ey * math.sin(a)) * q + nz * h
    ug_ya = [ug[i] for i, _ in yak]; q_ya = [q * .86 for _, q in yak]
    for a, (i, q) in zip(ug_ya, yak):
        T.append(([tk(a, q * .84), tk(a, q)], 1.5)); T.append(([tk(a, q * .90), tk(a + .07, stena(a + .07))], 1.2))
    for k in range(len(yak)):
        a, b = ug_ya[k], ug_ya[(k + 1) % len(yak)] + (2 * math.pi if k == len(yak) - 1 else 0); p0, p1 = tk(a, q_ya[k]), tk(b, q_ya[(k + 1) % len(yak)])
        T.append(([p0.lerp(p1, f) + (C - p0.lerp(p1, f)) * .22 * f * (1 - f) for f in np.linspace(0, 1, 13)], 1.5)); rama[k] = (a, b, p0, p1)
    def do_ramy(a):
        for u in (a, a + 2 * math.pi, a - 2 * math.pi):
            for A_, B_, p0, p1 in rama.values():
                if A_ <= u <= B_:
                    d = tk(u, 1) - C; e = p1 - p0; w = p0 - C; o = ex; q = ey; den = d.dot(o) * e.dot(q) - d.dot(q) * e.dot(o); return (w.dot(o) * e.dot(q) - w.dot(q) * e.dot(o)) / den * .955
        return .2
    R = [do_ramy(a) for a in ug]
    for a, q in zip(ug, R): T.append(([tk(a, .0035), tk(a, q)], 1.))
    for k in range(16):                                                 # плотная серёдка
        q = .003 + k * .0013; T.append(([tk(2 * math.pi * i / 40 + k, q * r.uniform(.90, 1.10)) for i in range(41)], .7))
    for _ in range(N * 9):                                                # за сетью спутанные старые нити до самого угла
        a, b = r.uniform(0, 6.283), r.gauss(0, 1.1); b += a; p, q = (tk(x, stena(x) * r.uniform(.25, .97), -r.uniform(.006, .11)) for x in (a, b)); m = (p + q) / 2 - Vector((0, 0, r.uniform(0, .02))); T.append(([p, p.lerp(m, .5) - Vector((0, 0, .002)), m, q.lerp(m, .5) - Vector((0, 0, .002)), q], r.uniform(.35, .7)))
    # ловчая спираль: шаг то уже, то шире, местами рваная, нити чуть провисают; снаружи обрезана рамой
    a_, q, kap = 0., .024, []; i = 0
    while q < max(R):
        j = i % N; j1 = (i + 1) % N; h = .0017 * 96 / N * (1 + .25 * math.sin(q * 60)) + .011 * q; q1 = q + h / N; A0, A1 = ug[j], ug[j1] + (2 * math.pi if j1 == 0 else 0)
        if q < R[j] * .97 and q1 < R[j1] * .97 and r.random() > .012:
            p0, p1 = tk(A0, q * (1 + r.uniform(-.006, .006))), tk(A1, q1); s = r.uniform(.05, .13); l = [p0.lerp(p1, f) + (C - p0.lerp(p1, f)) * s * f * (1 - f) * .45 + nz * r.uniform(-1, 1) * .0004 * f * (1 - f) for f in (0, .25, .5, .75, 1)]; T.append((l, .72))
            if ((p0 + p1) / 2 - glaz).length < .05:
                dl = (p1 - p0).length; m = int(dl / .0014)
                for z in range(m): f = (z + r.uniform(.2, .8)) / m; g = min(3, int(f * 4)); kap.append((l[g].lerp(l[g + 1], f * 4 - g), r.uniform(.000035, .00008)))
        q = q1; i += 1
    cu = bpy.data.curves.new('Set', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = TOL; cu.bevel_resolution = 0
    for l, w in T:
        sp = cu.splines.new('POLY'); sp.points.add(len(l) - 1)
        for x, y in zip(sp.points, l): x.co = (*y, 1); x.radius = w
    cu.materials.append(mat); o = bpy.data.objects.new('Set', cu); bpy.context.scene.collection.objects.link(o)
    # капли одной сеткой: восьмигранник, сглаженный шейдером
    E = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); G = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    P = np.array([list(p) for p, _ in kap]); K = np.array([k for _, k in kap]); V = (P[:, None] + E[None] * K[:, None, None]).reshape(-1, 3); F = (np.arange(len(P))[:, None, None] * 6 + G[None]).reshape(-1, 3)
    me = bpy.data.meshes.new('Kapli'); me.from_pydata(V.tolist(), [], F.tolist()); me.shade_smooth(); me.materials.append(matk); d = bpy.data.objects.new('Kapli', me); bpy.context.scene.collection.objects.link(d); d.visible_shadow = False
    # сеть прогибается там, куда влетел комар: ключ формы, глубину задаёт сцена
    for x in (o, d):
        x.shape_key_add(name='0'); k = x.shape_key_add(name='progib'); X = np.empty(len(k.data) * 3) if x is d else None
        if x is d: k.data.foreach_get('co', X); X = X.reshape(-1, 3)
        else: X = np.array([q.co for q in k.data])
        X = X - np.array(nz) * (.012 * np.exp(-(np.linalg.norm(X - np.array(glaz), axis=1) / .035) ** 2))[:, None]
        if x is d: k.data.foreach_set('co', X.astype(np.float32).ravel())
        else: [setattr(q, 'co', y) for q, y in zip(k.data, X)]
    print('сеть: нитей', len(T), 'капель', len(kap), 'размах', round(max(R) * 2, 2), 'м'); return o, d
