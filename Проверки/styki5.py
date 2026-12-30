import numpy as np; D = 'C:/Users/forpr/AppData/Local/Temp/claude/s/939403817738/scratchpad/dv5/'
g = {n: np.load(D + n + '.npz') for n in ('temno', 'odeyalo', 'uho', 'vkl', 'hlop', 'posle', 'ruka', 'vozduh', 'ugol')}
def k(n, t): d = g[n]; x = d['kam'][list(d['t']).index(t)].copy(); x[:3] = np.array([-.345, -.585, .528]) + x[:3] * .001 if n == 'ruka' else x[:3]; return x
ug = lambda a, b: np.degrees(2 * np.arccos(min(1, abs(a[3:] @ b[3:]) / np.linalg.norm(a[3:]) / np.linalg.norm(b[3:]))))
for a, ta, b, tb in (('temno', 149, 'odeyalo', 0), ('odeyalo', 119, 'uho', 0), ('vkl', 67, 'hlop', -70), ('hlop', 352, 'posle', 0), ('posle', 79, 'ruka', 0), ('ruka', 468, 'vozduh', -175), ('vozduh', 89, 'ugol', -30)):
    A0, A, B, B1 = k(a, ta - 1), k(a, ta), k(b, tb), k(b, tb + 1); print(a, '->', b, 'шаги мм:', *[round(float(np.linalg.norm(y[:3] - x[:3]) * 1000), 1) for x, y in ((A0, A), (A, B), (B, B1))], 'поворот:', *[round(float(ug(x, y)), 2) for x, y in ((A0, A), (A, B), (B, B1))])
