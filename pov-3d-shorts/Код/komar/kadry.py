"""Съёмка кадров ролика «Одна минута в роли комара».
blender -b --factory-startup -P kadry.py -- <сцена> <папка> [процент=100] [с] [по] [шаг]
Сцены: hlop(0-359) temno(360-509) odeyalo(510-629) uho(630-779) glaz(780-899) ruka(900-1439) vozduh(1530-1589) ugol(1590-1859) posle(1900-1959). Порядок в ролике другой, он в sborka.MONTAZH
Кадры 1440-1529 чёрные: удар и тишина. Номер файла = номер кадра ролика, 30 в секунду."""
import bpy, bmesh, os, sys, math, random, types
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise
noise.seed_set(1)          # иначе дрожание полёта у каждого запуска своё и камера прыгает на стыке
TUT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TUT)
from uzly import Uzly
import komnata, komar, makro, hlopok, chelovek, oko
MODELI = hlopok.MODELI
SCENY = dict(temno=(2475, 2625), odeyalo=(510, 630), glaz=(780, 900), ruka=(900, 1440), vozduh=(3700, 3790), ugol=(1590, 1900), posle=(1900, 1990), uho=(2000, 2160), vkl=(2200, 2270), hlop=(3070, 3430))          # hlop снимается с кадра -70: рука ещё на выключателе; temno с -75: улица; vozduh с -175: удар по руке


def pl(x, a, b, c=0., d=1.):
    """Плавный переход c -> d, пока x идёт a -> b. Так движется живая рука: ускорение тоже начинается и кончается с нуля."""
    t = min(1, max(0, (x - a) / (b - a))); return c + (d - c) * t ** 3 * (10 - 15 * t + 6 * t * t)


def put(tochki, t, hod=False):
    """Кривая через точки [(кадр, вектор)] без рывков: скорость и ускорение непрерывны при любых промежутках, на концах покой; hod - начинаем уже на ходу."""
    T = np.array([k for k, _ in tochki], float); P = np.array([tuple(v) for _, v in tochki], float); n = len(T); h = np.diff(T); A, B = np.eye(n), np.zeros_like(P)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = 1 / h[i - 1], 2 / h[i - 1] + 2 / h[i], 1 / h[i]; B[i] = 3 * ((P[i] - P[i - 1]) / h[i - 1] ** 2 + (P[i + 1] - P[i]) / h[i] ** 2)
    if hod: A[0, :2] = 2, 1; B[0] = 3 * (P[1] - P[0]) / h[0]
    m = np.linalg.solve(A, B); i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, n - 2)); f = min(1, max(0, (t - T[i]) / h[i])); g = 1 - f
    return Vector(P[i] * (1 + 2 * f) * g * g + m[i] * h[i] * f * g * g + P[i + 1] * f * f * (3 - 2 * f) - m[i + 1] * h[i] * f * f * g)


def drozh(t, sila, zer=0):
    """Живое покачивание: медленный снос, без тряски."""
    return Vector(noise.noise_vector(Vector((t * .028, zer, .5)))) * sila + Vector(noise.noise_vector(Vector((t * .075, zer, 7.5)))) * sila * .15


def po_inercii(f, t0, t, tau=16):
    """Взгляд прошлой сцены после её последнего кадра t0: не встаёт, а докатывается."""
    a, b = f(t0 - 1), f(t0); k = tau * (1 - math.exp(-t / tau)); return Vector(b[0]) + (Vector(b[0]) - Vector(a[0])) * k, Vector(b[1]) + (Vector(b[1]) - Vector(a[1])) * k, b[2] + (b[2] - a[2]) * k


def golovoj(a, t, povorot=0., sila=.035):
    """Голова на подушке живёт: чуть покачивается и поворачивается за рукой (povorot, рад, плюс - вправо от человека)."""
    b = a.pose.bones['golova']; b.rotation_mode = 'QUATERNION'; a['golova0'] = a.get('golova0') or list(b.rotation_quaternion); v = drozh(t, sila, 30); B = b.bone.matrix_local.to_quaternion()
    b.rotation_quaternion = B.inverted() @ Quaternion((0, 1, 0), povorot + v.x) @ Quaternion((1, 0, 0), .25 * v.y) @ B @ Quaternion(a['golova0'])


def golova_mir(a):
    """Куда поза кости увела голову от покоя, комната."""
    b = a.pose.bones['golova']; B = b.bone.matrix_local; return a.matrix_world @ B @ b.matrix_basis @ B.inverted()


def glaza(s, t, x, kuda=None, zr=3.2):
    """Глаза спящего: x - насколько открыты (0..1), kuda - на что смотрят (комната), zr - зрачок, мм. Звать после позы головы."""
    G = golova_mir(bpy.data.objects['KostiT'])
    for ob, e, z, O in s['glaza']:
        M = G @ O; p = M.inverted() @ Vector(kuda) if kuda else Vector((0, -99, 0)); az = max(-.6, min(.6, math.atan2(p.x, -p.y))); el = max(-.45, min(.5, math.atan2(p.z, -p.y))); oko.otkryt(ob, max(0, min(1, x * (1 + .5 * min(0, el)))))
        for o in ob:
            for n in range(1, 5): o.data.shape_keys.key_blocks[f'o{n}'].keyframe_insert('value', frame=t)
        e.matrix_world = M @ Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(-el, 4, 'X'); klyuch(e, t, True); pole(z.outputs[0], 'default_value', zr, t)


def smotri(otkuda, kuda, kren=0., verh=None):
    d = Vector(kuda) - Vector(otkuda); z = -d.normalized(); v = Vector(verh or (0, 0, 1)); x = v.cross(z)
    x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0)); R = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    return Matrix.Translation(otkuda) @ R @ Matrix.Rotation(math.radians(kren), 4, 'Z')


def perehod(A, B, k):
    """Между двумя взглядами без рывка: место по прямой, поворот по кратчайшей дуге."""
    a, b = A.to_quaternion(), B.to_quaternion(); a = -a if a.dot(b) < 0 else a; return Matrix.Translation(A.translation.lerp(B.translation, k)) @ a.slerp(b, k).to_matrix().to_4x4()


def _vremya(K):
    """Собственное время мухи по кадрам фильма: у хлопков и удара идёт медленнее, как всё вокруг."""
    return np.cumsum(np.interp(K, (740, 755, 775, 795, 832, 850, 865, 885, 1675, 1685, 1790, 1815), (1, .55, .55, 1, 1, .55, .55, 1, 1, .4, .4, 1)))


def _oblet(zer):
    """Облёт цели, номер = кадр фильма: то с одного бока (1), то с другого (-1), каждый заход своей длины и ширины."""
    r = np.random.default_rng(zer); T, P, z = [0.], [0.], 1
    while T[-1] < 2400: T.append(T[-1] + r.uniform(30, 52)); P.append(z * r.uniform(.65, 1)); z = -z
    f = _vremya(np.arange(2301)); i = np.clip(np.searchsorted(T, f, 'right') - 1, 0, len(T) - 2); T, P = np.array(T), np.array(P); k = (f - T[i]) / (T[i + 1] - T[i])
    return P[i] + (P[i + 1] - P[i]) * (.5 - .5 * np.cos(math.pi * k))


def _tropa(zer):
    """Путь мухи на весь фильм, номер = кадр фильма, единица = размах. Прямые броски случайной длины, на каждом изломе резкий, но скруглённый поворот. В слоумо время мухи тоже идёт медленнее."""
    r = np.random.default_rng(zer); T, P, v = [0.], [np.zeros(3)], np.zeros(3)
    while T[-1] < 2400:
        n = r.uniform(7, 18); q = r.uniform(-1, 1, 3); d = q - P[-1]; L = np.linalg.norm(d)
        if np.linalg.norm(q) < 1 and .5 < L < .12 * n and d @ v <= .4 * L * np.linalg.norm(v): T.append(T[-1] + n); P.append(q); v = d
    x = np.arange(0, 2400, .25); g = np.exp(-.5 * (np.arange(-40, 41) * .25 / 2.4) ** 2); g /= g.sum(); P = np.array(P); K = np.arange(2301)
    f = _vremya(K)
    return np.stack([np.interp(f, x, np.convolve(np.pad(np.interp(x, T, P[:, i]), 40, 'edge'), g, 'valid')) for i in range(3)], 1)


TROPA, VZOR = _tropa(5), _tropa(11) * .10          # куда бросает тело (вбок, вверх, назад) и куда при этом рыщет голова, рад
VIRAZH = np.convolve(np.gradient(np.gradient(TROPA[:, 0])), np.ones(7) / 7, 'same')


OBLET = _oblet(3)


def muha(M, T, c, r, metr=1., ob=0.):
    """Полёт мухи поверх пути сцены: мечется вокруг c с размахом r, глаза держат c, в повороте кренится. T - кадр фильма, metr - сколько единиц сцены в метре: ob - на сколько радиан облетает c вбок в каждую сторону. На стыках сцен r, c и ob должны совпадать."""
    c = Vector(c); os_ = (M.to_3x3() @ Vector((0, 1, 0)) + Vector((0, 0, 1))).normalized(); M = Matrix.Translation(c) @ Matrix.Rotation(ob * OBLET[T], 4, os_) @ Matrix.Translation(-c) @ M
    d = TROPA[T]; R = M.to_3x3(); v = M.translation + R @ Vector((d[0], d[1] * .7, d[2] * .6)) * r; k = math.tanh(r / metr / .03); q = Quaternion().slerp((c - M.translation).rotation_difference(c - v), .75)
    return Matrix.Translation(v) @ (q.to_matrix() @ R).to_4x4() @ Matrix.Rotation(VZOR[T, 0] * k, 4, 'X') @ Matrix.Rotation(VZOR[T, 1] * k, 4, 'Y') @ Matrix.Rotation(-.25 * math.tanh(VIRAZH[T] * 45) * k, 4, 'Z')


RAZ = .09          # обычный размах метаний, м


_kv = {}
def klyuch(o, t, masht=False):
    """Ставит ключи объекту: место и поворот, без скачка знака кватерниона."""
    o.rotation_mode = 'QUATERNION'; q = o.rotation_quaternion.copy()
    if o.name in _kv and q.dot(_kv[o.name]) < 0: q.negate(); o.rotation_quaternion = q
    _kv[o.name] = q; o.keyframe_insert('location', frame=t); o.keyframe_insert('rotation_quaternion', frame=t)
    if masht: o.keyframe_insert('scale', frame=t)


def klyuch_kosti(a, t):
    klyuch(a, t, True)
    for b in a.pose.bones:
        b.rotation_mode = 'QUATERNION'; n = a.name + b.name; q = b.rotation_quaternion.copy()
        if n in _kv and q.dot(_kv[n]) < 0: q.negate(); b.rotation_quaternion = q
        _kv[n] = q; b.keyframe_insert('rotation_quaternion', frame=t); b.keyframe_insert('location', frame=t)


def pole(vl, imya, x, t):
    setattr(vl, imya, x); vl.keyframe_insert(imya, frame=t)


