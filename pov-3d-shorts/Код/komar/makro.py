"""Место на руке спящего, куда садится комар: плотная кожа и мелкие волосы поверх руки в самой комнате. Считаем в миллиметрах, матрица K переводит в комнату."""
import bpy, bmesh, os, sys, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
TUT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TUT)
from uzly import Uzly
import volos, komar


def kozha_makro():
    """Кожа под комаром: клетки, борозды, поры. Координата rest в миллиметрах."""
    u = Uzly('KozhaMakro'); r = u.atr('rest', 'Vector'); kl = u.atr('kletka'); bor = u.atr('borozda')
    c = u.mix((.57, .305, .215), (.66, .385, .285), kl)
    c = u.mix(c, (.60, .27, .20), u.m('MULTIPLY', u.plavno(u.noise(r, .22, 4), .42, .75), .55))          # кровь под кожей
    c = u.mix(c, (.42, .32, .36), u.m('MULTIPLY', u.atr('vena'), .30))
    pu = u.n('Value'); pu.name = 'Puls'; pu.outputs[0].default_value = 0
    c = u.mix(c, (.62, .10, .08), u.m('MULTIPLY', u.m('MULTIPLY', u.atr('vena'), pu.outputs[0]), .22))
    c = u.mix(c, u.mix(c, (.55, .34, .30), 1, 'MULTIPLY'), u.m('MULTIPLY', bor, .6))
    c = u.mix(c, u.mix(c, (1.12, 1.08, 1.04), 1, 'MULTIPLY'), u.noise(r, 7, 5))
    h = u.m('ADD', u.m('MULTIPLY', u.noise(r, 16, 5, .4), .7), u.m('MULTIPLY', u.vor(r, 22, 'DISTANCE_TO_EDGE'), .5))
    return u.itog(cvet=c, sher=u.m('ADD', .50, u.m('MULTIPLY', u.noise(r, 9, 3), .18)), norm=u.bugor(h, .020), alfa=u.plavno(u.m('ADD', u.atr('kraj'), u.m('MULTIPLY', u.m('SUBTRACT', u.noise(r, .5, 4), .5), .8)), .15, .75), sss=.45, radius=(1, .42, .26), sssm=.9, blik=.22)


