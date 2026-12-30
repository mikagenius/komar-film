"""Собирает ролик из кадров: стыки, надписи, счётчики. Звук добавляет zvuk.py.
python sborka.py <папка кадров> <файл.mp4> [ширина=1080] [шаг=1]"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# порядок ролика: имя, с какого кадра съёмки, по какой. None - чёрный экран. Номера съёмки - в kadry.SCENY
MONTAZH = [('okno', 2400, 2625), ('odeyalo', 510, 630), ('uho', 2000, 2150), ('glaz', 780, 864), ('vkl', 2200, 2268), ('hlop', 3000, 3423), ('posle', 1900, 1980),
           ('ruka', 900, 1369), ('vozduh', 3525, 3790), ('ugol', 1560, 1868), ('cher3', None, 30)]
NACH, SYOMKA = {}, []          # с какого кадра ролика начинается сцена; кадр ролика -> кадр съёмки
for imya, p, q in MONTAZH: NACH[imya] = len(SYOMKA); SYOMKA += [None] * q if p is None else range(p, q)
STYKI, SMAZ = [NACH[s] for s in ('glaz', 'vkl', 'ruka', 'vozduh')], 9          # соседние сцены сняты одним взглядом и ещё 9 кадров идут вместе: одна перетекает в другую
NACH['hlop'] += 70; NACH['okno'] += 75; NACH['vozduh'] += 175; NACH['ugol'] += 30; ZAG = NACH['okno'] - 65          # нулевые кадры: до них лампа только что зажглась, полёт с улицы, удар по руке; ZAG - название
VSEGO = len(SYOMKA)
NADPISI = [(NACH[s] + a, NACH[s] + b, t) for s, a, b, t in (
    ('okno', -65, -8, 'ONE MINUTE AS A MOSQUITO'), ('okno', 76, 146, 'He breathes. Follow it.'), ('odeyalo', 10, 108, 'Closer. Now you feel his heat.'),
    ('uho', 10, 75, 'One rule. Never fly past the ear.'), ('uho', 92, 140, 'That was the ear.'), ('glaz', 50, 80, "Don't move."), ('vkl', 14, 62, 'He heard you.'), ('hlop', 66, 136, 'He wants you dead.'), ('hlop', 162, 206, 'Missed.'),
    ('hlop', 262, 340, 'He thinks he got you.'), ('posle', 4, 58, 'And you need his blood.'), ('ruka', 30, 130, 'Land softly.'), ('ruka', 185, 260, 'Six needles. One finds the blood.'), ('ruka', 285, 410, 'Drink. More.'),
    ('vozduh', -138, -84, "No. That's a hand."), ('vozduh', -40, 26, 'He hit himself. You won.'), ('ugol', 102, 154, "Why aren't you moving?"), ('ugol', 196, 256, "Now you're dinner."))]


def schetchik(n):
    a, b, r = NACH['okno'] + 70, NACH['uho'], NACH['ruka']
    if a <= n < b: return f'DISTANCE  {4.0 - 3.4 * min(1, (n - a) / (b - a - 15)):.1f} m'
    if r + 270 <= n < r + 430: return f'WEIGHT  ×{1 + min(1, max(0, n - r - 280) / 130):.1f}'


def linza(im, k=.030):
    """Лёгкая бочка настоящего объектива: сетка 18 на 32, края чуть стянуты. По углам кадр не пустеет."""
    w, h = im.size; r2 = lambda x, y: ((x / w - .5) ** 2 + (y / w - h / w / 2) ** 2) / (.25 + (h / w) ** 2 / 4)
    def otk(x, y): m = (1 + k * r2(x, y)) / (1 + k); return (w / 2 + (x - w / 2) * m, h / 2 + (y - h / 2) * m)
    X, Y = [round(w * i / 18) for i in range(19)], [round(h * i / 32) for i in range(33)]
    return im.transform(im.size, Image.MESH, [((a, c, b, d), sum((otk(*p) for p in ((a, c), (a, d), (b, d), (b, c))), ())) for a, b in zip(X, X[1:]) for c, d in zip(Y, Y[1:])], Image.BICUBIC)


ZERNO = np.random.default_rng(1).normal(0, 2.6, (2048, 2048, 1)).astype(np.float32)


def zerno(im, n):
    """Зерно плёнки, в тенях сильнее: каждый кадр другой кусок одной плитки."""
    a = np.asarray(im, np.float32); w, h = im.size; r = np.random.default_rng(n); z = np.roll(ZERNO, tuple(r.integers(0, 2048, 2)), (0, 1))[:h, :w]
    return Image.fromarray(np.clip(a + z * (1.15 - a.mean(2, keepdims=True) / 340), 0, 255).astype(np.uint8))


def snimok(papka, k, w, sh):
    """Кадр съёмки k с диска."""
    h = w * 16 // 9; p = next((p for i in range(sh) if os.path.exists(p := f'{papka}/{k - i:05d}.jpg')), None)          # в черновике снят не каждый кадр: держим прошлый
    if not p: raise SystemExit(f'нет кадра съёмки {k}')
    im = Image.open(p).convert('RGB'); return im if im.size == (w, h) else im.resize((w, h), Image.LANCZOS)


def kadr(papka, n, w, sh=1):
    h = w * 16 // 9; cher = SYOMKA[n] is None
    if cher: im = Image.new('RGB', (w, h))
    else:
        c = next((c for c in STYKI if c <= n < c + SMAZ), None); im = snimok(papka, SYOMKA[n], w, sh)
        if c: r = (n - c + 1) / (SMAZ + 1); im = Image.blend(snimok(papka, SYOMKA[c - 1] + 1 + n - c, w, sh), im, r * r * (3 - 2 * r))
    if not cher: im = zerno(linza(im), n)
    d = ImageDraw.Draw(im, 'RGBA'); k = w / 1080
    def napis(t, y, raz, a, f):
        s = ImageFont.truetype(f'C:/Windows/Fonts/{f}.ttf', round(raz * k)); x = w / 2
        ten = Image.new('L', (w, round(120 * k))); ImageDraw.Draw(ten).text((x, 60 * k), t, font=s, fill=255, anchor='mm', stroke_width=round(3 * k)); im.paste((0, 0, 0), (0, round(h * y - 60 * k)), ten.filter(ImageFilter.GaussianBlur(7 * k)).point(lambda v: int(v * .75 * a))); d.text((x, h * y), t, font=s, fill=(255, 255, 255, int(255 * a)), anchor='mm')
    for a, b, t in NADPISI:
        if a <= n <= b: napis(t, .50 if a == ZAG else .82 if NACH['ruka'] + 180 < a < NACH['ruka'] + 420 else .70, 64 if a == ZAG else 46, min(1, (n - a + 1) / 6, (b - n + 1) / 6), 'segoeuil' if a != ZAG else 'segoeui')
    c = schetchik(n)
    if c: napis(c, .13, 40, .85, 'segoeui')
    return im


if __name__ == '__main__':
    assert all(a < b and b < c for (a, b, _), (c, _, _) in zip(NADPISI, NADPISI[1:])), 'надписи налезают друг на друга'
    papka, out = sys.argv[1:3]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 1080; sh = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{w * 16 // 9}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for n in range(VSEGO): f.stdin.write(kadr(papka, n, w, sh).tobytes())
    f.stdin.close(); sys.exit(f.wait())