# ---------- комната ----------
def otkryt_okno():
    """Средняя створка распахнута на улицу: через неё комар и влетает. В остальных стёкла."""
    a, b, c, d = komnata.OKNO; Y = komnata.Y1; sh = (b - a) / 3; bel = bpy.data.materials['BelayaKraska']; D = bpy.data.objects
    for o in [o for o in D if o.name.startswith('Per') and max(abs(v.co.x - w.co.x) for v in o.data.vertices for w in o.data.vertices) > .5]: D.remove(o)          # сплошные поперечины
    u = Uzly('SteklO'); tr = u.n('BsdfTransparent'); gl = u.n('BsdfGlossy', {'Roughness': .02}); mx = u.n('MixShader', {0: u.m('MULTIPLY', u.n('LayerWeight', {0: .25}).outputs[0], .6)}); u.t.links.new(tr.outputs[0], mx.inputs[1]); u.t.links.new(gl.outputs[0], mx.inputs[2]); u.t.links.new(mx.outputs[0], u.vyhod.inputs[0])
    st = []
    for i in range(3):
        x0, x1 = a + sh * i, a + sh * (i + 1); r = .030 if i == 1 else 0; n = []
        for j in (1, 2, 3): z = c + (d - c) * j / 4; h = .022 if j == 2 else .013; n.append(komnata.yashchik('Per', (x0 + r, Y + .02, z - h), (x1 - r, Y + .06, z + h), bel))
        g = komnata.obj('PerSteklo', [(x0 + r, Y + .04, c), (x1 - r, Y + .04, c), (x1 - r, Y + .04, d), (x0 + r, Y + .04, d)], [(0, 1, 2, 3)], u.mat); g.visible_shadow = False; n.append(g)
        if i == 1:
            for p, q in (((x0 + .015, c + .004), (x0 + .045, d - .004)), ((x1 - .045, c + .004), (x1 - .015, d - .004)), ((x0 + .015, c + .004), (x1 - .015, c + .045)), ((x0 + .015, d - .045), (x1 - .015, d - .004))): n.append(komnata.yashchik('Per', (p[0], Y + .02, p[1]), (q[0], Y + .06, q[1]), bel))
            pet = Vector((x1 - .013, Y + .06, 0)); st = n
    for o in st: o.matrix_world = Matrix.Translation(pet) @ Matrix.Rotation(math.radians(-104), 4, 'Z') @ Matrix.Translation(-pet)


def fasad():
    """Стена дома снаружи: кирпич, откосы и каменный подоконник."""
    a, b, c, d = komnata.OKNO; Y = komnata.Y1 + .16; k = komnata.tkan('Kirpich', 'red_brick_03', 1.3, cvet=(.36, .24, .21), glub=.006); s = komnata.tkan('Kamen', 'white_plaster_rough_01', .8, cvet=(.55, .55, .55), glub=.003); r = []
    for p, q in (((-6, -3), (a, 6)), ((b, -3), (6, 6)), ((a, -3), (b, c)), ((a, d), (b, 6))): r.append(komnata.yashchik('Fasad', (p[0], Y, p[1]), (q[0], Y + .05, q[1]), k, 0))
    r.append(komnata.yashchik('Fasad', (a - .12, Y - .02, c - .09), (b + .12, Y + .13, c - .002), s, .008)); r.append(komnata.yashchik('Fasad', (a - .16, Y + .01, d), (b + .16, Y + .075, d + .15), s, .008))
    for x in (a - .11, b): r.append(komnata.yashchik('Fasad', (x, Y + .01, c), (x + .11, Y + .065, d), s, .006))
    return r


def otkryt_komnatu(den):
    bpy.ops.wm.open_mainfile(filepath=f"{MODELI}/komnata_{'den' if den else 'noch'}.blend")
    sc = bpy.context.scene; cam = bpy.data.objects.new('Kamera', bpy.data.cameras.new('Kamera')); sc.collection.objects.link(cam); sc.camera = cam
    c = cam.data; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = 18; c.clip_start = .0008; c.clip_end = 40; c.dof.use_dof = True; c.dof.aperture_fstop = 90
    vyklyuchatel(); polumrak(); s = dict(sc=sc, cam=cam)
    if not den: otkryt_okno()
    s['telo'], s['krov'] = komar.sozdat(.001); s['nogi'] = bpy.data.objects['Nogi']
    bt = bpy.data.collections.new('BezTeniKomara'); [bt.objects.link(o) for r in (s['telo'], s['nogi']) for o in (r, *r.children_recursive)]          # иначе по одеялу ползёт тёмное пятно
    for x in bt.collection_objects: x.light_linking.link_state = 'EXCLUDE'
    for o in sc.objects:
        if o.type == 'LIGHT' and o.name != 'Luna': o.light_linking.blocker_collection = bt
    a, poza, _ = chelovek_(); chelovek.zhily(a, bpy.data.objects['Telo'], bpy.data.objects['VolosyRuk'])
    s['glaza'] = [oko.v_komnate(bpy.data.objects['Telo'], zn) for zn in (-1, 1)]          # до сглаживания: оно запоминает число точек, а глаз вырезает в голове дыру
    chelovek.razgladit_kisti(a, bpy.data.objects['Telo']); [chelovek.poza_ruki(a, z, poza[z] - np.array(a.location), (-1, .1, -.25)) for z in 'LR']; vdavit(poza); bpy.context.view_layer.update()
    glaza(s, 0, 0); global OKO; OKO = golova_mir(a) @ s['glaza'][0][3]
    for im in ('Strizhka', 'Brovi', 'VolosyGrudi'): bpy.data.objects[im].cycles.use_deform_motion = False          # голова и грудь движутся медленно: смаз их волос не виден, а кадр из-за него вдвое дольше
    return s


def polumrak():
    """Слабый ровный свет ночи, один и тот же во всех сценах: иначе в тенях то видно, то нет. Сами лампы камера не видит, на комара и сеть они не светят."""
    for im, mesto, r, sila, cv in (('Verh', (.1, -.5, 2.55), 1.8, POLUMRAK[0], (1, .90, .80)), ('Bok', (-.3, 1.6, 1.0), 1.4, POLUMRAK[1], (.92, .92, 1)), ('Pravo', (1.6, -.4, 1.4), 1.2, POLUMRAK[2], (1, .92, .84))):
        L = bpy.data.objects.new(im, bpy.data.lights.new(im, 'AREA')); bpy.context.scene.collection.objects.link(L); L.location = mesto; L.rotation_euler = (Vector(mesto) - Vector((0, -.7, .6))).to_track_quat('Z', 'Y').to_euler(); L.data.size = r; L.data.color = cv; L.data.energy = sila; L.data.specular_factor = 0
    for n, k in (('LunaNebo', .40), ('Luna', .75)): bpy.data.objects[n].data.energy *= k          # ночь тёмная, светит только луна


POLUMRAK = (1.6, 1.4, 2.)


def v_osyah_glaza(k, t):
    """Хоботок и поджатые лапы летящего комара в осях камеры: лапы покачиваются. Тело ниже взгляда: не закрывает середину."""
    M = Matrix.Rotation(-.15, 4, 'X')
    return M @ Matrix.Scale(k, 4), M @ Matrix.Translation((0, k * (.10 + .10 * math.sin(t * .21)), 0)) @ Matrix.Rotation(.05 * math.sin(t * .17), 4, 'Z') @ Matrix.Scale(k, 4)


def telo_v_polyote(s, t, sk=1., vniz=0.):
    """Хоботок и поджатые лапы летят вместе с камерой. sk - во сколько раз медленнее качаются лапы, vniz - на сколько они опущены, рад."""
    T, L = v_osyah_glaza(s['telo']['k'], t * sk); s['telo'].matrix_world = s['cam'].matrix_world @ T; s['nogi'].matrix_world = s['cam'].matrix_world @ Matrix.Rotation(-vniz, 4, 'X') @ L
    for o in (s['telo'], s['nogi']): klyuch(o, t)


def luch(x, y, z=1.6, tolko=None):
    """Высота поверхности под точкой (одеяло, постель)."""
    dg = bpy.context.evaluated_depsgraph_get(); ok, p, n, i, o, m = bpy.context.scene.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)))
    return p.z if ok else 0.


def polozhit(q, zn, naruzhu=.20, kren=.42):
    """Одеяло у бедра поднимается горкой: лежащая кисть чуть отведена от тела и наклонена по склону, большим пальцем вверх. Пальцы прямые."""
    F = hlopok.ramka(q, zn); f, s, n = F.T; f1 = f * math.cos(naruzhu) - s * math.sin(naruzhu); s1 = s * math.cos(naruzhu) + f * math.sin(naruzhu)
    G = np.stack([f1, s1 * math.cos(kren) - n * math.sin(kren), n * math.cos(kren) + s1 * math.sin(kren)], 1); r = (q - q[1]) @ (G @ F.T).T + q[1]; r[0] = q[0]; return r


def vdavit(poza):
    """Ткань проминается под лежащими пальцами: опускается ниже них, рядом плавно поднимается."""
    o = bpy.data.objects['Odeyalo']; P = chelovek.massiv(o.data); z = P[:, 2].copy()
    for q in poza.values():
        for i in range(5):
            c = 2 + 4 * i
            for A, B in ((q[1], q[c]), *((q[c + j], q[c + j + 1]) for j in range(3))):
                R = .012 if i == 0 else .010; d = B - A; h = np.clip(((P[:, :2] - A[:2]) @ d[:2]) / (d[:2] @ d[:2]), 0, 1); r = np.linalg.norm(P[:, :2] - A[:2] - h[:, None] * d[:2], axis=1)
                z = np.minimum(z, A[2] + h * d[2] - R - .010 + .9 * np.maximum(r - R, 0))
    print('одеяло промято на', round(float((P[:, 2] - z).max()) * 1000), 'мм'); P[:, 2] = z; o.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); o.data.update()


def chelovek_():
    """Скелет спящего, позы рук вдоль тела в мировых точках и место на левом предплечье, куда сядет комар."""
    a = bpy.data.objects['KostiT']; sm = np.array(a.location); poza = {s: hlopok.pryamye(np.array(a['pokoj' + s]).reshape(22, 3) + sm, 1 if s == 'L' else -1) for s in 'LR'}; poza = {s: polozhit(p, 1 if s == 'L' else -1) for s, p in poza.items()}; q = poza['L']
    return a, poza, Vector(q[1]) * .65 + Vector(q[0]) * .35 + Vector((0, 0, .030))


def dyhanie(kadry, f0):
    """Грудь и одеяло поднимаются на вдохе: 7 мм, вдох раз в четыре секунды. f0 - кадр фильма, с которого идёт сцена (sborka.NACH): на стыках грудь не прыгает."""
    for im in ('Telo', 'VolosyGrudi', 'Odeyalo'):
        o = bpy.data.objects[im]; P = chelovek.massiv(o.data); P[:, 2] += .007 * np.exp(-(P[:, 0] / .17) ** 2 - ((P[:, 1] + .74) / .22) ** 2); o.shape_key_add(name='0'); k = o.shape_key_add(name='vdoh'); k.data.foreach_set('co', P.astype(np.float32).ravel())
        for t in kadry: k.value = .5 - .5 * math.cos(2 * math.pi * (t + f0) / 120); k.keyframe_insert('value', frame=t)


