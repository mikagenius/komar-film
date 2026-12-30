"""Глаз во весь кадр: веки и моргание с готовой модели лица (lico.py), яблоко с радужкой под прозрачной роговицей, ресницы, бровь.
Миллиметры, центр яблока в нуле, смотрит в -Y, верх +Z."""
import bpy, math
import numpy as np
from uzly import Uzly
import volos, lico, kozha
from lico import pl

R, RR, QR = 15.0, 6.1, 7.0                                              # яблоко, радужка, край роговицы
CENTR = np.array([30.94, -81.46, 36.14])
SH = (0., .25, .5, .75, 1.)


def vypukl(q): return 1.55 * np.clip(1 - (q / QR) ** 2, 0, 1) ** 1.4          # насколько роговица выступает над шаром


def mezhdu(A, Z, x):
    """Веко едет по дуге вокруг яблока, а не напрямик сквозь него."""
    ra, rz = np.linalg.norm(A, axis=1), np.linalg.norm(Z, axis=1); a, z = A / ra[:, None], Z / rz[:, None]
    x = -.09 if x == 0 else x                                              # закрытое веко смыкается плотно
    w = np.arccos(np.clip((a * z).sum(1), -1, 1)); s = np.sin(w); m = w > 1e-4; sm = np.where(m, s, 1)
    d = np.where(m, np.sin((1 - x) * w) / sm, 1 - x)[:, None] * a + np.where(m, np.sin(x * w) / sm, x)[:, None] * z; d /= np.linalg.norm(d, axis=1, keepdims=True); r = ra * (1 - x) + rz * x
    q = np.where(d[:, 1] < 0, R * np.hypot(d[:, 0], d[:, 2]), 99); b = vypukl(q); r = r + b * np.clip((21 - r) / 3, 0, 1); nad = (r > R - 3) & (d[:, 1] < -.2)
    return d * np.where(nad, np.maximum(r, R + b + .06), r)[:, None]


