"""Снимает ночную комнату по кругу глазом комара, сидящего на руке: фон и свет для крупных планов. Пишет Модели/fon_ruka.exr. Менялась комната или окно - снять заново."""
import bpy, bmesh, os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kadry, komnata
from mathutils import Vector
s = kadry.otkryt_komnatu(False); sc = s['sc']; r = sc.render
for o in (s['telo'], s['nogi']):
    for x in (*o.children_recursive, o): bpy.data.objects.remove(x)
for n in ('Telo', 'VolosyRuk'):          # своя левая рука в крупном плане отдельная, в фоне её быть не должно
    x = bpy.data.objects[n]; im = {g.index for g in x.vertex_groups if g.name[-1] == 'L' and g.name[:-1] not in ('kl', 'p0')}; bm = bmesh.new(); bm.from_mesh(x.data); d = bm.verts.layers.deform.active
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if sum(w for g, w in q[d].items() if g in im) >= .5], context='VERTS'); bm.to_mesh(x.data); bm.free()
komnata.dvizhok(6144, 3072, 96)
cam = s['cam']; c = cam.data; c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.dof.use_dof = False; cam.location = kadry.GOLOVA.translation; cam.rotation_euler = (math.pi / 2, 0, 0); c.clip_start = .01
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.use_motion_blur = False
r.filepath = sys.argv[-1] if sys.argv[-1].endswith('.exr') else kadry.MODELI + '/fon_ruka.exr'; t = time.time(); bpy.ops.render.render(write_still=True); print('фон', round(time.time() - t), 'с')