OPORA = (.037, .018)          # полтолщины ладони у запястья и у костяшек, м


def kontakt(q, gib):
    """Ладони встречаются на плоскости x=0 и зеркальны, поэтому палец упирается в неё, как в палец другой руки, и сквозь не проходит. gib - упругий отгиб пальцев от ладони, радианы. Когда ладони почти сошлись, пальцы ложатся друг на друга по всей длине."""
    q = q.copy(); st = np.sign(q[10, 0]); zhim = max(0, 1 - max(0, st * q[10, 0] - OPORA[1]) / .02); f = q[10] - q[1]; s = (q - q[1]) @ f / (f @ f)
    mg = lambda x: .5 * (x + math.hypot(x, .008)) if x > -.05 else 0.; q[:, 0] += st * (mg(OPORA[0] - st * q[1, 0]) * (1 - s) + mg(OPORA[1] - st * q[10, 0]) * s)          # запястье и костяшки не ближе толщины ладони
    for i in range(5):
        c = 2 + 4 * i; g = gib * (.6 if i == 0 else 1)
        for j in range(1, 4):
            v = q[c + j] - q[c + j - 1]; L = np.linalg.norm(v); v = v + np.array([st * g * j / 2 * L, 0, 0]); v *= L / np.linalg.norm(v)
            nado = ((.022, .014, .011) if i == 0 else (.0105, .0095, .0085))[j - 1] - st * (q[c + j - 1, 0] + v[0])
            if nado < 0: nado = max(nado, -.012) * zhim
            if nado: vx = np.clip(v[0] + st * nado, -.95 * L, .95 * L); r = np.hypot(v[1], v[2]); v = np.array([vx, *(v[1:] / r * math.sqrt(L * L - vx * vx))])
            d = q[c + j - 1] + v - q[c + j]; q[c + j:c + 4] += d
    return q


def poza_hlopka(a, z, q, u, lok=(-.6, .4, -.6), gib=0., nazad=9.):
    """u: 0 хлопает, 1 рука лежит. В записи правая кисть заломлена на 60 градусов: доворачиваем её в плоскости ладони вслед за предплечьем. nazad - насколько кисть может отогнуться назад, рад: на фото автора 10-15 градусов на замахе и около 30 при касании."""
    l = tuple(np.array(lok) * (1 - u) + np.array((-1, .1, -.25)) * u); E = np.array(chelovek.poza_ruki(a, z, q, l))
    if u < 1:
        f, s, n = hlopok.ramka(q, 1 if z == 'L' else -1).T; v = q[1] - E; v = v / np.linalg.norm(v); ug = math.atan2(np.cross(f, v) @ n, f @ v); c = (q[1] + q[10]) / 2
        q = (q - c) @ chelovek.osv(n, float(np.clip(ug * .9, -1, 1)) * (1 - u)).T + c; f, s, n = hlopok.ramka(q, 1 if z == 'L' else -1).T; e = math.atan2(v @ n, v @ f); q = (q - c) @ chelovek.osv(np.cross(f, n), max(0., e - nazad) * (1 - u)).T + c; E = np.array(chelovek.poza_ruki(a, z, kontakt(q, gib), l))
    return E


def promyat(s, dugi):
    """Одеяло уступает рукам. dugi: {кадр: [(плечо, локоть, запястье), ...]} в комнате; ткань под рукой опускается ниже неё, рядом плавно поднимается."""
    o = bpy.data.objects['Odeyalo']; P = chelovek.massiv(o.data); o.shape_key_add(name='0'); kk = sorted(dugi)
    for i, t in enumerate(kk):
        z = P[:, 2].copy()
        for tri in dugi[t]:
            for A, B, ra, rb in zip(tri, tri[1:], (.056, .046), (.046, .034)):
                A, B = np.array(A), np.array(B); d = B - A; h = np.clip(((P[:, :2] - A[:2]) @ d[:2]) / max(d[:2] @ d[:2], 1e-6), 0, 1); r = np.linalg.norm(P[:, :2] - A[:2] - h[:, None] * d[:2], axis=1); R = ra + (rb - ra) * h
                z = np.minimum(z, A[2] + h * d[2] - np.sqrt(np.maximum(R ** 2 - r ** 2, 0)) - .014 + 1.6 * np.maximum(r - R, 0))
        k = o.shape_key_add(name=f'p{t}'); Q = P.copy(); Q[:, 2] = z; k.data.foreach_set('co', Q.astype(np.float32).ravel())
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(kk): k.value = float(j == i); k.keyframe_insert('value', frame=kk[j])
        for f in k.id_data.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            if f.data_path.endswith(f'["p{t}"].value'): [setattr(q, 'interpolation', 'LINEAR') for q in f.keyframe_points]


VYKL = Vector((.585, -.36, .468))


