"""Качает мебель, ткани и ночное небо с Poly Haven (CC0). python -X utf8 -I skachat.py"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

MODELI = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'Модели', 'komnata'))
MEBEL = '''GothicBed_01 GothicCommode_01 GothicCabinet_01 ClassicNightstand_01 gallinera_chair ArmChair_01 throw_pillows_01
ornate_mirror_01 hanging_picture_frame_01 hanging_picture_frame_02 fancy_picture_frame_01 mantel_clock_01 alarm_clock_01
decorative_book_set_01 book_encyclopedia_set_01 ceramic_vase_02 antique_ceramic_vase_01 potted_plant_01 potted_plant_04
brass_candleholders round_spectacles vintage_oil_lamp Chandelier_01 vintage_grandfather_clock_01'''.split()
TKANI = '''floral_jacquard quatrefoil_jacquard_fabric velour_velvet rough_linen crepe_satin waffle_pique_cotton cotton_jersey
herringbone_parquet dirty_carpet white_plaster_rough_01 painted_plaster_wall fabric_pattern_05 fabric_pattern_07 wood_floor_worn red_brick_03'''.split()
NEBO = ['rogland_moonlit_night']
KARTY = ('Diffuse', 'nor_gl', 'Rough', 'Displacement')

def vzyat(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-client'}), timeout=120).read()

def polozhit(url, kuda, razmer):
    if os.path.exists(kuda) and os.path.getsize(kuda) == razmer:
        return 0
    os.makedirs(os.path.dirname(kuda), exist_ok=True)
    d = vzyat(url)
    assert len(d) == razmer, (url, len(d), razmer)
    open(kuda, 'wb').write(d)
    return razmer

def spisok():
    for m in MEBEL:
        f = json.loads(vzyat('https://api.polyhaven.com/files/' + m))
        if 'gltf' not in f:
            print('нет на сайте:', m)
            continue
        f = f['gltf']['2k' if m in ('GothicBed_01', 'gallinera_chair') else '1k']['gltf']
        yield f['url'], f'{MODELI}/{m}/{m}.gltf', f['size']
        for p, x in f['include'].items():
            assert '..' not in p
            yield x['url'], f'{MODELI}/{m}/{p}', x['size']
    for t in TKANI:
        f = json.loads(vzyat('https://api.polyhaven.com/files/' + t))
        for k in KARTY:
            if k in f:
                x = f[k]['2k']['jpg']
                yield x['url'], f'{MODELI}/tkani/{t}_{k}.jpg', x['size']
    for n in NEBO:
        x = json.loads(vzyat('https://api.polyhaven.com/files/' + n))['hdri']['2k']['hdr']
        yield x['url'], f'{MODELI}/nebo/{n}.hdr', x['size']

if __name__ == '__main__':
    vse = list(spisok())
    print('файлов', len(vse), 'МБ', round(sum(x[2] for x in vse) / 1e6))
    with ThreadPoolExecutor(8) as p:
        print('скачано МБ', round(sum(p.map(lambda x: polozhit(*x), vse)) / 1e6))
