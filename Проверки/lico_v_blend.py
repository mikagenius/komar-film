# меняет в готовых файлах кожу лица и волосы головы, остальное не трогает: blender -b -P lico_v_blend.py
import sys, bpy; sys.path.insert(0, r'C:/Users/forpr/Downloads/Obsidian - 6 vaults 2026-12-26/pov-3d-shorts/Код/komar')
import kozha, komnata; from hlopok import MODELI
for f in ('chelovek', 'komnata_noch', 'komnata_den'):
    p = f'{MODELI}/{f}.blend'; bpy.ops.wm.open_mainfile(filepath=p); t = bpy.data.objects.get('Telo') or next(o for o in bpy.data.objects if o.type == 'MESH' and any(s.material.name.startswith('KozhaLica') for s in o.material_slots if s.material))
    st = [s for s in t.material_slots if s.material.name.startswith('KozhaLica')]; x = st[0].material; n = kozha.kozha_golovy()
    for s in st: s.material = n
    bpy.data.materials.remove(x)
    for im in ('Strizhka', 'Brovi', 'Shchetina', 'Resnicy'):
        o = bpy.data.objects.get(im)
        if o: print(f, im, len(o.data.vertices), [m.name for m in o.modifiers], o.matrix_world.translation, o.parent, [c.name for c in o.users_collection]); bpy.data.objects.remove(o)
    import bmesh
    for im in ('VolosyGrudi', 'VolosyRuk'):
        o = bpy.data.objects[im]; P = kozha.np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', P); na_lice = kozha.np.repeat(P.reshape(-1, 21, 3)[:, 0, 1] < -1.04, 21); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kozha.np.nonzero(na_lice)[0]], context='VERTS'); bm.to_mesh(o.data); bm.free(); print(im, 'убрано с лица', na_lice.sum() // 21, 'из', len(na_lice) // 21)
    komnata.volosy(t); bpy.context.view_layer.update()
    for im in ('Strizhka', 'Brovi'): o = bpy.data.objects[im]; print('  новые', im, len(o.data.vertices), o.matrix_world.translation, [c.name for c in o.users_collection])
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