def vyklyuchatel():
    """Выключатель на проводе от лампы лежит на краю кровати рядом с кистью: до самой лампы лёжа не дотянуться."""
    u = Uzly('Vykl'); u.itog(cvet=(.62, .56, .46), sher=.35, blik=.5); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, 'co', Vector((v.co.x * .062, v.co.y * .026, v.co.z * .016))) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.005, segments=3, affect='EDGES')
    me = bpy.data.meshes.new('Vykl'); bm.to_mesh(me); me.shade_smooth(); me.materials.append(u.mat); o = bpy.data.objects.new('Vykl', me); o.location = VYKL + Vector((0, 0, .008)); o.rotation_euler.z = 1.5; bpy.context.scene.collection.objects.link(o)
    c = bpy.data.curves.new('Provod', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .0022; p = c.splines.new('NURBS'); q = [Vector(x) for x in ((.587, -.388, .476), (.592, -.44, .474), (.612, -.56, .471), (.596, -.70, .471), (.615, -.84, .472), (.68, -1.0, .445), (.765, -1.14, .52), (.825, -1.245, .67), (.85, -1.265, .714), (.885, -1.275, .708), (.965, -1.325, .708), (1.035, -1.365, .708))]; p.points.add(len(q) - 1)
    for a, b in zip(p.points, q): a.co = (*b, 1)
    p.use_endpoint_u = True; c.materials.append(u.mat); bpy.context.scene.collection.objects.link(bpy.data.objects.new('Provod', c))


def ruka_na(a, sm, cel, opora, lok, n=(0, 0, 1)):
    """22 точки правой руки (комната): ладонь на поверхности с нормалью n, точка opora(q) попадает в cel. Кисть продолжает предплечье: вбок запястье почти не гнётся."""
    p = hlopok.pryamye(chelovek.tochki_pokoya(a), 1); f = np.array([-.4, .8, 0]); cel, n = np.array(cel), np.array(n, float) * [-1, 1, 1]          # считаем зеркально, как левую
    for _ in range(8):
        f = f - n * (f @ n); f = f / np.linalg.norm(f) - n * .10; f /= np.linalg.norm(f); s = np.cross(-n, f); s /= np.linalg.norm(s); G = np.stack([f, s, np.cross(f, s)], 1)
        q = (p - p[1]) @ (G @ hlopok.ramka(p, 1).T).T * [-1, 1, 1]; q = q - opora(q) + cel; f = (q[1] - sm - chelovek.poza_ruki(a, 'R', q - sm, lok)) * [-1, 1, 1]
    return q


def ruka_na_vykl(a, sm): return ruka_na(a, sm, VYKL + Vector((0, 0, .024)), lambda q: q[9], LOKOT)


LOKOT = (-1, .1, -.25)          # локоть наружу и чуть вниз


def k_vyklyuchatelyu(a, pokoj, sm, u):
    """Правая рука: 0 лежит вдоль тела, 1 палец на выключателе. Рука отводится от плеча почти прямой."""
    q = hlopok.mezhdu_poz(pokoj['R'], ruka_na_vykl(a, sm), u, -1) + np.array([.012, 0, .05]) * math.sin(math.pi * u) ** 1.5; chelovek.poza_ruki(a, 'R', q - sm, LOKOT); assert a['izlomR'] < 40, 'запястье заломлено'


def u_cheloveka(h):
    """Полёт от пробуждения до посадки, h = кадр фильма - 717. Комар не лезет под руки: держится сбоку и рвётся к шее. Первый раз ладони перехватывают его спереди (52), второй раз он быстро ныряет слева к самой шее (113) и удирает вверх, проскакивает между ладоней, и они смыкаются следом, выше и левее: кончики пальцев прямо перед глазами (142). Потом уходит под потолок (люстра висит над изножьем, y > .18) и кружит там, пока человек гасит лампу (350)."""
    v = put([(-138, (.02, -.95, 1.05)), (-112, (-.22, -.62, 1.10)), (-88, (.02, -.02, 1.02)), (-68, (.42, .10, .95)), (-44, (.88, -.18, 1.08)), (-20, (.92, -.62, 1.28)), (4, (.72, -.18, 1.42)), (28, (.42, -.20, 1.24)), (52, (.21, -.47, 1.05)), (70, (.34, -.30, 1.36)), (88, (-.10, -.22, 1.54)), (102, (-.36, -.56, 1.34)), (113, (-.24, -.90, 1.06)), (122, (-.07, -.90, 1.04)), (132, (.05, -.72, 1.12)), (142, (.075, -.600, 1.255)), (149, (.13, -.55, 1.38)),
             (160, (.24, -.44, 1.62)), (186, (.64, -.06, 1.88)), (214, (.08, -.24, 2.14)), (244, (-.62, -.14, 2.22)), (274, (-.16, -.40, 2.14)), (302, (.54, -.08, 2.02)), (330, (.42, -.18, 1.86)), (356, (-.06, -.02, 1.84)), (384, (-.44, -.20, 1.58)), (412, (-.36, -.62, .98)), (440, (-.33, -.70, .70))], h)
    c = put([(-138, (.30, -.50, .60)), (-100, (.40, -.45, .52)), (-66, VYKL), (-44, (.25, -.62, .70)), (-14, (0, -.80, .80)), (24, (0, -.78, .84)), (46, (-.02, -.53, .96)), (60, (-.02, -.55, .94)), (86, (0, -.86, .80)), (108, (.02, -1.06, .72)), (122, (.03, -.94, .78)), (132, (.08, -.86, .86)), (142, (.09, -.71, 1.07)), (152, (.08, -.72, 1.05)), (172, (.02, -.70, .84)), (214, (.02, -.62, .70)), (262, (.18, -.58, .60)), (302, (.36, -.58, .55)), (352, (.36, -.58, .55)), (384, (-.08, -.52, .54)), (412, (-.36, -.34, .52)), (440, (-.34, -.20, .50))], h)
    p, a = pl(h, 92, 132), math.pi * pl(h, 338, 430); return v, c, smotri(v, c, 0, (p * math.sin(a), -p * math.cos(a), 1 - .5 * p))          # сверху голова человека вверху кадра, на спуске разворот к кисти


def razmah(h): return .07 * pl(h, -138, -84) * (1 - .85 * pl(h, 112, 130) * (1 - pl(h, 142, 160))) + .07 * pl(h, 160, 214) - .12 * pl(h, 372, 433)          # метания, м: у ладоней почти нет, под потолком шире


def zazor(t, c):
    """Половина расстояния между ладонями, t - кадров до касания, c - когда ладони сошлись. Одна плавная кривая без изломов: настоящая замедленная съёмка, а не растянутое видео."""
    return c + (.25 - c) * (1 - (max(0, 40 + t) / 40) ** 1.8) if t < 0 else pl(t, 3, 40, c, .25)


def snyat_hlop(s, kadry):
    """Два хлопка (запись Rocketbox). Оба с одной скоростью: руки сводятся спокойно, под конец быстрее. Первый (52) спереди и мимо: комар справа от ладоней. Второй (142) выше и ближе к лицу: руки догоняют комара, который метнулся к шее и удирает вверх. Потом человек сам гасит лампу (350)."""
    d = np.load(MODELI + '/hlopok/f_claphands_01.npz')['d']; a, pokoj, _ = chelovek_(); sm = np.array(a.location)
    # как на видео автора: руки почти прямые, сходятся узким клином вперёд-вверх, кисть продолжает предплечье.
    U = np.array([0, -.995, .10]); vdol = np.array([0, .88, .475]); LOK_H = (-.56, -.2, -.8); C = np.array([0, -.949, sm[2] + .10]) + np.array([0, .41, .36]); vverh = np.cross(vdol, [1., 0, 0]); vverh *= np.sign(vverh @ U)
    C2 = np.array([.09, -.689, 1.11]); vdol2 = np.array([0, .52, .854]); pr_, pr2 = hlopok.udar(d, 28, C, (-1, 0, 0), vdol), hlopok.udar(d, 28, C2, (-1, 0, 0), vdol2); pov = chelovek.osv(np.array([1., 0, 0]), .025); kon = 142                                                                  # кадр касания
    kz = np.arange(16, 28.1, .25); zaz = np.array([(pr_(k)[1] + pr_(k)[10])[0] / 2 for k in kz])
    def ruki(k):                                                              # в записи одна ладонь выше другой: берём правую и отражаем, вторая чуть повёрнута и на сантиметр дальше: сбоку одна ладонь почти закрывает другую, как на видео автора
        q = pr_(k); return (q * [-1, 1, 1] - C) @ pov.T + C - .005 * vdol + .004 * vverh, q + .005 * vdol
    def ruki2(k):
        q = pr2(k); return (q * [-1, 1, 1] + [2 * C2[0], 0, 0] - C2) @ pov.T + C2 - .005 * vdol2 - .004 * vverh, q + .005 * vdol2
    dugi = {}; vykl = ruka_na_vykl(a, sm)
    def poza(t, klyuchi=True):
        g = zazor(t - (52 if t < 97 else kon), zaz[-1]); k = float(np.interp(-g, -zaz, kz)) if t < kon else 28 + 5.3 * pl(t, kon + 12, kon + 44)
        m = pl(t, 62, 122); p = [hlopok.mezhdu_poz(x, y_, m, 1 - 2 * i) for i, (x, y_) in enumerate(zip(ruki(k), ruki2(k)))]; tri = []; y = t - (52 if t < 97 else kon); gib = .10 * pl(y, -14, -4) if y < 0 else .10 * math.exp(-y / 4) * math.cos(y * .9)          # на замахе пальцы отстают, после удара пружинят
        for i, z in enumerate('LR'):
            u = pl(t, 158, 244) if t > 0 else 1 - pl(t, -58 + 8 * (z == 'L'), -4); lezh = vykl if t < 0 and z == 'R' else pokoj[z]          # до нуля: щёлкнул светом и поднимает руки
            E = poza_hlopka(a, z, hlopok.mezhdu_poz(p[i] + np.array(drozh(t, .022, 40 + 9 * i)) * min(1, (g - zaz[-1]) / .12), lezh, u, 1 - 2 * i) + np.array([0, 0, .06 * math.sin(math.pi * u) * (t < 0)]) - sm, u, LOK_H, gib, .20 + .17 * max(0, 1 - g / .20) ** 1.5); tri.append((np.array(a['ple']) * (1 if z == 'L' else -1, 1, 1) + sm, E + sm, (p[i] * (1 - u) + lezh * u)[1]))
        s['kisti'] = p; return tri
    blizko, izlom = {}, 0.; dyhanie(kadry, 717)
    for t in range(-72, 253, 4): dugi[t] = poza(t)
    dugi[260] = []; promyat(s, dugi)
    for t in kadry:
        poza(t)
        if t > 256: k_vyklyuchatelyu(a, pokoj, sm, pl(t, 268, 346) - .004 * pl(t, 346, 352))
        golovoj(a, t, .12 * (1 - pl(t, -60, 0)) + .14 * pl(t, 262, 330)); klyuch_kosti(a, t)
        izlom = max(izlom, a['izlomL'], a['izlomR'])
        v, g, M = u_cheloveka(t); glaza(s, t, (.8 - .25 * pl(t, -68, -60) * (1 - pl(t, -30, 40))) * mig(t, (-66, 20, 56, 146, 205, 290)), v, 3. - 1.2 * pl(t, -68, -40)); s['cam'].matrix_world = muha(M, 717 + t, g, razmah(t)); klyuch(s['cam'], t); telo_v_polyote(s, t)
        if 30 < t < 160: blizko[t] = min(float(np.linalg.norm(q - np.array(s['cam'].matrix_world.translation), axis=1).min()) for q in s['kisti'])
        pole(s['cam'].data, 'lens', pl(t, 200, 300, 15, 19), t); pole(s['cam'].data.dof, 'focus_distance', max(.07, (g - v).length), t)
    print('ХЛОПКИ: излом запястья до', round(izlom), 'градусов; от глаза до пальцев, см', {t: round(x * 100, 1) for t, x in blizko.items() if t % 5 == 2}); assert izlom < 40, 'запястье заломлено'
    s['cam'].data.dof.aperture_fstop = 45; s['sc'].render.use_motion_blur = True; s['sc'].render.motion_blur_shutter = .2


def volny(kadry, rot):
    """Волны дыхания: полупрозрачные оболочки, расходятся ото рта в темноту."""
    u = Uzly('Dyhanie'); f = u.n('LayerWeight', {0: .32}).outputs[1]; p = u.n('TexCoord').outputs['Object']
    q = u.m('MULTIPLY', u.m('POWER', f, 1.8), u.plavno(u.noise(p, 1.5, 5, .6), .40, .68)); si = u.n('ObjectInfo').outputs['Alpha']
    e = u.n('Emission', {0: (.25, .75, 1), 1: 1.3}); tr = u.n('BsdfTransparent'); mx = u.n('MixShader', {0: u.m('MULTIPLY', u.m('MULTIPLY', q, si), .42)}); u.t.links.new(tr.outputs[0], mx.inputs[1]); u.t.links.new(e.outputs[0], mx.inputs[2]); u.t.links.new(mx.outputs[0], u.vyhod.inputs[0])
    u.mat.surface_render_method = 'BLENDED'; ob = []
    for i in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=rot); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(u.mat); o.visible_shadow = False; ob.append(o)
    for t in kadry:
        for i, o in enumerate(ob):
            f = ((t + i * 38) % 190) / 190; r = .04 + 1.9 * f; o.location = Vector(rot) + Vector((0, .55 * f, .75 * f)); o.scale = (r * .8, r * .8, r); o.color = (1, 1, 1, min(1, f * 8) * (1 - f) ** 1.3 * pl(t, 4, 44) * (1 - pl(t, 118, 148)))
            for c in ('location', 'scale', 'color'): o.keyframe_insert(c, frame=t)


ROT = (-.01, -1.11, .715)


def styk(t, n, a, b):
    """Полёт не обрывается: первые n кадров сцены взгляд a (конец прошлой) перетекает в b. Взгляд: место, цель, крен."""
    k = pl(t, 0, n); return Vector(a[0]).lerp(Vector(b[0]), k), Vector(a[1]).lerp(Vector(b[1]), k), a[2] + (b[2] - a[2]) * k


def vzgl_temno(t):
    zh = pl(t, 30, 80) + pl(t, -30, 0, 1, 0)          # в самом проёме летит ровно
    return put([(-75, (.75, 5.2, .95)), (-38, (.10, 4.0, 1.45)), (0, (-.40, 2.95, 1.72)), (34, (-.40, 2.36, 1.735)), (60, (-.38, 1.98, 1.76)), (150, (-.10, .95, 1.55)), (205, (.02, .45, 1.20))], t) + drozh(t, .035 * zh), put([(-75, (-.35, 2.3, 1.5)), (-20, (-.38, 2.1, 1.72)), (20, (-.33, 0, 1.35)), (60, (-.10, -.8, .9)), (150, (0, -.95, .72)), (205, (0, -1.0, .72))], t), 5 * math.sin(t * .05) * zh


def vzgl_odeyalo():
    ys = np.linspace(.27, -.70, 40); xs = .22 * np.sin(np.linspace(0, 8.5, 40)); hs = [max(luch(x + a, y + b) for a in (-.05, 0, .05) for b in (-.07, 0, .05)) for x, y in zip(xs, ys)]; hs = np.convolve(np.pad(hs, 3, 'edge'), np.ones(7) / 7, 'valid')
    def f(t):
        i = (t / 120) ** .95; x, y, h = (float(np.mean(np.interp(i + np.linspace(-.05, .05, 15), np.linspace(0, 1, 40), q))) for q in (xs, ys, hs))
        return styk(t, 44, vzgl_temno(150 + t), (Vector((x, y, h + .080 + .05 * (1 - pl(t, 0, 40)))) + drozh(t, .010), Vector((x * .3, min(y - .35, -1.0), .78)), -14 * math.cos(i * 8.5 + .4)))
    return f


def vzgl_vozduh(t, p):
    return put([(0, p + Vector((.10, .20, .32))), (60, p + Vector((-.10, .60, .85)))], t) + drozh(t, .03), p + Vector((.05 + .18 * pl(t, 0, 60), -.16 * pl(t, 0, 60), 0)), 20 * math.sin(t * .06)