def loskut(o, K, centr, shir=58., dlin=130., shag=.115):
    """Плотный кусок кожи с настоящим рельефом поверх предплечья. Возвращает (объект, bvh гладкой руки)."""
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); W = K.inverted() @ o.matrix_world
    bvh = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear()
    # гладкая высота по крупной сетке, потом интерполяция
    gx = np.arange(-shir / 2, shir / 2 + 2, 2.); gy = np.arange(-dlin / 2, dlin / 2 + 2, 2.)
    Z = np.array([[(bvh.ray_cast(Vector((centr[0] + x, centr[1] + y, 400)), Vector((0, 0, -1)))[0] or Vector((0, 0, np.nan))).z for x in gx] for y in gy])
    pol = np.nanmin(Z); Z = np.where(np.isnan(Z), pol, Z)
    for _ in range(3): Zp = np.pad(Z, 1, 'edge'); Z = (Zp[1:-1, 1:-1] * 4 + Zp[:-2, 1:-1] + Zp[2:, 1:-1] + Zp[1:-1, :-2] + Zp[1:-1, 2:]) / 8
    x = np.arange(-shir / 2, shir / 2, shag); y = np.arange(-dlin / 2, dlin / 2, shag); nx, ny = len(x), len(y)
    ix = (x - gx[0]) / 2; iy = (y - gy[0]) / 2; x0 = ix.astype(int); y0 = iy.astype(int); fx = ix - x0; fy = (iy - y0)[:, None]
    zz = (Z[y0][:, x0] * (1 - fx) + Z[y0][:, x0 + 1] * fx) * (1 - fy) + (Z[y0 + 1][:, x0] * (1 - fx) + Z[y0 + 1][:, x0 + 1] * fx) * fy
    X, Y = np.meshgrid(x, y)
    # клетки: вороной с шагом 0,75 мм, вытянут поперёк руки, плюс мелкий
    def vor(X, Y, h, sx, zer):
        r = np.random.default_rng(zer); N = 512; J = r.random((N, N, 2)); T = r.random((N, N))
        a, b = X / (h * sx), Y / h; ia, ib = np.floor(a).astype(int), np.floor(b).astype(int)
        d1 = np.full(X.shape, 9.); d2 = d1.copy(); c = np.zeros(X.shape)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                p, q = (ia + i) % N, (ib + j) % N; d = np.hypot(a - ia - i - J[p, q, 0], b - ib - j - J[p, q, 1])
                m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); c = np.where(m, T[p, q], c); d1 = np.where(m, d, d1)
        return d2 - d1, c
    wx = X + .35 * np.sin(Y * 1.3 + 2 * np.sin(X * .6)) + .2 * np.sin(Y * 3.1); wy = Y + .35 * np.sin(X * 1.1 + 1.5 * np.sin(Y * .7)) + .2 * np.sin(X * 2.7)
    k1, t1 = vor(wx, wy, .62, 1.3, 1); k2, t2 = vor(wx, wy, .27, 1.1, 2)
    b1, b2 = np.exp(-(k1 / .10) ** 2), np.exp(-(k2 / .13) ** 2)
    rel = .024 * (1 - np.exp(-(k1 / .28) ** 2)) - .020 * b1 + .010 * (1 - np.exp(-(k2 / .3) ** 2)) + .010 * (t1 - .5) + .05 * np.sin(X * .9 + Y * .4) * np.sin(Y * .7)
    kraj = np.minimum(np.minimum(X + shir / 2, shir / 2 - X), np.minimum(Y + dlin / 2, dlin / 2 - Y)); f = np.clip(kraj / 6, 0, 1)
    zz = zz + (rel + .12) * f - .5 * (1 - f)
    V = np.stack([X + centr[0], Y + centr[1], zz], 2).reshape(-1, 3)
    i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel(); F = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
    m = bpy.data.meshes.new('Loskut'); m.vertices.add(len(V)); m.vertices.foreach_set('co', V.astype(np.float32).ravel())
    m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); m.update(calc_edges=True); m.shade_smooth()
    vena = np.exp(-((X - 1.2 - 2.2 * np.sin(Y * .11) - 1.1 * np.sin(Y * .29)) / 1.1) ** 2)
    for n, A in dict(kletka=t1 * .7 + t2 * .3, borozda=np.maximum(b1, b2 * .4), vena=vena, kraj=np.clip(np.minimum(np.minimum(X + shir / 2, shir / 2 - X) / 15, np.minimum(Y + dlin / 2, dlin / 2 - Y) / 34), 0, 1)).items(): m.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', A.astype(np.float32).ravel())
    m.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel())
    m.materials.append(kozha_makro()); l = bpy.data.objects.new('Loskut', m); bpy.context.scene.collection.objects.link(l)
    tk = lambda px, py: float(zz[int(np.clip((py - centr[1] + dlin / 2) / shag, 0, ny - 1)), int(np.clip((px - centr[0] + shir / 2) / shag, 0, nx - 1))])
    return l, tk


def ubrat_dlinnye(v, K, centr, r0, r1, glaz):
    """Рядом с комаром длинные волосы уступают место коротким: редеют от r1 к r0, и ни один не лезет в глаз. Остальные так и едут за костями."""
    e = v.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); n = 21; P = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', P); e.to_mesh_clear(); M = np.array(K.inverted() @ v.matrix_world); P = (P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).reshape(-1, n, 3); d = np.linalg.norm(P[:, 0, :2] - np.array(centr), axis=1)
    ost = np.random.default_rng(1).random(len(P)) < np.clip((d - r0) / (r1 - r0), 0, 1); ost &= ~((np.abs(P[:, :, 0]) < 3) & (np.abs(P[:, :, 1]) < 4.5)).any(1); ost &= ~((np.abs(P[:, :, 0]) < 40) & (P[:, :, 1] > -2) & (P[:, :, 1] < 32) & (P[:, :, 2] > glaz + .1 * np.abs(P[:, :, 1]))).any(1)
    bm = bmesh.new(); bm.from_mesh(v.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(np.repeat(~ost, n))[0]], context='VERTS'); bm.to_mesh(v.data); bm.free()


