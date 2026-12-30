"""Готовая модель лица ICT FaceKit (MIT): гладкая сетка, кожа крупным планом, ухо с волосами. Кожа - фото скана головы. Миллиметры, смотрит в -Y, верх +Z."""
import bpy, os
import numpy as np
from uzly import Uzly
from kozha import skladki, foto_lica, relef_lica
import volos
PAPKA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Модели', 'lico'))
LICO, GOLOVA, GLAZNICA, SLEZA, RESN = slice(0, 9230), slice(9230, 11144), slice(13226, 13630), slice(24692, 24855), slice(25304, 25844)          # грани по описанию модели
VRESN = slice(25351, 26035)


def chitat(f):
    V = []; F = []
    for l in open(f'{PAPKA}/{f}.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
    V = np.array(V) * 10; return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), F


def gladko(formy, F, ur=2):
    """Сглаживает грани F сразу для нескольких положений точек. Возвращает (список точек, грани)."""
    nado = np.unique([i for f in F for i in f]); nov = np.full(len(formy[0]), -1); nov[nado] = np.arange(len(nado)); F = [[int(nov[i]) for i in f] for f in F]; r = []
    for V in formy:
        me = bpy.data.meshes.new('t'); me.from_pydata(V[nado].tolist(), [], F); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o)
        m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = ur; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        P = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', P); r.append(P.reshape(-1, 3)); gr = [list(p.vertices) for p in e.polygons]; bpy.data.objects.remove(o)
    return r, gr


def obj(imya, V, F, mat, **atr):
    me = bpy.data.meshes.new(imya); me.from_pydata(V.tolist(), [], F); me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new(imya, me); bpy.context.scene.collection.objects.link(o)
    for k, x in atr.items():
        x = np.asarray(x, np.float32)
        if x.ndim == 2: me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', x.ravel())
        else: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', x)
    return o


def kozha(imya, mm):
    """Кожа у глаза: фото и рельеф скана по атрибуту foto (foto_mesto), края век красные и влажные. mm - сколько единиц сцены в миллиметре; krasn, mokro - атрибуты 0..1."""
    u = Uzly(imya); r = u.atr('rest', 'Vector'); uv = u.atr('foto', 'Vector'); kr = u.atr('krasn'); mo = u.atr('mokro')
    c = u.mix(foto_lica(u, uv), (.58, .19, .15), u.m('MULTIPLY', kr, .55)); n = u.bugor(skladki(u, r), .045 * mm, relef_lica(u, uv, .55 * mm))
    return u.itog(cvet=c, sher=u.m('SUBTRACT', u.m('ADD', .42, u.m('MULTIPLY', u.noise(r, 1.6, 4), .22)), u.m('MULTIPLY', mo, .33)), norm=n, sss=.65, radius=(1, .30, .15), sssm=1.7 * mm, blik=.42)


# разрез закрытого правого глаза на скане головы, от виска к носу: сняты лучом с кадра; левый - зеркально
RAZREZ = np.array([(-.985, -1.709, 1.600), (-.931, -1.784, 1.598), (-.852, -1.878, 1.600), (-.769, -1.867, 1.592), (-.693, -1.884, 1.599), (-.610, -1.885, 1.624), (-.526, -1.865, 1.659), (-.436, -1.855, 1.714)])