def snyat_temno(s, kadry):
    dyhanie(kadry, 75)
    fas = fasad(); volny(kadry, ROT); ne, ne2 = bpy.data.collections.new('BezLuny'), bpy.data.collections.new('BezLuny2')          # раму видно с улицы в упор: в лунном свете она выгорает добела
    for o in bpy.data.objects:
        if o.name.startswith(('Rama', 'Per', 'StenaO', 'Podok')): ne.objects.link(o); ne2.objects.link(o)
    for r in (s['telo'], s['nogi']):
        for o in (r, *r.children_recursive): ne2.objects.link(o)          # иначе в проёме лапки вспыхивают белым
    for o in fas: ne2.objects.link(o)          # свет проёма висит перед стеной и выжег бы её
    for l, n in (('Luna', ne), ('LunaNebo', ne2)):
        for co in n.collection_objects: co.light_linking.link_state = 'EXCLUDE'
        bpy.data.objects[l].light_linking.receiver_collection = n
    N = bpy.data.objects['LunaNebo']; svoj = bpy.data.collections.new('SvetKomara'); K = bpy.data.objects.new('SvetKomara', bpy.data.lights.new('SvetKomara', 'SUN')); s['sc'].collection.objects.link(K)          # тот же свет окна для комара, но нарастает плавно
    K.rotation_euler = N.rotation_euler; K.data.color = N.data.color; K.data.angle = .5; K.light_linking.receiver_collection = svoj; sila = N.data.energy / (math.pi * (N.location - smotri(*vzgl_temno(149)).translation).length_squared)
    for r in (s['telo'], s['nogi']):
        for o in (r, *r.children_recursive): svoj.objects.link(o)
    for t in kadry: vz = vzgl_temno(t); s['cam'].matrix_world = muha(smotri(*vz), 75 + t, vz[1], RAZ * (.2 + 1.8 * pl(t, 32, 76) - pl(t, 104, 149) + 1.8 * pl(t, -34, -2, 1, 0)), ob=.50 * pl(t, 36, 84) + .32 * pl(t, -44, -8, 1, 0)); klyuch(s['cam'], t); telo_v_polyote(s, t); pole(K.data, 'energy', sila * pl(t, 70, 140), t)


def u_ruki(s, t):
    """Первые кадры посадки (snyat_ruka) в комнате, без метаний мухи. До нуля летим с той же скоростью."""
    a, b = (KR(podlyot(s, x)) for x in (0, 1)); return Matrix.Translation((b.translation - a.translation) * t) @ a if t < 0 else KR(podlyot(s, t))


def mig(t, kogda=(46, )):
    """1 - глаз открыт, 0 - моргнул: на 4 кадра в каждый из моментов kogda."""
    return min(1, *(abs(t - k) / 4 for k in kogda), 1)


def snyat_vkl(s, kadry):
    """Проснулся: комар отлетает от лица и кружит сбоку, в темноте рука ползёт к выключателю и нажимает (62-66). Дальше тот же полёт при свете: snyat_hlop с кадра -70."""
    a, pokoj, _ = chelovek_(); sm = np.array(a.location); dyhanie(kadry, 579)
    for t in kadry:
        k = pl(t, 0, 50); v, g, M = u_cheloveka(t - 138); M = muha(perehod(u_glaza(84 + t), M, k), 579 + t, g, razmah(t - 138)); s['cam'].matrix_world = M; klyuch(s['cam'], t); telo_v_polyote(s, t)
        k_vyklyuchatelyu(a, pokoj, sm, pl(t, 14, 58) - .004 * pl(t, 60, 65)); golovoj(a, t, .12 * pl(t, 6, 52), .035 * pl(t, 0, 30)); klyuch_kosti(a, t); glaza(s, t, .8 * pl(t, 4, 12) * mig(t), M.translation, 1.8 + 1.2 * pl(t, 0, 30)); pole(s['cam'].data, 'lens', pl(t, 0, 24, 27, 15), t); pole(s['cam'].data.dof, 'focus_distance', ((vzgl_glaz(84)[0].length - 14.5) * .001) * (1 - k) + (g - v).length * k, t)


def snyat_posle(s, kadry):
    """Свет только что погас: рука возвращается с выключателя, комар из-под потолка пикирует на другую."""
    a, pokoj, p = chelovek_(); sm = np.array(a.location); na_ruku(s); dyhanie(kadry, 1070)
    for t in kadry:
        v, g, M = u_cheloveka(t + 353); M = muha(perehod(M, u_ruki(s, t - 80), pl(t, 40, 80)), 1070 + t, g.lerp(SEL, pl(t, 14, 60)), razmah(t + 353)); s['cam'].matrix_world = M; k_vyklyuchatelyu(a, pokoj, sm, 1 - pl(t, 6, 66)); golovoj(a, t + 353, .14 * (1 - pl(t, 10, 74)), .035 * (1 - pl(t, 40, 80))); klyuch_kosti(a, t); glaza(s, t, .8 * (1 - pl(t, 8, 34)), M.translation); pole(s['cam'].data, 'lens', pl(t, 0, 70, 19, 24), t); pole(s['cam'].data.dof, 'focus_distance', (g - v).length * (1 - pl(t, 30, 76)) + .06 * pl(t, 30, 76), t); pole(s['cam'].data.dof, 'aperture_fstop', pl(t, 40, 80, 90, 190), t); klyuch(s['cam'], t); telo_v_polyote(s, t)


def snyat_odeyalo(s, kadry):
    """Бреющий полёт над складками."""
    dyhanie(kadry, 225)
    vz = vzgl_odeyalo()
    for t in kadry:
        w = vz(t); s['cam'].matrix_world = muha(smotri(*w), 225 + t, w[1], pl(t, 0, 40, RAZ, .04), ob=.50 * (1 - pl(t, 0, 44))); pole(s['cam'].data, 'lens', pl(t, 0, 44, 18, 16), t); klyuch(s['cam'], t); telo_v_polyote(s, t)
        pole(s['cam'].data.dof, 'focus_distance', pl(t, 0, 44, 1.6, .30), t)


def snyat_uho(s, kadry):
    import lico; konec = vzgl_odeyalo()
    mm = .00093; g = bpy.data.objects['Telo']; W = np.array([v.co for v in g.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]) + np.array(bpy.data.objects['KostiT'].location); P = np.empty(len(W) * 3); g.data.attributes['skan'].data.foreach_get('vector', P); P = P.reshape(-1, 3); zn = -1          # ухо у левой руки, скан смотрит в -Y
    zm = P[np.abs(P).sum(1) > 0][:, 2].max(); m = (np.abs(P).sum(1) > 0) & (P[:, 2] > zm - 3.4); A = P[m] - P[m].mean(0); H = W[m] - W[m].mean(0); u_, _, v_ = np.linalg.svd(A.T @ H); Q = Matrix((v_.T @ np.diag([1, 1, np.linalg.det(v_.T @ u_.T)]) @ u_.T).tolist())          # поворот головы: скан -> комната
    z = P[:, 2] - zm; yu, zu = P[:, 1] + .17 - .20 * (z + 2.70), z + 2.70; k = (np.abs(P).sum(1) > 0) & (P[:, 0] * zn > .6) & (np.hypot(yu / .34, zu / .66) < 1); U = Vector(W[k].mean(0)); s['U'] = U
    M = Matrix.Translation(U) @ Q.to_4x4() @ Matrix.Scale(mm, 4); I = np.array(M.inverted()); el = np.hypot(yu / .34, zu / .66); bl = (np.abs(P).sum(1) > 0) & (P[:, 0] * zn > .6) & (el < 2); nov = np.cumsum(bl) - 1; W1 = W[bl] @ I[:3, :3].T + I[:3, 3]; k1 = .0555 / mm
    lico.uho(M, zn, W1, [[int(nov[i]) for i in p.vertices] for p in g.data.polygons if all(bl[i] for i in p.vertices)], el[bl], np.hypot(P[bl, 1] + .30, z[bl] + 2.72) * k1, np.hypot(P[bl, 1] + .41, z[bl] + 2.72) * k1)
    for o in bpy.data.objects:                                                                                                                  # подушка промята рядом с ухом, чтобы оно было на виду
        if o.type == 'MESH' and o.name.startswith('Podushka'):
            M = np.array(o.matrix_world); V = chelovek.massiv(o.data) @ M[:3, :3].T + M[:3, 3]; r = np.hypot(np.maximum(np.abs(V[:, 0] - U.x - .04) - .03, 0), V[:, 1] - U.y); dno = U.z - .030 + 1.6 * r ** 1.3; h = .035
            V[:, 2] = -np.log(np.exp(-(V[:, 2] - U.z) / h * 3) + np.exp(-(dno - U.z) / h * 3)) * h / 3 + U.z; I = np.linalg.inv(M); o.data.vertices.foreach_set('co', (V @ I[:3, :3].T + I[:3, 3]).astype(np.float32).ravel()); o.data.update()
    for t in kadry:
        v = U + put([(0, (.085, .20, .085)), (55, (.066, .062, .036)), (95, (.050, .006, .022)), (150, (.095, -.085, .075))], t) + drozh(t, .006); c = U + put([(0, (0, -.02, .01)), (95, (-.004, 0, 0)), (150, (-.02, .03, .01))], t)
        v, c, kr = styk(t, 50, po_inercii(konec, 120, t), (v, c, 24 * math.sin(t * .035))); v.z += .075 * math.sin(math.pi * min(1, t / 50)) ** 2; k = pl(t, 82, 150); M = perehod(smotri(v, c, kr), u_glaza(t - 150), k); M.translation.z += .035 * math.sin(math.pi * k); M = muha(M, 345 + t, c, pl(t, 0, 50, .04, .014) * (1 - k), ob=.45 * pl(t, 20, 70) * (1 - k)); s['cam'].matrix_world = M; pole(s['cam'].data, 'lens', pl(t, 0, 40, 16, 18) + 9 * k, t); klyuch(s['cam'], t); telo_v_polyote(s, t); pole(s['cam'].data.dof, 'focus_distance', ((c - v).length - .012) * (1 - k) + FOKUS_GLAZ * k, t)


SEL = Vector((-.345, -.585, .528))          # начало макросцены в комнате: (0, 0, 0) под сидящим комаром
K_MM = Matrix.Translation(SEL) @ Matrix.Scale(.001, 4)          # миллиметры у места посадки -> комната


def KR(M):
    """Взгляд из миллиметров в комнату: без масштаба, иначе камера сожмётся."""
    return Matrix.Translation(K_MM @ M.translation) @ M.to_quaternion().to_matrix().to_4x4()


def na_ruku(s):
    """Кожа и волосы крупного плана на месте посадки. Одни и те же, пока комар летит к руке, сидит и улетает: поэтому стыков нет."""
    s['vys'], s['posadka'], s['loskut'] = makro.posadka(bpy.data.objects['Telo'], bpy.data.objects['VolosyRuk'], K_MM)


def sidya(s, dz=0., tang=0.):
    """(взгляд сидящего комара, где стоят лапы), мм."""
    q = dict(vys=s['vys'], cam=types.SimpleNamespace(matrix_world=None)); N = makro.sel(q, dz, tang); return q['cam'].matrix_world, N


def podlyot(s, t):
    """Подлёт к руке, мм (0-99)."""
    v = put([(0, (12, -26, 78)), (45, (-10, -20, 32)), (80, (2, -12, 11)), (100, (0, 0, .55))], t, True); k = 1 - pl(t, 40, 100)
    return Matrix.Translation(v - Vector((0, 0, .55)) + drozh(t, 2.2 * k)) @ sidya(s, .55)[0] @ Matrix.Rotation(-.42 * k, 4, 'X') @ Matrix.Rotation(.35 * math.sin(t * .055) * k * pl(t, 0, 40), 4, 'Z')


VZG = -math.radians(27)          # к уколу глаз приподнят и смотрит вниз, голова идёт по оси хоботка, поэтому игла уходит в кожу там же, где коснулась


