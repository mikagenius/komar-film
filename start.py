"""python start.py proverka   один кадр: всё ли стоит
python start.py            черновик всего фильма со звуком. Снятые кадры пропускает: оборвалось - запусти снова"""
import os, shutil, subprocess, sys, importlib.util
TUT = os.path.dirname(os.path.abspath(__file__)); K = TUT + '/pov-3d-shorts/Код/komar'; R = TUT + '/pov-3d-shorts/Рендер'
os.environ['PYTHONUTF8'] = '1'; sys.stdout.reconfigure(encoding='utf8')
bl = os.environ.setdefault('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
net = [t for ok, t in ((os.path.exists(bl), 'Blender 5.2 (blender.org). Стоит в другом месте - задай путь в переменной BLENDER'), (shutil.which('ffmpeg'), 'ffmpeg: winget install Gyan.FFmpeg'), (importlib.util.find_spec('numpy') and importlib.util.find_spec('PIL'), 'библиотеки: python -m pip install numpy pillow')) if not ok]
if net: sys.exit('Не хватает:\n- ' + '\n- '.join(net))
if sys.argv[1:] == ['proverka']:
    p = R + '/proverka'; f = p + '/00838.jpg'; os.path.exists(f) and os.remove(f)
    subprocess.run([bl, '-b', '--factory-startup', '-P', K + '/kadry.py', '--', 'glaz', p, '33', '58', '58', '1']); sys.exit(f'Готово, посмотри: {f}' if os.path.exists(f) else 'Кадр не снялся, ошибка выше')
p, nemoe, gotov = R + '/chernovik5', R + '/chernovik5.mp4', R + '/Черновик 5.mp4'
subprocess.run([sys.executable, K + '/snyat_vse.py', p, nemoe, '33', '1'], check=True)
if not os.path.exists(nemoe): sys.exit('Ролик не собрался: какой-то сцены не хватает, запусти ещё раз')
subprocess.run([sys.executable, K + '/zvuk.py', nemoe, gotov], check=True); print('Готово:', gotov)
