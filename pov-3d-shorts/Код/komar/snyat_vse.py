"""Снимает все сцены подряд и собирает ролик. Уже снятые кадры пропускает: после обрыва просто запустить снова.
python snyat_vse.py <папка кадров> <файл.mp4> [процент=100] [шаг=1]   шаг для черновика; хлопки всегда со всеми кадрами, иначе вместо слоумо рывки"""
import os, subprocess, sys, time
TUT = os.path.dirname(os.path.abspath(__file__)); BL = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
D = dict(temno=(-75, 149), vkl=(0, 67), hlop=(-70, 352), posle=(0, 88), glaz=(0, 92), uho=(0, 158), ugol=(-30, 278), ruka=(0, 478), odeyalo=(0, 119), vozduh=(-175, 89))          # первый и последний кадр сцены; у posle, glaz, uho, ruka 9 лишних на стык
papka, out = sys.argv[1:3]; pr = sys.argv[3] if len(sys.argv) > 3 else '100'; sh = sys.argv[4] if len(sys.argv) > 4 else '1'; os.makedirs(papka, exist_ok=True); t0 = time.time()
for s, (n0, n1) in D.items():
    for _ in range(3):                                   # видеодрайвер на 4 ГБ иногда роняет Blender: пробуем ещё
        r = subprocess.run([BL, '-b', '--factory-startup', '-P', TUT + '/kadry.py', '--', s, papka, pr, str(n0), str(n1), '1' if s == 'hlop' else sh], capture_output=True, text=True, encoding='utf8', errors='replace')
        if r.returncode == 0 and 'Traceback' not in r.stdout + r.stderr: break
        print(s, 'сбой', r.stdout[-600:], r.stderr[-600:], flush=True)
    print(s, 'готово, прошло', round((time.time() - t0) / 60, 1), 'мин', flush=True)
r = subprocess.run([sys.executable, TUT + '/sborka.py', papka, out, '1080' if int(pr) >= 60 else str(1080 * int(pr) // 100 // 2 * 2), sh]); print('ролик', out if r.returncode == 0 else 'НЕ собран', round((time.time() - t0) / 60, 1), 'мин')