def ukol(s):
    """(подъём глаза, точка укола, ось хоботка), мм."""
    DZ = 1.4
    for _ in range(3): M = sidya(s, DZ, VZG)[0]; E = M @ komar.KONCHIK; DZ += s['vys'](E.x, E.y) - E.z
    return DZ, E, M.to_3x3() @ komar.OSJ


def sidit(s, t, u):
    """Комар на руке (100-478): взгляд, хоботок, лапы в мм; глубина ямки; насколько близко смотрим. u - ukol(s)."""
    DZ, E, OS = u; naklon = -OS.z; dz = .55 + .025 * math.sin(t * .13) * (t < 150) * (1 - pl(t, 130, 150)) - .18 * math.exp(-(t - 100) / 6) * math.sin((t - 100) * .4) * (t < 150)
    ng = pl(t, 102, 146) * (1 - pl(t, 432, 468)); dz = dz * (1 - ng) + DZ * ng; vyh = 1 - pl(t, 430, 444)
    # остриё касается (164), продавливает ямку (166-184), прокалывает рывком (184-188), кожа отпускает, и оно пилит вглубь (194-236)
    davit = .30 * pl(t, 164, 184); vnutri = .34 * pl(t, 184, 188) + (komar.VHOD - .54) * pl(t, 194, 236) + .020 * math.sin(t * .8) * pl(t, 190, 198) * (1 - pl(t, 228, 238))
    ya = davit * (1 - .65 * pl(t, 184, 190)) * naklon * vyh; hod = (davit + vnutri) * vyh - .45 * (pl(t, 104, 135) * (1 - pl(t, 146, 164)) + pl(t, 434, 446) * (1 - pl(t, 448, 470)))
    M, N = sidya(s, dz, VZG * ng); telo = Matrix.Translation(OS * hod) @ M; zum = pl(t, 146, 178) * (1 - .75 * pl(t, 290, 400)) * (1 - pl(t, 428, 446)); pod = pl(t, 432, 468)          # укол крупно, потом отъезд: видно, как наливается кровь и откуда придёт рука
    cam = telo @ Matrix.Rotation(.92 * pod + .012 * math.sin(t * .09) * (1 - ng) - .24 * zum, 4, 'X') @ Matrix.Rotation(-.20 * pod, 4, 'Y')
    return cam, cam @ Matrix.Rotation(-.15 * pod, 4, 'X') if t >= 432 else telo, sidya(s)[1], ya, zum          # выдернул иглу и поднял голову: хоботок остаётся в кадре


def zapas(tri, bv):
    """Просвет между рукой (плечо, локоть, запястье) и одеялом, м. Меньше нуля - рука прошла сквозь ткань. У самого плеча одеяла нет."""
    S, E, W = (np.array(x) for x in tri); T = [(S + (E - S) * k, .048) for k in np.linspace(.45, 1, 8)] + [(E + (W - E) * k, .046 - .014 * k) for k in np.linspace(0, 1, 10)]; m = []
    for p, r in T:
        h = bv.ray_cast(Vector((p[0], p[1], 2)), Vector((0, 0, -1)))[0]
        if h: m.append(p[2] - r - h.z)
    return min(m)


def obhvat(q, bv):
    """22 точки правой кисти, обхватившей тело bv, как на фото автора ролика: четыре пальца рядом и дугой по коже, большой заходит с другой стороны. Сустав гнётся, пока фаланга не ляжет на кожу."""
    f, st, n = hlopok.ramka(q, -1).T; lad = -n if (q[1] - np.array(bv.find_nearest(Vector(q[10]))[0])) @ n > 0 else n; ug = np.zeros((5, 3)); g = np.array(q, float); dl = [[np.linalg.norm(q[3 + 4 * i + j] - q[2 + 4 * i + j]) for j in range(3)] for i in range(5)]
    def prosvet(p): m, nn, _, _ = bv.find_nearest(Vector(p)); return (Vector(p) - m).length * (1 if (Vector(p) - m).dot(nn) > 0 else -1)
    def palec(i, u):          # цепочка пальца: общая ось сгиба, поэтому пальцы параллельны
        v = f + (0, -.02, 0, .02, .045)[i] * st; v = v / np.linalg.norm(v); p = [q[2 + 4 * i]]
        for j in range(3): w = sum(u[:j + 1]); p.append(p[-1] + (v * math.cos(w) + lad * math.sin(w)) * dl[i][j])
        return np.array(p)
    for i in range(1, 5):
        for j in range(3):
            for x in np.arange((.05, .20, .15)[j], (.95, 1.0, .85)[j], .02):
                ug[i][j] = x; p = palec(i, ug[i])
                if min(prosvet(p[j] + (p[j + 1] - p[j]) * h) for h in (.3, .5, .75, 1., 1.1)) < (.0092, .0078, .0068)[j]: break
    for i in range(1, 5): g[2 + 4 * i:6 + 4 * i] = palec(i, ug[i])
    for x in np.arange(.9, -.6, -.03):          # большой: вниз вдоль ближнего бока руки, как можно плотнее к ней
        p = [q[2]]
        for j in range(3): v = lad * (.55, .85, .95)[j] + st * (.75, .60, .50)[j] + f * x * (1, .8, .9)[j]; p.append(p[-1] + v / np.linalg.norm(v) * dl[0][j])
        if min(prosvet(p[j] + (p[j + 1] - p[j]) * h) for j in range(3) for h in (.5, 1.)) > .0095: break
    g[2:6] = p; print('обхват, градусы', np.degrees(ug[1:]).round().tolist(), 'большой', round(float(x), 2)); return g