def sozdat():
    """Возвращает (веки и ресницы с ключами o1..o4, яблоко, узел зрачка)."""
    V, F = lico.chitat('generic_neutral_mesh'); Z = lico.chitat('eyeBlink_L')[0] - CENTR; O = V + .28 * (lico.chitat('eyeWide_L')[0] - V) - CENTR; ob = []
    ryadom = [f for f in F[lico.LICO] if np.linalg.norm(O[f].mean(0)) < 45]
    # корни ресниц: у каждой из шести полос модели ряд точек, ближний к яблоку
    P = O[lico.VRESN].reshape(6, 114, 3); PZ = Z[lico.VRESN].reshape(6, 114, 3); ryady = {0: [], 1: []}
    for p, pz in zip(P, PZ):
        i = np.argsort(np.linalg.norm(p, axis=1))[:19]; i = i[np.argsort(p[i, 0])]; ryady[0 if p[i, 2].mean() > 0 else 1].append((p[i], pz[i]))
    def klyuchi(o, A, B, dop=None):
        o.shape_key_add(name='0'); ob.append(o); o.visible_shadow = not o.name.startswith('Resn')
        for n, x in enumerate(SH[1:]): o.shape_key_add(name=f'o{n + 1}').data.foreach_set('co', (mezhdu(B, A, x) if dop is None else dop(x)).astype(np.float32).ravel())
    (A, B), Fg = lico.gladko([O, Z], ryadom); kor = np.concatenate([p for r in ryady.values() for p, _ in r]); d = np.full(len(A), 99.); bl = np.linalg.norm(A, axis=1) < 32
    d[bl] = np.sqrt(((A[bl, None] - kor[None]) ** 2).sum(2).min(1)); vnutri = np.linalg.norm(A, axis=1) < R + 1.6
    ko = lico.obj('Veki', mezhdu(B, A, 0.), Fg, kozha.kozha_golovy(True), krasn=np.clip(.45 * pl(d, 7, 0) + .75 * pl(np.linalg.norm(A, axis=1), R + 3.2, R + .8) * bl, 0, 1), mokro=np.where(vnutri & bl, .9, .25 * pl(d, 2.2, .3))); klyuchi(ko, A, B); ko['shel'] = np.mean([a for _, a in ryady[0]], 0).ravel().tolist()
    ss = Uzly('Slizistaya'); r = ss.n('TexCoord').outputs['Object']; ss.itog(cvet=ss.mix((.58, .25, .21), (.66, .36, .30), ss.noise(r, .6, 4)), sher=.16, sss=.3, radius=(1, .3, .2), sssm=.8, blik=.5, norm=ss.bugor(ss.noise(r, 1.4, 4), .10))
    (A, B), Fg = lico.gladko([O, Z], F[lico.GLAZNICA]); klyuchi(lico.obj('Glaznica', mezhdu(B, A, 0.), Fg, ss.mat), A, B)
    vl = Uzly('Vlaga'); mx = vl.n('MixShader', {0: vl.m('MULTIPLY', vl.n('Fresnel', {'IOR': 1.38}).outputs[0], vl.m('SUBTRACT', 1, vl.n('NewGeometry').outputs['Backfacing']))}); vl.t.links.new(vl.n('BsdfTransparent').outputs[0], mx.inputs[1]); vl.t.links.new(vl.n('BsdfAnisotropic', {'Roughness': .03}).outputs[0], mx.inputs[2]); vl.t.links.new(mx.outputs[0], vl.vyhod.inputs[0]); vl.mat.surface_render_method = 'BLENDED'
    (A, B), Fg = lico.gladko([O, Z], F[lico.SLEZA]); sl = lico.obj('Sleza', mezhdu(B, A, 0.), Fg, vl.mat); sl.visible_shadow = False; klyuchi(sl, A, B)
    # ресницы: пучками по две-три, корень и наклон едут вместе с веком
    ur = Uzly('Resnicy'); ur.itog(cvet=(.016, .010, .007), sher=.38)
    for verh, (m, dl, tol) in ((0, (250, 6.0, .042)), (1, (110, 3.0, .028))):
        g = np.random.default_rng(3 + verh); p = np.mean([a for a, _ in ryady[verh]], 0); pz = np.mean([a for _, a in ryady[verh]], 0); s = np.clip(np.repeat(g.uniform(.05, .97, m // 2 + 1), 2)[:m] + g.normal(0, .006, m), .03, .98) * 18
        T = np.stack([np.interp(s, np.arange(19), p[:, k]) for k in range(3)], 1); TZ = np.stack([np.interp(s, np.arange(19), pz[:, k]) for k in range(3)], 1); T[:, 2] += g.normal(0, .16, m); f = (s / 18 - .45) * 1.1; zn = 1 if verh == 0 else -1
        N = np.stack([f, -np.ones(m), np.full(m, -.10 * zn)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); na = np.stack([f * .8, np.zeros(m), np.full(m, zn * 1.)], 1)
        dlin = dl * (.62 + .38 * np.sin(np.clip(s / 18 * .8 + .22, 0, 1) * math.pi)); v = volos.volosy(f'Resn{verh}', T, N, na, dlin, tol, ur.mat, .90, .14, .78, 10, 9)
        C = np.empty(len(v.data.vertices) * 3); v.data.vertices.foreach_get('co', C); C = C.reshape(-1, 3); k = len(C) // m; sm = C - np.repeat(T, k, 0)
        def poza(x):
            W = mezhdu(TZ, T, x); a = T / np.linalg.norm(T, axis=1, keepdims=True); b = W / np.linalg.norm(W, axis=1, keepdims=True); o = np.cross(a, b); si = np.linalg.norm(o, axis=1); co = (a * b).sum(1); o /= np.maximum(si, 1e-9)[:, None]
            o, si, co = np.repeat(o, k, 0), np.repeat(si, k)[:, None], np.repeat(co, k)[:, None]; return np.repeat(W, k, 0) + sm * co + np.cross(o, sm) * si + o * (o * sm).sum(1, keepdims=True) * (1 - co)
        v.data.vertices.foreach_set('co', poza(0.).astype(np.float32).ravel()); klyuchi(v, None, None, poza)
    # яблоко: белок, чуть вогнутая радужка, зрачок
    u = Uzly('Yabloko'); p = u.n('TexCoord').outputs['Object']; s = u.n('SeparateXYZ', {0: p}); X, ZZ = s.outputs[0], s.outputs[2]
    rad = u.m('SQRT', u.m('ADD', u.m('POWER', X, 2), u.m('POWER', ZZ, 2))); zr = u.n('Value'); zr.name = 'Zrachok'; zr.outputs[0].default_value = 2.6
    otz = u.m('DIVIDE', u.m('SUBTRACT', rad, zr.outputs[0]), u.m('SUBTRACT', RR, zr.outputs[0]))                                # 0 у зрачка, 1 у края: волокна тянутся вместе со зрачком
    def luch(chast, vdol, sdv): i = u.m('MAXIMUM', rad, .01); return u.n('CombineXYZ', {0: u.m('MULTIPLY', u.m('DIVIDE', X, i), chast), 1: u.m('MULTIPLY', u.m('DIVIDE', ZZ, i), chast), 2: u.m('ADD', u.m('MULTIPLY', otz, vdol), sdv)}).outputs[0]
    vol = u.noise(luch(9, 1.3, 0), 1.6, 7, .9, gr=.62); ton = u.noise(luch(30, 1.0, 5), 1.3, 4, .5); yam = u.plavno(u.vor(luch(4.2, 2.6, 2), 1.5), .05, .34)
    ir = u.mix((.045, .075, .095), (.27, .38, .42), u.plavno(vol, .34, .68)); ir = u.mix(ir, (.52, .58, .56), u.m('MULTIPLY', u.plavno(ton, .54, .72), .45)); ir = u.mix(u.mix(ir, (.30, .32, .36), 1, 'MULTIPLY'), ir, u.plavno(yam, 0, 1, .35, 1))
    ir = u.mix(ir, u.mix((.30, .17, .06), (.46, .30, .13), ton), u.m('MULTIPLY', u.plavno(u.m('ADD', otz, u.m('MULTIPLY', vol, .35)), .52, .22), .80)); ir = u.mix(ir, u.mix(ir, (.16, .19, .24), 1, 'MULTIPLY'), u.plavno(otz, .74, 1.0)); ir = u.mix((.002, .002, .002), ir, u.plavno(otz, -.02, .035))
    so = u.m('ABSOLUTE', u.m('SUBTRACT', u.noise(u.vm('MULTIPLY', p, (.10, .30, .42)), 1.15, 5, .45), .5)); be = u.mix((.60, .53, .49), (.66, .60, .56), u.noise(p, .25, 3)); be = u.mix(be, (.60, .20, .15), u.m('MULTIPLY', u.plavno(so, .022, .001), u.plavno(rad, 7.2, 11.5, .10, .60))); be = u.mix(be, (.66, .42, .36), u.plavno(rad, 9.5, 14.5, 0, .55))
    c = u.mix(ir, be, u.plavno(u.m('ADD', rad, u.m('MULTIPLY', u.noise(p, .9, 3), .35)), 5.85, 6.95))
    u.itog(cvet=c, sher=.42, norm=u.bugor(u.m('MULTIPLY', u.m('ADD', vol, u.m('MULTIPLY', yam, .4)), u.m('MULTIPLY', u.plavno(rad, 6.0, 5.2), u.plavno(otz, .0, .12))), .45), sss=.06, radius=(1, .5, .3), sssm=.6, lak=u.plavno(rad, QR + .1, QR + 1.2), laksher=.03, blik=u.m('MULTIPLY', u.plavno(otz, .0, .10), .10))
    def shar(imya, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=160, radius=R, rotation=(math.pi / 2, 0, 0)); e = bpy.context.object; bpy.ops.object.transform_apply(rotation=True); bpy.ops.object.shade_smooth(); e.name = imya; e.data.materials.append(mat); return e
    e = shar('Yabloko', u.mat); ro = shar('Rogovica', vl.mat); ro.visible_shadow = False
    for v in e.data.vertices:
        q = math.hypot(v.co.x, v.co.z)
        if v.co.y < 0 and q < 6.6: t = float(pl(np.array(q), 6.6, 5.9)); v.co.y = v.co.y * (1 - t) + t * -(13.35 + .35 * (1 - q / 6.6))
    import bmesh
    b = bmesh.new(); b.from_mesh(ro.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.y > 0 or math.hypot(v.co.x, v.co.z) > QR + 1.1], context='VERTS')
    for v in b.verts: q = math.hypot(v.co.x, v.co.z); v.co.y -= float(vypukl(np.array(q))) + .03
    b.to_mesh(ro.data); b.free(); ro.parent = e
    return ob, e, zr


def otkryt(ob, x):
    for o in ob:
        for n in range(1, 5): o.data.shape_keys.key_blocks[f'o{n}'].value = max(0, 1 - abs(x * 4 - n))


def v_komnate(g, zn):
    """Глаз на голове спящего g (Telo): веки модели ложатся точно на кожу скана и открываются, под ними яблоко. zn: 1 левый глаз, -1 правый. Кость головы уже в позе.
    Возвращает (веки и ресницы, яблоко, узел зрачка, матрица глаза в осях сетки g: миллиметры, яблоко в нуле)."""
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree
    ob, e, zr = sozdat(); ko = ob[0]; m = g.data; n = len(m.vertices); chit = lambda im: (lambda q: (m.attributes[im].data.foreach_get('vector', q), q.reshape(-1, 3))[1])(np.empty(n * 3)); S, W, rest = chit('skan'), np.array([v.co for v in m.vertices]), chit('rest')
    ry = np.abs(S).sum(1) > 0
    if zn > 0: S = (S - [-.2627, -.0056, -.015]) @ np.array([[math.cos(.0156), -math.sin(.0156), 0], [math.sin(.0156), math.cos(.0156), 0], [0, 0, 1]]) * [-1, 1, 1]; S[~ry] = 0          # левую половину скана (она повёрнута) отражаем на правую: дальше оба глаза правые
    H = np.linalg.lstsq(np.c_[S[ry], np.ones(ry.sum())], W[ry], rcond=None)[0].T; mm = np.linalg.norm(H[:, 0]) / 55.5; R_ = lico.RAZREZ[::-1]          # H: скан -> сетка тела
    m.calc_loop_triangles(); T = np.array([t.vertices for t in m.loop_triangles]); L = np.array([t.loops for t in m.loop_triangles]); ok = ry[T].all(1); T, L = T[ok], L[ok]; uv = np.empty(len(m.loops) * 2); m.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); b = BVHTree.FromPolygons(S.tolist(), T.tolist())
    chto = lambda o: [k.data for k in o.data.shape_keys.key_blocks]; vz = lambda d: (lambda q: (d.foreach_get('co', q), q.reshape(-1, 3))[1])(np.empty(len(d) * 3))
    X = vz(chto(ko)[0]); shel = np.array(ko['shel']).reshape(-1, 3); Fv = [tuple(p.vertices) for p in ko.data.polygons]; per = BVHTree.FromPolygons(X.tolist(), Fv)          # закрытое веко модели
    k = (X[:, 0] - shel[0, 0]) / (shel[-1, 0] - shel[0, 0]); kk = np.clip(k, -.25, 1.25); ks = (shel[:, 0] - shel[0, 0]) / (shel[-1, 0] - shel[0, 0]); kr = (R_[:, 0] - R_[0, 0]) / (R_[-1, 0] - R_[0, 0]); zi, zs = np.poly1d(np.polyfit(ks, shel[:, 2], 2)), np.poly1d(np.polyfit(kr, R_[:, 2], 2))
    x = R_[0, 0] + k * (R_[-1, 0] - R_[0, 0]); z = zs(kk) + (X[:, 2] - zi(kk)) / 55.5; nt = np.empty(n * 3); m.vertices.foreach_get('normal', nt); nt = nt.reshape(-1, 3); Nr, Pp, U, Re, gl = np.empty((len(X), 3)), np.empty((len(X), 3)), np.empty((len(X), 2)), np.empty((len(X), 3)), np.empty(len(X))
    for i, (p, q) in enumerate(zip(x, z)):
        y = [h for dx, dz in ((0, 0), (0, .02), (0, -.02), (.02, 0), (-.02, 0)) for h in [b.ray_cast((p + dx, -9, q + dz), (0, 1, 0))] if h[0]]; h = min(y, key=lambda h: h[0].y); h = y[0] if y[0][0].y < h[0].y + .12 else h; t = T[h[2]]; w = np.linalg.lstsq(np.vstack([S[t].T, np.ones(3)]), np.append(h[0], 1), rcond=None)[0]; Pp[i] = h[0]; U[i] = w @ uv[L[h[2]]]; Re[i] = w @ rest[t]; Nr[i] = w @ nt[t]
        f = per.ray_cast((X[i, 0], -90, X[i, 2]), (0, 1, 0))[0]; gl[i] = max(0, X[i, 1] - f.y) if f else 0
    otr = np.array([-1, 1, 1.]); Xz = X * otr; r = np.linalg.norm(X[:, [0, 2]], axis=1); bl = (r < 13) & (gl < .05) & (X[:, 1] < 0)
    c = np.median((Pp - Xz / 55.5)[bl], 0); De = Pp - Xz / 55.5 - c; rr = np.linalg.norm((Pp - c)[:, [0, 2]], axis=1) * 55.5; De[:, 1] += (gl - .15 * pl(rr, 11, 16) + .55 * pl(rr, 19.5, 27)) / 55.5;          # край куска ныряет под кожу головы
    print('глаз', zn, 'центр', c.round(3), 'мм на единицу', round(mm * 1000, 3), 'щель модели', round(shel[-1, 0] - shel[0, 0], 1), 'скана', round(abs(R_[-1, 0] - R_[0, 0]) * 55.5, 1), 'поправка у щели, мм', (np.abs(De[bl]).mean(0) * 55.5).round(2))
    from mathutils.kdtree import KDTree
    kd = KDTree(len(X)); [kd.insert(p, i) for i, p in enumerate(X)]; kd.balance(); ug = lambda q: np.c_[q, np.ones(len(q))] @ H.T
    kraya = 1 - pl(np.linalg.norm(X, axis=1), 17, 21) * (X[:, 1] < 0)
    for o in ob:
        D = chto(o); A0 = vz(D[0]); i = np.arange(len(A0)) if o is ko else np.array([kd.find(p)[1] for p in A0]); kv = dict(Resn0=250, Resn1=110).get(o.name.split('.')[0]); i = np.repeat(i.reshape(kv, -1)[:, 0], len(i) // kv) if kv else i          # волос едет целиком за своим корнем
        hod = 1 - pl(rr[i], 11, 17)
        for j, d in enumerate(D): x_ = SH[j]; Q = (A0 + (vz(d) - A0) * hod[:, None]) * otr / 55.5 + c + De[i] * (1 - .8 * x_ * kraya[i])[:, None]; d.foreach_set('co', ug(Q).astype(np.float32).ravel())
        o.data.vertices.foreach_set('co', (lambda q: (D[0].foreach_get('co', q), q)[1])(np.empty(len(A0) * 3, np.float32)))
        if np.linalg.det(H[:, :3] * otr) < 0: o.data.flip_normals()
        o.parent = g.parent; o.vertex_groups.new(name='golova').add(range(len(A0)), 1, 'REPLACE'); o.modifiers.new('Kosti', 'ARMATURE').object = g.parent
    ko.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', Re.astype(np.float32).ravel())
    lv = np.empty(len(ko.data.loops), np.int32); ko.data.loops.foreach_get('vertex_index', lv); ko.data.uv_layers.new(name='UVMap').data.foreach_set('uv', U[lv].astype(np.float32).ravel())
    Nr /= np.linalg.norm(Nr, axis=1, keepdims=True); Nr[rr < 17] = 0; ko.data.normals_split_custom_set_from_vertices(Nr.tolist())          # тон у края как у кожи головы, хотя сам край утоплен
    import bmesh
    for o, il in ((ko, rr > 26), (g, ry & (S[:, 1] < -1.2) & (np.linalg.norm((S - c)[:, [0, 2]], axis=1) * 55.5 < 18.5))):          # лишнее у века, дыра под ним в голове
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(il)[0]], context='VERTS'); bm.to_mesh(o.data); bm.free()
    for mt in {s.material for o in (*ob[1:], e, *e.children) for s in o.material_slots}:          # материалы глаза в миллиметрах
        for y in mt.node_tree.nodes:
            if y.type == 'BUMP': y.inputs['Distance'].default_value *= mm
            elif y.type == 'BSDF_PRINCIPLED': y.inputs['Subsurface Scale'].default_value *= mm
    A = H[:, :3] @ np.diag(otr) / 55.5; return ob, e, zr, Matrix([[*A[i], (H[:, :3] @ c + H[:, 3])[i]] for i in range(3)] + [[0, 0, 0, 1]])