def foto_mesto(B, F, shel, brov):
    """Где на фото скана лежит каждая точка модели с закрытым глазом: разрез shel (от носа к виску) совмещён с разрезом правого глаза скана, высота brov (мм) - с его бровью."""
    from mathutils.bvhtree import BVHTree
    bylo = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=PAPKA + '/../golova/LeePerrySmith.glb'); nov = set(bpy.data.objects) - bylo; me = next(o for o in nov if o.type == 'MESH').data; me.calc_loop_triangles()
    P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); T = np.array([t.vertices for t in me.loop_triangles]); Lp = np.array([t.loops for t in me.loop_triangles]); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); uv[:, 1] = 1 - uv[:, 1]
    b = BVHTree.FromPolygons(P.tolist(), T.tolist()); R = RAZREZ[::-1]; x0, x1 = shel[0, 0], shel[-1, 0]; k = (B[:, 0] - x0) / (x1 - x0); kk = np.clip(k, -.25, 1.25)
    ks = (shel[:, 0] - x0) / (x1 - x0); kr = (R[:, 0] - R[0, 0]) / (R[-1, 0] - R[0, 0]); zi, zs = np.poly1d(np.polyfit(ks, shel[:, 2], 2)), np.poly1d(np.polyfit(kr, R[:, 2], 2))
    dz = B[:, 2] - zi(kk); x = R[0, 0] + k * (R[-1, 0] - R[0, 0]); z = zs(kk) + dz * np.where(dz > 0, .43 / (brov - zi(.5)), 1 / 55.5); r = np.empty((len(B), 2))
    for i, (p, q) in enumerate(zip(x, z)):
        h = b.ray_cast((p, -9, q), (0, 1, 0)); h = h if h[0] else b.find_nearest((p, -1.5, q)); f = P[T[h[2]]]; w = np.linalg.lstsq(np.vstack([f.T, np.ones(3)]), np.append(h[0], 1), rcond=None)[0]; r[i] = w @ uv[Lp[h[2]]]
    for o in nov: bpy.data.objects.remove(o)
    F = np.array(F); a, c = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]).T; n = np.bincount(np.r_[a, c], minlength=len(B))[:, None]
    for _ in range(25): r = .5 * r + .5 * np.stack([np.bincount(np.r_[a, c], np.r_[r[c, i], r[a, i]], len(B)) for i in (0, 1)], 1) / np.maximum(n, 1)          # складки скана не рвут рисунок
    return np.c_[r, np.zeros(len(B))]


def pl(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def uho(matrica, zn, P, F, el, pr, koz):
    """Волосы в ухе скана (сторона zn): пучок из слухового прохода, козелок, край раковины и пушок вокруг. Точки P в мм; el - доля до края раковины, pr и koz - расстояния до прохода и козелка."""
    sk = obj('UhoSetka', P, F, None, rest=P); sk.hide_render = True; Pu, Fu = volos.setka(sk); y, z = P[:, 1], P[:, 2]
    t = Uzly('VolosUha'); t.itog(cvet=(.020, .012, .008), sher=.42, blik=.4); s = Uzly('Pushok'); s.itog(cvet=(.30, .19, .11), sher=.45, blik=.35)
    proh = np.exp(-(pr / 4.5) ** 2) * pl(koz, 1, 3.5); kozl = np.exp(-((koz - 3) / 1.6) ** 2) * np.exp(-(pr / 5) ** 2); kaya = pl(el, .70, .92) * pl(el, 1.10, 1.0) * (.35 + .65 * pl(y, -6, 10)); push = np.maximum(pl(el, 1.12, .95), .45 * pl(el, 1.9, 1.2))
    T = lambda k, a: np.tile((a[0] * zn, a[1], a[2]), (k, 1)); n = []
    for imya, w, kol, dl, tol, mat, pod, raz, izg, zv, na in (('UProhod', proh, 460, 12.0, .036, t.mat, .85, .75, .70, 11, (.4, .9, .35)), ('UKozelok', kozl, 160, 7.0, .034, t.mat, .65, .45, .7, 8, (.3, .9, .1)),
                                                              ('UKraj', kaya, 1300, 6.0, .031, t.mat, .55, .6, .7, 7, (.3, .5, .6)), ('UPushok', push, 12000, 2.8, .012, s.mat, .45, .45, .6, 5, (0, .7, -.4))):
        Tt, N, _ = volos.posev(Pu, Fu, w, kol, 7); n.append(volos.volosy(imya, Tt, N, T(kol, na), dl, tol, mat, pod, raz, izg, zv, 7))
    for o in n: o.matrix_world = matrica