def snyat_vozduh(s, kadry):
    """Замедленно: человек поднимает укушенную руку над грудью вместе с комаром (-168..-116), вторая ладонь замахивается и падает сверху (-150..-60), комар снимается (-112) и уходит из-под неё, она прижимает руку (-60..-22) рядом с ним. Потом обе руки ложатся, человек спит дальше."""
    dyhanie(kadry, 1794); A0, UD = -175, -60; UP, LK = (-1, -.1, -.35), (-.3, -.2, 1.)          # куда смотрят локти у груди: левый наружу, правый наружу и вверх, над одеялом
    s['krov'].outputs[0].default_value = 1.1; na_ruku(s); uk = ukol(s); a, pokoj, p = chelovek_(); sm = np.array(a.location); W0, W1 = Vector(pokoj['L'][1]), Vector((-.150, -.600, .850)); d0 = (W0 - Vector(pokoj['L'][0])).normalized(); b = a.pose.bones['pr2L']; mir = a.matrix_world.copy(); kosti = {}
    def levaya(w, ot=0., zhiv=0.):
        """Укушенная рука: w 0 лежит, 1 поднята. Возвращает движение предплечья от покоя: на нём сидит комар."""
        R = Quaternion().slerp(d0.rotation_difference(Vector((.55, .72, .42))), w); W = W0.lerp(W1, w) + Vector((-.03, .02, .02)) * math.sin(math.pi * w) - R @ Vector((0, 0, ot)); W = W + Vector(np.zeros(3) + zhiv); q = np.array([W + R @ (Vector(x) - W0) for x in pokoj['L']])
        lk = tuple(Vector((-1, .1, -.25)).lerp(UP, w)); E = chelovek.poza_ruki(a, 'L', q - sm, lk)
        f = Vector(hlopok.ramka(q, 1)[:, 0]); pr_ = (Vector(q[1]) - Vector(E + sm)).normalized(); q = (q - q[1]) @ np.array(Quaternion().slerp(f.rotation_difference(pr_), .9 * w).to_matrix()).T + q[1]          # на весу кисть продолжает предплечье, а не остаётся согнутой, как лежала
        E = chelovek.poza_ruki(a, 'L', q - sm, lk); M = mir @ b.bone.matrix_local @ b.matrix_basis; kosti['L'] = (np.array(a['ple']) + sm, E + sm, q[1]); return M @ kosti.setdefault('pokoj', M.copy()).inverted()
    levaya(0); vverh = levaya(1); n = (vverh.to_3x3() @ Vector((0, 0, 1))).normalized(); mesto = SEL + Vector((0, 0, .02)); cel = vverh @ mesto
    shl = ruka_na(a, sm, cel + n * .016, lambda q: q[10] + (q[11] - q[10]) * -.32, LK, n)
    from mathutils.bvhtree import BVHTree
    def kozha_sejchas():
        bpy.context.view_layer.update(); te = bpy.data.objects['Telo'].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = te.to_mesh(); X = chelovek.massiv(me) @ np.array(te.matrix_world.to_3x3()).T + np.array(te.matrix_world.translation); g = [tuple(f.vertices) for f in me.polygons]; te.to_mesh_clear(); return X, g
    chelovek.poza_ruki(a, 'R', pokoj['R'] - sm, LOKOT); X, gr = kozha_sejchas(); E, W = kosti['L'][1:]; u = (X - E) @ (W - E) / ((W - E) @ (W - E)); ok = (u > -.1) & (u < 1.1) & (np.linalg.norm(X - E - np.outer(u, W - E), axis=1) < .075)
    kozha_ = BVHTree.FromPolygons(X.tolist(), [f for f in gr if ok[f[0]]])
    for _ in range(4):                                                            # опускаем ладонь, пока её кожа не вдавится в руку на 3 мм, и кладём ровно: мизинец и указательный на одной высоте
        up = [np.mean([(Vector(x) - h).dot(n) for x in (shl[b], (shl[b] + shl[b + 1]) / 2, shl[b + 1]) for h in [kozha_.ray_cast(Vector(x) + n * .05, -n)[0]] if h] or [0]) for b in (6, 18)]; os_ = shl[10] - shl[1]; os_ = os_ / np.linalg.norm(os_); pop = shl[6] - shl[18]; ug = math.atan2(up[0] - up[1] - .0015, np.linalg.norm(pop)); ug *= -np.sign(np.cross(os_, pop) @ np.array(n)); shl = (shl - shl[10]) @ chelovek.osv(os_, float(np.clip(ug, -.3, .3))).T + shl[10]; print('указательный и мизинец над рукой, мм', np.round(np.array(up) * 1000, 1))
        chelovek.poza_ruki(a, 'R', shl - sm, LK); X, _g = kozha_sejchas(); ld = X[(np.linalg.norm(X - shl[10], axis=1) < .035) & ~ok]; z = [(Vector(x) - h[0]).dot(n) for x in ld[::3] for h in [kozha_.ray_cast(Vector(x) + n * .05, -n)] if h[0]]; print('ладонь над рукой, мм', round(float(np.percentile(z, 12)) * 1000, 1)); shl = shl - np.array(n) * (float(np.percentile(z, 12)) + .003)
    obh = obhvat(shl, kozha_); chelovek.poza_ruki(a, 'R', obh - sm, LK); X, _g = kozha_sejchas(); glub = []
    for i in range(5):          # проверка по самой коже: насколько каждый палец ушёл в руку
        pv = X[(np.min([np.linalg.norm(X - (obh[b] + (obh[b + 1] - obh[b]) * h), axis=1) for b in range(3 + 4 * i, 5 + 4 * i) for h in (0, .5, 1)], axis=0) < .012) & ~ok]; glub.append(round(1000 * min((Vector(x) - m).dot(nn) for x in pv[::2] for m, nn, _, _ in [kozha_.find_nearest(Vector(x))]), 1))
    ax = (W - E) / np.linalg.norm(W - E); fr = hlopok.ramka(shl, -1); s['obh'] = (np.array(obh), np.array(n)); print('угол пальцев к руке', round(math.degrees(math.acos(abs(fr[:, 0] @ ax)))), 'нормаль к руке', round(math.degrees(math.acos(abs(np.array(n) @ ax)))), 'нормаль кисти', round(math.degrees(math.acos(abs(fr[:, 2] @ ax)))))
    print('пальцы от большого к мизинцу, мм над кожей:', glub); assert min(glub) > -4, 'палец утонул в руке'; zam = shl + np.array([.16, -.02, .17]); mim = cel
    od = bpy.data.objects['Odeyalo']; bv = BVHTree.FromPolygons([od.matrix_world @ v.co for v in od.data.vertices], [tuple(x.vertices) for x in od.data.polygons]); huzhe = {}
    for t in kadry:
        zh = pl(t, UD, UD + 10) * (1 - pl(t, -26, -8)); ot = .010 * zh + .005 * math.exp(-max(0, t - UD) / 9) * math.sin((t - UD) * .45) * (t > UD); w = pl(t, -168, -116) if t < 0 else 1 - pl(t, 2, 78); zhiv = np.array(drozh(t * .5, .016, 20)) * pl(t, -120, -90) * (1 - pl(t, -4, 50)); At = levaya(w, ot, zhiv)          # рука под ударом проседает и пружинит
        k1 = pl(t, -165, -108) if t < UD else 1 - pl(t, 4, 86); k2 = min(1, max(0, (t + 128) / (UD + 128))) ** 2 if t < UD else 1 - pl(t, -22, 30)          # замах и сам удар
        q = hlopok.mezhdu_poz(hlopok.mezhdu_poz(pokoj['R'], zam, k1, -1), shl, k2, -1) + np.array([.05, 0, .09]) * math.sin(math.pi * k1) - np.array(n) * ot + zhiv * k2 + np.array(drozh(t * .5, .02, 60)) * k1 * (1 - k2); q = hlopok.mezhdu_poz(q, (obh - obh[1]) @ (hlopok.ramka(q, -1) @ hlopok.ramka(shl, -1).T).T + q[1], pl(t, UD - 6, UD + 8) * (1 - pl(t, -36, -10)), -1); E = chelovek.poza_ruki(a, 'R', q - sm, tuple(Vector(LOKOT).lerp(LK, k1))); klyuch_kosti(a, t); s['izl'] = max(s.get('izl', 0), a['izlomR'], a['izlomL'])
        for st, tri in (('L', kosti['L']), ('R', (np.array(a['ple']) * [-1, 1, 1] + sm, E + sm, q[1]))):
            if (w if st == 'L' else k1) > .1: huzhe[st] = min(huzhe.get(st, (9, 0)), (round(zapas(tri, bv), 3), t))
        lad = Vector((q[1] + q[10]) / 2); k = pl(t, 14, 70); wz, c, kr = vzgl_vozduh(t - 30, p); vz = pl(t, -112, -40)
        v = put([(-112, mim), (-94, mim + Vector((-.020, .035, .010))), (-78, mim + Vector((-.055, .085, .028))), (UD, mim + Vector((-.085, .135, .070))), (-46, mim + Vector((-.095, .160, .100))), (-10, mim + Vector((-.110, .200, .150))), (22, mim + Vector((-.120, .270, .230)))], t) + drozh(t * .4, .006 * vz)
        if t < -112: v = At @ mesto
        g = lad.lerp(cel, .80 * pl(t, -105, UD) if t < UD else .80 - .60 * pl(t, -22, 30))
        s['posadka'].matrix_world = At @ K_MM; klyuch(s['posadka'], t, True); sv, _, lapy, _, _ = sidit(s, min(478, t + 644), uk); M = perehod(At @ KR(sv), smotri(v.lerp(wz, k), g.lerp(c, k), kr * k), pl(t, -160, -104)); M = muha(M, 1794 + t, g.lerp(c, k), .035 * pl(t, -84, -58) + (RAZ - .035) * pl(t, 6, 70), ob=.5 * pl(t, 10, 80)); s['cam'].matrix_world = M; s['blizko'] = min(s.get('blizko', (9, 0)), (round(min((M.translation - Vector(x)).length for x in q), 3), t) if t > -100 else (9, 0)); klyuch(s['cam'], t); telo_v_polyote(s, t, .4); L_ = s['nogi'].matrix_world.copy(); vz_ = pl(t, -114, -76); L0 = At @ K_MM @ lapy; s['nogi'].matrix_world = perehod(L0, L_, vz_) @ Matrix.Scale(.001, 4); klyuch(s['nogi'], t)          # лапы стоят на руке, на взлёте поджимаются
        pole(s['cam'].data, 'lens', pl(t, A0 + 8, -90, 24, 18), t); pole(s['cam'].data.dof, 'focus_distance', (g - M.translation).length * (1 - k) * pl(t, A0, -120) + .09 * (1 - pl(t, A0, -120)) + (p - M.translation).length * k, t); pole(s['cam'].data.dof, 'aperture_fstop', pl(t, A0 + 5, -100, 190, 90), t)
    print('УДАР: излом запястья до', round(s['izl']), 'градусов; просвет с одеялом', huzhe, 'кисть до глаза', s.get('blizko')); assert min(x for x, _ in huzhe.values()) > .003, 'рука проходит сквозь одеяло'


def snyat_ugol(s, kadry):
    """Полёт в тёмный угол: сеть одна и тонкая, издали её не видно, нить блеснёт только вплотную; рывок (84). Тело с лапами застряло, поворачивается только голова с хоботком (100-165). Паук сидит, делает шаг (180-212), замирает и бросается: разбег (262), прыжок с раскинутыми лапами в лицо (270-277), дальше чёрный экран."""
    import pauk; p0 = chelovek_()[2]; dyhanie(kadry, 1914)
    A = 84; h = .0145; U = Vector((-1.60, -1.36, 2.26)); osj = (Vector((-2, -1.75, 2.42)) - Vector((-.55, -.2, 1.75))).normalized(); bok = osj.cross(Vector((0, 0, 1))).normalized(); vv = bok.cross(osj)
    ploskost = U + osj * h; k = (bok * .94 + vv * .34).normalized(); nrm = -osj; sboku = k.cross(nrm)                  # k - вдоль сети к её середине, nrm - от сети в комнату
    C = ploskost + k * .125
    def stena(a, C=C):
        d = bok * math.cos(a) + vv * math.sin(a); q = []
        for o, m in ((0, komnata.X0 + .004), (1, komnata.Y0 + .004), (2, komnata.H - .004)):
            if (d[o] < 0) == (o < 2) and abs(d[o]) > 1e-4: q.append((m - C[o]) / d[o])
        return min([x for x in q if x > 0] + [.62])
    u = Uzly('Nit'); u.itog(cvet=(.80, .86, 1), sher=.25, blik=1.)
    g = Uzly('Kaplya'); g.itog(cvet=(.85, .9, 1), sher=.05, blik=1.)
    w = pauk.set_(C, bok, vv, stena, u.mat, g.mat, U)
    for o in w: o.cycles.use_deform_motion = False          # смаз самих нитей съел бы всю память видеокарты
    m, K = pauk.sozdat(); MS = .0110
    def L(im, tip, cv, r): x = bpy.data.objects.new(im, bpy.data.lights.new(im, tip)); s['sc'].collection.objects.link(x); x.data.color = cv; (setattr(x.data, 'size', r) if tip == 'AREA' else setattr(x.data, 'shadow_soft_size', r)); return x
    b = L('Blesk', 'SPOT', (.55, .72, 1), .02); b.location = U + nrm * .75 - k * .35 + sboku * .35; b.rotation_euler = (U + k * .05 - b.location).to_track_quat('-Z', 'Y').to_euler(); b.data.spot_size = .9
    gl, gl2, kn, zp = L('Glaza', 'AREA', (.75, .88, 1), .004), L('Glaza2', 'AREA', (1, .62, .35), .0025), L('Kontur', 'AREA', (.42, .60, 1), .03), L('Zapolnenie', 'AREA', (1, .80, .62), .02)
    for x in (gl, gl2): x.data.diffuse_factor = 0
    sn = L('SvetNosa', 'AREA', (.80, .88, 1), .010); kn_ = bpy.data.collections.new('Nos'); sn.light_linking.receiver_collection = kn_          # в тёмном углу хоботок иначе чёрный
    s['krov'].outputs[0].default_value = 1.1          # напился: хоботок остался красным
    for r in (s['telo'], s['nogi']):
        for o in (r, *r.children_recursive): kn_.objects.link(o)
    kr, ks, bez = (bpy.data.collections.new(n) for n in ('Pauch', 'SetSvet', 'BezSeti')); kr.objects.link(m); [c.objects.link(o) for c in (ks, bez) for o in w]
    for x in (gl, gl2, kn, zp): x.light_linking.receiver_collection = x.light_linking.blocker_collection = kr                                       # свет паука не попадает ни на комара, ни на стены
    b.light_linking.receiver_collection = ks          # блик только на нитях: стены от него не светлеют
    for x in bez.collection_objects: x.light_linking.link_state = 'EXCLUDE'
    for n in ('Verh', 'Bok', 'Pravo', 'LunaNebo'): bpy.data.objects[n].light_linking.receiver_collection = bez          # сеть в тени
    osn = Matrix((-sboku, -k * -1, nrm)).transposed()                                                      # оси паука: -Y к комару, Z от сети
    vdol = Matrix((sboku, nrm, -k)).transposed().to_quaternion(); pryamo = smotri(U, U + osj, 8 * math.sin(A * .06)).to_quaternion()
    if pryamo.dot(vdol) < 0: vdol.negate()
    for t in kadry:
        if t <= A: v = put([(0, (-.55, .15, 1.40)), (40, (-1.02, -.60, 1.98)), (A, U)], t) + drozh(t, .02) * (1 - pl(t, A - 12, A)); vz = styk(t + 30, 74, vzgl_vozduh(90 + t, p0), (v, put([(0, (-1.3, -1.0, 2.0)), (A, U + osj)], t), 8 * math.sin(t * .06))); M = muha(smotri(*vz), 1914 + t, vz[1], RAZ * (1 + .8 * pl(t, -28, 8)) * (1 - pl(t, 44, A)), ob=.5 * (1 - pl(t, 20, A - 8)))
        else:
            q = t - A; z = math.exp(-q / 13); bj = (z + .45 * math.sin(q * .06) ** 2 * (1 - pl(t, 146, 176)) + .06) * pl(q, 0, 8)
            v = U + osj * (.008 * math.sin(q * .34) * z) + bok * .0050 * math.sin(q * .27) * bj + vv * .0045 * math.sin(q * .36 + 1) * bj - k * .006 * pl(t, 100, 165)
            gol = pl(t, 100, 165); R = pryamo.slerp(vdol, gol); M = Matrix.Translation(v) @ R.to_matrix().to_4x4() @ Matrix.Rotation(-.13 * gol + .05 * math.sin(q * .31) * bj, 4, 'X') @ Matrix.Rotation(.10 * math.sin(q * .21) * bj, 4, 'Z')
        ud = pl(t, 263, 276); M = M @ Matrix.Rotation(ud * (.06 + .03 * math.sin(t * 2.1)), 4, 'X') @ Matrix.Rotation(ud * .05 * math.sin(t * 1.7), 4, 'Z')          # отшатнулся
        s['cam'].matrix_world = M; klyuch(s['cam'], t); telo_v_polyote(s, t)
        nos = pl(t, A - 14, A + 6); s['telo'].matrix_world = M @ Matrix.Rotation(.11 * nos, 4, 'X') @ v_osyah_glaza(.001, t)[0]; klyuch(s['telo'], t)          # хоботок поднят в кадр
        if t > A: s['nogi'].matrix_world = Matrix.Translation(v) @ pryamo.to_matrix().to_4x4() @ Matrix.Rotation(.05 * math.sin(q * .29) * bj, 4, 'Z') @ v_osyah_glaza(.001, A)[1]; klyuch(s['nogi'], t)          # лапы прилипли и за головой не идут
        sn.matrix_world = M @ Matrix.Translation((-.012, .016, .004)) @ Vector((-.012, .0178, .008)).to_track_quat('Z', 'Y').to_matrix().to_4x4(); klyuch(sn, t); pole(sn.data, 'energy', .014 * nos, t)
        dal = (M.translation - ploskost).length; [pole(o.data, 'bevel_depth', max(pauk.TOL, .00014 * dal), t) for o in w[::2]]
        for o in w[:2]: pole(o.data.shape_keys.key_blocks['progib'], 'value', 0. if t < A - 3 else pl(t, A - 3, A + 3) * (.35 + .65 * math.exp(-(t - A) / 13) * math.cos((t - A) * .34)), t)
        # паук: от середины сети к комару, шаг связан с путём; один шаг, замер, разбег и прыжок в лицо
        beg = min(1, max(0, (t - 261) / 15)); d = .125 - .016 * pl(t, 180, 212) - .085 * beg ** 1.4; pt = (.125 - d) / MS; pr = pl(t, 267, 276)
        X = ploskost + k * d + sboku * .0015 * math.sin(pt * .5) + nrm * (-pauk.POL * MS + .0045 * pr + .0004 * abs(math.sin(pt * 1.6)))
        K.matrix_world = Matrix.Translation(X) @ (osn @ Matrix.Rotation(-.75 * pr, 3, 'X') @ Matrix.Rotation(.03 * math.sin(pt * 1.1), 3, 'Z')).to_4x4() @ Matrix.Scale(MS, 4); klyuch(K, t, True)
        for bo in pauk.shag(K, pt, t, 1., .25 * pl(t, 222, 250) + .9 * pr): bo.keyframe_insert('rotation_quaternion', frame=t)
        lico = X - k * .0132 - nrm * .0039
        for x, mst, e in ((gl, lico - k * .028 + nrm * .016 - sboku * .010, .0022), (gl2, lico - k * .028 + nrm * .006 + sboku * .012, .0010), (kn, X + k * .035 + nrm * .040 - sboku * .02, .30), (zp, lico - k * .030 + sboku * .040 + nrm * .018, .07)):
            x.matrix_world = Matrix.Translation(mst) @ (lico - mst).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); klyuch(x, t); pole(x.data, 'energy', e, t)
        pole(b.data, 'energy', 9 * (1 - pl(dal, .05, .45)), t)
        pole(s['cam'].data.dof, 'focus_distance', max(.03, dal) if t < 100 else max(.012, pl(t, 100, 165, .03, d - .006)), t)
    s['cam'].data.dof.aperture_fstop = 55; s['smaz'] = lambda t: 76 < t < 112 or t > 259; s['sc'].render.motion_blur_shutter = .3


