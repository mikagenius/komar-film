"""Звук ролика из настоящих записей BigSoundBank (Joseph Sardin, CC0): писк крыльев, хлопки, дыхание спящего, часы в комнате, сердце.
python zvuk.py <ролик.mp4> <ролик со звуком.mp4>   картинка копируется без пережатия"""
import glob, os, subprocess, sys, wave
import numpy as np
from sborka import NACH, VSEGO
TUT = os.path.dirname(os.path.abspath(__file__)); SR = 48000; FPS = 30; N = VSEGO * SR // FPS
bus = np.zeros((N, 2)); T = np.arange(N) / SR * FPS                                   # T - номер кадра для каждого отсчёта


def zap(n, a=0., d=None):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', glob.glob(f'{TUT}/zvuki/{n:04d}-*')[0], '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.float32).astype(float)[int(a * SR):]; return x[:int(d * SR)] if d else x


def skor(x, k): i = np.arange(0, len(x) - 1, k); return np.interp(i, np.arange(len(x)), x)          # k > 1 быстрее и выше
def srez(x, lo=0, hi=1e9): F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(F * np.clip(f / max(lo, 1), 0, 1) ** 2 * np.where(f > hi, np.exp(-(f - hi) / (hi * .3)), 1), len(x))
def norm(x, g=1.): return x / np.abs(x).max() * g
def kr(*t): a = np.array(t, float); return np.interp(T, a[:, 0], a[:, 1])                            # ломаная по кадрам


def na(kadr, x, g, pan=0., fin=.003, fout=.05):
    x = norm(x, g); a, b = int(fin * SR), int(fout * SR); x[:a] *= np.linspace(0, 1, a); x[-b:] *= np.linspace(1, 0, b); i = int(kadr / FPS * SR); m = min(len(x), N - i)
    bus[i:i + m] += x[:m, None] * np.array([min(1, 1 - pan), min(1, 1 + pan)])


