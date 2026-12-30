"""Снимает комнату по кругу из точки руки: фон и свет для крупных планов. Пишет Модели/fon_noch.exr и fon_den.exr."""
import bpy, os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import komnata
MODELI = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Модели'))
for imya in ('noch', 'den'):
    bpy.ops.wm.open_mainfile(filepath=f'{MODELI}/komnata_{imya}.blend')
    sc = bpy.context.scene; r = sc.render
    for o in list(bpy.data.objects):
        if o.name.startswith('Chandelier'): bpy.data.objects.remove(o)
    komnata.dvizhok(3072, 1536, 192)
    cam = bpy.data.objects.new('P', bpy.data.cameras.new('P')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'PANO'; cam.data.panorama_type = 'EQUIRECTANGULAR'; cam.location = (.12, -.42, .95); cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.clip_start = .01
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'
    r.filepath = f'{MODELI}/fon_{imya}.exr'; t = time.time(); bpy.ops.render.render(write_still=True); print('фон', imya, round(time.time() - t), 'с')