def pushok(l):
    """Волосы руки: редкие тёмные и светлый пушок, лежат к кисти и вбок. Ровно по всей коже."""
    P, F = volos.setka(l); F = F[::3]
    # один волос на клетку разбросанной сетки: ни кучек, ни лысин
    def rovno(shag, zer):
        r = np.random.default_rng(zer); lo, hi = P.min(0), P.max(0); C = P[F].mean(1); N = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True)
        kl = ((C[:, :2] - lo[:2]) / shag).astype(int); kod = kl[:, 0] * 10000 + kl[:, 1]; por = r.permutation(len(C)); _, i = np.unique(kod[por], return_index=True); i = por[i]
        return C[i], N[i], r
    for n, sh, dl, tol, cv, pod in (('Temnye', 1.45, 2.9, .021, (.035, .020, .013), .24), ('Pushok', .80, 1.6, .010, (.62, .50, .38), .22)):
        T, N, r = rovno(sh, 11 if n == 'Temnye' else 12); u = Uzly(n); u.itog(cvet=cv, sher=.38, blik=.5)
        d = np.hypot(T[:, 0], T[:, 1] - 4); dl = dl * np.interp(d, [6, 24], [1, 2.1]); ost = (np.hypot(T[:, 0] + .9, T[:, 1] + .9) > 2.1) & (np.hypot(T[:, 0], T[:, 1] - 2.6) > .38) & (r.random(len(T)) < np.interp(d, [16, 34], [1, .0 if n == 'Temnye' else .6])); T, N, dl = T[ost], N[ost], dl[ost]
        N0 = N * .4 + np.array([0, 0, .6]); N0 /= np.linalg.norm(N0, axis=1, keepdims=True)
        na = np.stack([.75 + .5 * np.sin(T[:, 1] * .13), .7 + .3 * np.cos(T[:, 0] * .2), np.zeros(len(T))], 1)
        volos.volosy(n, T, N0, na, dl, tol, u.mat, pod, .38, .62, 7, 5)


def utopit(telo, K, centr, shir=58., dlin=130., gl=.9):
    """Рука под куском кожи опущена на gl мм, иначе её вены вылезают сквозь него. У прозрачного края не тронута."""
    V = telo.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices; M = np.array(K.inverted() @ telo.matrix_world); P = np.empty(len(V) * 3); V.foreach_get('co', P); P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; N = np.empty(len(V) * 3); V.foreach_get('normal', N); N = N.reshape(-1, 3) @ M[:3, :3].T
    dx, dy = np.abs(P[:, 0] - centr[0]), np.abs(P[:, 1] - centr[1]); g = np.clip((np.minimum((shir / 2 - dx) / 15, (dlin / 2 - dy) / 34) - .55) / .3, 0, 1) * (N[:, 2] > 0) * (np.abs(P[:, 2]) < 40)
    N0 = np.empty(len(V) * 3); telo.data.vertices.foreach_get('normal', N0); sd = N0.reshape(-1, 3) * (g * gl * .001)[:, None]
    d = telo.data.vertices; q = np.empty(len(V) * 3); d.foreach_get('co', q); d.foreach_set('co', (q.reshape(-1, 3) - sd).astype(np.float32).ravel())


def posadka(telo, volosy, K):
    """Собирает место посадки. Возвращает (высота кожи по точке в мм, пустышка, за которой всё едет, кусок кожи)."""
    p = bpy.data.objects.new('Posadka', None); bpy.context.scene.collection.objects.link(p); bylo = set(bpy.data.objects); l, vys = loskut(telo, K, (0, 12)); pushok(l); ubrat_dlinnye(volosy, K, (0, 4), 9, 28, vys(0, .6) + komar.VYS); utopit(telo, K, (0, 12))
    for o in set(bpy.data.objects) - bylo:
        o.parent = p
        for n in o.active_material.node_tree.nodes:          # глубина рельефа и просвета задана в миллиметрах
            if n.type == 'BUMP': n.inputs['Distance'].default_value *= .001
            elif n.type == 'BSDF_PRINCIPLED': n.inputs['Subsurface Scale'].default_value *= .001
    p.matrix_world = K; return vys, p, l


def sel(s, dz=0., tang=0., dx=0.):
    """Камера сидящего комара: глаз над кожей на VYS; dz опускает голову, tang поднимает взгляд (рад)."""
    # опора - средний уровень кожи под комаром, а не отдельная бороздка
    ur = lambda y: sum(s['vys'](x, y + d) for x in (-.6, 0, .6) for d in (-.6, -.3, 0, .3, .6)) / 15
    a, b = ur(.6), ur(6.6); n = math.atan2(b - a, 6.)
    M = Matrix.Translation((dx, 0, a - math.tan(n) * .6)) @ Matrix.Rotation(n, 4, 'X')
    s['cam'].matrix_world = M @ Matrix.Translation((0, 0, komar.VYS + dz)) @ Matrix.Rotation(math.pi / 2 - komar.NAKLON + tang, 4, 'X')
    return M @ Matrix.Translation((0, 0, komar.VYS)) @ Matrix.Rotation(math.pi / 2 - komar.NAKLON, 4, 'X')      # где стоят лапы