def dolgo(x, dlin, sh=.25):
    """Кусок записи по кругу с плавным стыком."""
    c = int(sh * SR); w = np.linspace(0, 1, c); k = x.copy(); k[:c] = x[:c] * np.sqrt(w) + x[-c:] * np.sqrt(1 - w); k = k[:-c]; return np.tile(k, dlin // len(k) + 2)


# ---- крылья: шмель, ускоренный вдвое, это и есть высота комара. В замедленных местах (хлопки, удар по руке) писк тоже замедлен вчетверо: низкий, слышен каждый взмах. Громче на рывках, молчат, когда комар сидит
def po(*k): return kr(*sorted((NACH[s] + f, g) for s, f, g in k))                                       # точки ломаной: сцена, её кадр, значение


ton = po(('okno', 0, 1.9), ('okno', 150, 2.0), ('uho', 0, 2.0), ('uho', 95, 2.12), ('glaz', 0, 1.95), ('hlop', -8, 1.95), ('hlop', 14, .55), ('hlop', 38, .50), ('hlop', 48, .66), ('hlop', 95, .52), ('hlop', 131, .50), ('hlop', 142, .68), ('hlop', 165, .56), ('hlop', 190, .56), ('hlop', 225, 1.95),
         ('posle', 0, 1.95), ('ruka', 0, 1.9), ('ruka', 85, 2.05), ('ruka', 100, 1.8), ('ruka', 110, .4), ('vozduh', -128, .34), ('vozduh', -100, .52), ('vozduh', -62, .60), ('vozduh', -20, .50), ('vozduh', 10, .60), ('vozduh', 48, 1.9), ('ugol', 0, 2.05), ('ugol', 80, 2.1), ('ugol', 84, 2.7), ('ugol', 100, 1.7), ('ugol', 145, 1.9), ('ugol', 277, 1.9))
ton *= 1 + .026 * np.sin(T * .31) + .020 * np.sin(T * .117 + 1); med = np.clip((1.3 - ton) / .7, 0, 1)          # med: 1 там, где замедленно
gr = po(('okno', -75, .05), ('okno', -60, .20), ('okno', 0, .20), ('okno', 34, .26), ('okno', 60, .15), ('okno', 145, .13), ('uho', 0, .15), ('uho', 70, .30), ('uho', 98, .42), ('uho', 130, .22), ('uho', 146, .16), ('glaz', 12, .04), ('glaz', 80, .04), ('vkl', 10, .20), ('vkl', 64, .12), ('hlop', -50, .12), ('hlop', 1, .20), ('hlop', 38, .22), ('hlop', 46, .36), ('hlop', 60, .24), ('hlop', 110, .22),
        ('hlop', 131, .30), ('hlop', 141, .42), ('hlop', 200, .22), ('hlop', 355, .16), ('posle', 0, .13), ('ruka', 3, .18), ('ruka', 85, .22), ('ruka', 99, .12), ('ruka', 102, 0), ('vozduh', -129, 0), ('vozduh', -119, .30), ('vozduh', -66, .40), ('vozduh', -20, .32), ('vozduh', 20, .22), ('vozduh', 60, .14), ('ugol', 0, .20), ('ugol', 80, .22), ('ugol', 84, .5), ('ugol', 94, .10), ('ugol', 100, 0), ('cher3', 29, 0))
G = NACH['ugol']
for a, b, g in ((102, 122, .36), (132, 146, .28), (162, 172, .22), (196, 204, .16), (225, 232, .15), (262, 277, .50)): gr = np.maximum(gr, np.interp(T, [G + a - 2, G + a, G + b, G + b + 3 * (b < 277) + .1], [0, g, g * .7, 0]))          # бьётся в сети всё слабее, потом бросок
for f in NACH['hlop'] + 52, NACH['hlop'] + 142, NACH['vozduh'] - 60: gr = gr * np.interp(T - f, [-3, 0, 5, 20], [1, .12, .12, 1])          # на хлопке писк проваливается: слышно сам удар
k0 = np.cumsum(ton); w = dolgo(srez(zap(1000, 1.5, 5.), 180), int(k0[-1]) + 10); kryl = norm(np.interp(k0, np.arange(len(w)), w)) * gr * (1 + .5 * med) * (1 - .7 * med * (.5 + .5 * np.sin(T / FPS * 2 * np.pi * 13)))          # 13 взмахов в секунду
bus += kryl[:, None] * np.stack([1 - .25 * np.sin(T * .045), 1 + .25 * np.sin(T * .045)], 1)

# ---- спящий: чем ближе комар, тем громче. Проснулся - не слышно
dy = zap(2195, 0.); dy = np.resize(dolgo(srez(dy, 60), N, 1.), N); hr = np.resize(dolgo(srez(zap(170), 50), N, 1.), N)
bus += (norm(dy) * po(('okno', 0, 0), ('okno', 30, .04), ('okno', 145, .10), ('odeyalo', 5, .12), ('odeyalo', 115, .20), ('uho', 10, .22), ('uho', 138, .25), ('uho', 142, 0), ('vozduh', 2, 0), ('vozduh', 6, .15), ('ugol', 0, .12), ('ugol', 70, .04), ('ugol', 84, 0)))[:, None]
# храпит, пока не проснётся, и снова после удара
bus += (norm(hr) * po(('okno', 20, 0), ('okno', 70, .10), ('odeyalo', 0, .20), ('uho', 0, .38), ('uho', 125, .45), ('uho', 138, 0), ('vozduh', 10, 0), ('vozduh', 20, .24), ('ugol', 0, .12), ('ugol', 70, .03), ('ugol', 82, 0)))[:, None]

# ---- часы в углу комнаты
ch = np.resize(dolgo(srez(zap(1567, 1.), 120), N, .02), N); bus += (norm(ch) * po(('okno', 0, 0), ('okno', 50, .07), ('uho', 0, .03), ('glaz', 0, .10), ('glaz', 80, .10), ('hlop', 5, .03), ('hlop', 355, .05), ('ruka', 160, .03), ('ruka', 430, .03), ('ruka', 466, .02), ('vozduh', 0, .02), ('vozduh', 40, .05), ('ugol', 84, .04), ('ugol', 170, .07), ('ugol', 262, .06), ('ugol', 277, 0)))[:, None]

# ---- события на своём кадре
def hl(i):          # i-й шлепок из записи, с первого громкого отсчёта
    x = zap(597, (.9, 1.9, 2.7, 3.7, 4.7, 5.5)[i], .7); j = int(np.argmax(np.abs(x) > .25 * np.abs(x).max())); return np.tanh(norm(x[max(0, j - 100):j + int(.4 * SR)], 4.))          # плотнее, как рядом с ухом


H, R, V = NACH['hlop'], NACH['ruka'], NACH['vozduh']; na(H - 73, zap(36, 0, .6), .6); na(H + 350, zap(36, 0, .6), .6)                              # свет включил, свет выключил
for f, i, g in (52, 2, .75), (142, 1, .95): na(H + f - 10, zap(572, 0, .3), .35 * g); na(H + f, hl(i), g); na(H + f, srez(skor(hl(3), .5), 0, 400), .5 * g)          # два хлопка мимо: первый в стороне, второй вплотную
for f in *range(150, 460, 30), 468, 512, 560: na(R + f, srez(skor(zap(243), .8), 0, 260), .12 + .20 * np.interp(f, [150, 430], [0, 1]))          # сердце под кожей
na(R + 276, srez(skor(zap(1244), .8), 0, 2500), .16, fin=.3, fout=.5); na(R + 355, srez(skor(zap(1244), .7), 0, 2200), .18, fin=.3, fout=.6)          # пьёт
na(V - 100, skor(zap(1798), .30), .55, fin=.2, fout=.2)          # ладонь медленно рассекает воздух
na(V - 60, hl(4), .8); na(V - 60, srez(skor(hl(4), .45), 0, 1500), .8); na(V - 60, srez(skor(hl(0), .4), 0, 300), .9); na(V - 24, skor(zap(572, 0, .3), .5), .16, fin=.1, fout=.2)          # прижал, потом отпустил
na(G + 84, srez(skor(hl(5), 1.8), 700), .16)                                                                 # влетел в сеть
na(G + 262, skor(zap(1798), .9)[:SR // 2], .8, fin=.12, fout=.02); na(G + 271, srez(skor(hl(4), .45), 0, 1200)[:SR // 5], .9)          # паук бежит в глаз
bus *= kr((NACH['cher3'] - 1, 1), (NACH['cher3'], 0))[:, None]          # на чёрном экране тишина

if __name__ == '__main__':
    assert np.isfinite(bus).all() and np.abs(bus[int((NACH['cher3'] + .5) / FPS * SR):]).max() < .02, 'после последнего кадра должна быть тишина'
    x = np.tanh(bus * 2.8); x *= .55 / np.abs(x).max(); wav = os.path.splitext(sys.argv[2])[0] + '.wav'
    with wave.open(wav, 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype('<i2').tobytes())
    if os.path.exists(sys.argv[1]): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[1], '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-ar', '48000', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', sys.argv[2]], check=True); os.remove(wav)
    for s, a, b, i in (('okno', 60, 140, 'темно'), ('uho', 70, 130, 'ухо'), ('glaz', 0, 80, 'глаз'), ('hlop', 52, 58, 'хлопок 1'), ('hlop', 142, 148, 'хлопок 2'), ('ruka', 200, 260, 'игла'), ('vozduh', -110, -66, 'медленный писк'), ('vozduh', -60, -54, 'удар'), ('ugol', 0, 80, 'полёт'), ('ugol', 110, 240, 'сеть'), ('ugol', 262, 277, 'бросок')): q = x[(NACH[s] + a) * SR // FPS:(NACH[s] + b) * SR // FPS]; print(i, round(20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9), 1), 'дБ')