# ---------- на руке ----------
def snyat_ruka(s, kadry):
    """Посадка (0-149), игла (150-269), кровь (270-419), выдернул иглу и поднял голову (430-478). Всё в той же комнате: до этого snyat_posle, дальше snyat_vozduh с кадра -175."""
    na_ruku(s); dyhanie(kadry, 1150); u = ukol(s); E = u[1]; print('укол в', tuple(round(x, 2) for x in E), 'угол', round(math.degrees(math.asin(-u[2].z))), 'кожа под комаром, мм', round(s['vys'](0, 0), 1))
    puls = bpy.data.materials['KozhaMakro'].node_tree.nodes['Puls'].outputs[0]; lo = s['loskut']; P = chelovek.massiv(lo.data); r = np.hypot(P[:, 0] - E.x, P[:, 1] - E.y); P[:, 2] += -np.exp(-(r / .36) ** 2) + .16 * np.exp(-((r - .75) / .25) ** 2); lo.shape_key_add(name='0'); YA = lo.shape_key_add(name='yamka'); YA.data.foreach_set('co', P.astype(np.float32).ravel())
    for t in kadry:
        if t < 100: cam = muha(podlyot(s, t), 1150 + t, (0, 0, 0), 20 * (1 - pl(t, 0, 66)), 1000.); vp = 1 - pl(t, 8, 70); T0, L0 = v_osyah_glaza(1., t + 80); telo = cam @ perehod(Matrix(), T0, vp); lapy = cam @ perehod(Matrix(), L0, vp) @ Matrix.Translation((0, -.55 * pl(t, 70, 100), 0)); ya = zum = 0.          # первые кадры тело и лапы как в полёте
        else: cam, telo, lapy, ya, zum = sidit(s, t, u)
        s['cam'].matrix_world = KR(cam); s['telo'].matrix_world = K_MM @ telo; s['nogi'].matrix_world = K_MM @ lapy
        for o in (s['cam'], s['telo'], s['nogi']): klyuch(o, t)
        pole(YA, 'value', ya, t); pole(s['krov'].outputs[0], 'default_value', 1.1 * pl(t, 262, 350), t); pole(puls, 'default_value', (math.sin(t * .21) ** 6) * pl(t, 150, 190), t)
        pole(s['cam'].data, 'lens', 24 + 12 * zum, t); pole(s['cam'].data.dof, 'aperture_fstop', 190 + 160 * zum, t)          # к уколу наезжает
        pole(s['cam'].data.dof, 'focus_distance', .001 * (pl(t, 432, 465, 3.8, 90) if t >= 432 else 4.6 - .8 * pl(t, 180, 240) if t > 146 else pl(t, 100, 146, 6.2, 4.6) if t > 100 else pl(t, 50, 100, 60, 6.2)), t)
    s['smaz'] = lambda t: t < 108 or t > 428          # смаз считается долго, пока комар сидит, он не нужен


def vzgl_glaz(t):
    """Глаз, мм: место, цель, крен. С 78-го кадра отлетает."""
    return put([(0, (8, -70, 9)), (45, (3.5, -58, 3.5)), (76, (2.4, -54, 2.2)), (84, (2.6, -57, 2.6)), (94, (4, -72, 5)), (130, (10, -190, 20))], t) + Vector(TROPA[495 + t] * (5, 4, 5)) + Vector((14 * OBLET[495 + t], 0, 0)), Vector((1.0, -8, .8)), 6 * math.sin(t * .04)


def u_glaza(t):
    """Тот же взгляд в комнате, у правого глаза спящего (голова в покое). Модель глаза левая, правый - её отражение, поэтому крен с обратным знаком."""
    v, c, kr = vzgl_glaz(t); return smotri(OKO @ v, OKO @ c, -kr, OKO.col[2].xyz.normalized())


FOKUS_GLAZ = .043          # от глаза комара до радужки, м


def snyat_glaz(s, kadry):
    dyhanie(kadry, 495)
    for t in kadry:
        x = .07 * pl(t, 18, 24) * (1 - pl(t, 26, 32)) + pl(t, 42, 52) - pl(t, 77, 83) + .8 * pl(t, 88, 96)        # дрогнул, открылся, увидел, моргнул
        v = vzgl_glaz(t)[0]; vz = v.length * (1 - pl(t, 60, 65)); glaza(s, t, x, OKO @ (v + Vector((.42 * vz + .6 * math.sin(t * .9), 0, -.16 * vz))), 3.7 - 1.9 * pl(t, 64, 80))          # взгляд прыгает на камеру
        s['cam'].matrix_world = u_glaza(t); klyuch(s['cam'], t); telo_v_polyote(s, t); pole(s['cam'].data, 'lens', 27, t); pole(s['cam'].data.dof, 'focus_distance', (v.length - 14.5) * .001 * pl(t, 0, 20) + FOKUS_GLAZ * (1 - pl(t, 0, 20)), t)


SBOR = dict(hlop=(lambda: otkryt_komnatu(True), snyat_hlop), temno=(lambda: otkryt_komnatu(False), snyat_temno), posle=(lambda: otkryt_komnatu(False), snyat_posle), vkl=(lambda: otkryt_komnatu(False), snyat_vkl), odeyalo=(lambda: otkryt_komnatu(False), snyat_odeyalo), uho=(lambda: otkryt_komnatu(False), snyat_uho), glaz=(lambda: otkryt_komnatu(False), snyat_glaz),
            ruka=(lambda: otkryt_komnatu(False), snyat_ruka), vozduh=(lambda: otkryt_komnatu(False), snyat_vozduh), ugol=(lambda: otkryt_komnatu(False), snyat_ugol))

if __name__ == '__main__':
    import time
    a = sys.argv[sys.argv.index('--') + 1:]; imya, papka = a[0], os.path.abspath(a[1]); pr = int(a[2]) if len(a) > 2 else 100; n0, n1 = SCENY[imya]
    f0, f1, sh = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (0, n1 - n0 - 1, 1); os.makedirs(papka, exist_ok=True)
    nado = [f for f in range(f0, f1 + 1, sh) if not os.path.exists(f'{papka}/{n0 + f:05d}.jpg')]
    if not nado: print(imya, 'уже снята'); sys.exit()
    s = SBOR[imya][0](); t0 = time.time(); SBOR[imya][1](s, sorted({g for f in nado for g in (f - 1, f, f + 1) if min(f0, 0) <= g < n1 - n0})); print(imya, 'ключи', round(time.time() - t0), 'с', flush=True)
    komnata.dvizhok(1080, 1920, 40 if pr > 50 else 32); r = s['sc'].render; r.resolution_percentage = pr; r.fps = 30; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96
    for f in nado:
        t0 = time.time(); s['sc'].frame_set(f); r.use_motion_blur = s['smaz'](f) if 'smaz' in s else r.use_motion_blur; vrem = f'{papka}/_{imya}.jpg'; r.filepath = vrem; bpy.ops.render.render(write_still=True); os.replace(vrem, f'{papka}/{n0 + f:05d}.jpg'); print(imya, f, round(time.time() - t0, 1), 'с', flush=True)
