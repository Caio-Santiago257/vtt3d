"""Planta do mapa "Poço da Lua": um santuário em volta de um poço mágico, no meio de uma floresta densa e corrompida.

- 40 × 40 quadrados (80 × 80 unidades); o poço fica no centro (40, 40).
- Santuário: praça redonda de lajes (raio 10,5), um tablado de dois degraus com o poço, círculo de runas no chão,
  oito menires entalhados, quatro arcos de madeira laqueada (um em cada ponto cardeal), altares de oração com
  almofadas e oferendas, cordas sagradas entre os menires.
- A Árvore-Mãe: bem maior que as outras, a nordeste do poço, com raízes enormes; a corrupção roxa já chegou nela.
- Floresta: árvores bem juntas em volta; perto do santuário as copas são azul-prateadas (abençoadas pelo luar),
  mais longe escurecem e ficam roxas e secas (a corrupção). Trilhas chegam pelo sul (início), leste e noroeste.

Saída:
  public/assets/maps/poco/dados.json          relevo, colisão, obstáculos, céu (lido pelo jogo)
  public/assets/maps/poco/mistura_a.png / _b  mistura das texturas do chão
  fontes/mapas/pocodalua_plano.json            relevo + santuário + árvores + enfeites, para o Blender
  mapas/prontos/poco-da-lua.json               mapa pronto, com as luzes já posicionadas (cena à noite)
Rodar: python3 fontes/mapas/pocodalua_gerar.py
"""
import base64, json, math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'public', 'assets', 'maps', 'poco')
os.makedirs(OUT, exist_ok=True)
G = 2; SQ = 40; SIZE = SQ * G           # 40 × 40 quadrados = 80 unidades
EXT = 24; RES = 0.5; X0 = -EXT
NG = int((SIZE + 2 * EXT) / RES) + 1
XX, ZZ = np.meshgrid(X0 + np.arange(NG) * RES, X0 + np.arange(NG) * RES)
C = (40.0, 40.0)                          # o poço
R_PRACA = 10.5                            # praça de lajes
R_TAB = (4.6, 5.4)                        # tablado: topo até 4,6; rampa (degraus) até 5,4
H_TAB = 0.36
R_POCO = (2.3, 3.3)                       # água / borda de pedra
R_MENIR = 8.6
R_ARCO = 11.2
ARVORE_MAE = (51.0, 28.0)                 # a nordeste do poço
rng = np.random.default_rng(17)

def vnoise(scale, seed):
    r = np.random.default_rng(seed); k = int(math.ceil((SIZE + 2 * EXT) / scale)) + 3
    g = r.random((k, k)); fx = (XX - X0) / scale; fz = (ZZ - X0) / scale
    return ndimage.map_coordinates(g, [fz.ravel(), fx.ravel()], order=3, mode='wrap').reshape(XX.shape)
def fbm(scale, seed, oct=4):
    s = 0; a = 1; t = 0
    for o in range(oct): s += vnoise(scale / 2 ** o, seed + o) * a; t += a; a *= 0.5
    return s / t
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sample(A, x, z):
    return ndimage.map_coordinates(A, [(np.atleast_1d(z) - X0) / RES, (np.atleast_1d(x) - X0) / RES], order=1)

# ---------------------------------------------------------------- trilhas (curvas suaves de pontos)
def curva(pts, n=120):
    P = np.array(pts, float); t = np.linspace(0, 1, len(P)); tt = np.linspace(0, 1, n)
    from scipy.interpolate import CubicSpline
    return np.stack([CubicSpline(t, P[:, 0])(tt), CubicSpline(t, P[:, 1])(tt)], -1)
TRILHAS = [
    curva([(40, 51.5), (39.0, 57), (35.5, 63), (37.5, 70), (36.0, 76), (35.0, 84)]),        # sul: chegada (início)
    curva([(51.5, 40), (57, 41.5), (63, 39.0), (70, 42.0), (76, 44.5), (84, 45.0)]),        # leste
    curva([(31.5, 33.0), (26, 29), (20, 27.5), (13, 22), (6, 19), (-4, 16)]),                # noroeste (estreita)
]
LARG = [1.6, 1.3, 1.0]                     # meia largura de cada trilha

def dist_trilhas():
    pts = np.concatenate(TRILHAS); lab = np.concatenate([np.full(len(t), k) for k, t in enumerate(TRILHAS)])
    tree = cKDTree(pts); d, i = tree.query(np.stack([XX.ravel(), ZZ.ravel()], -1))
    return d.reshape(XX.shape), np.array(LARG)[lab[i]].reshape(XX.shape)

def build():
    print('relevo...')
    dc = np.hypot(XX - C[0], ZZ - C[1])
    n1 = fbm(16, 11); n2 = fbm(6, 12); n3 = fbm(40, 13, 3)
    # chão da mata: ondulações e montinhos; sobe nas bordas (encosta escondendo o fim do mapa)
    H = (n1 - 0.5) * 2.2 + (n2 - 0.5) * 0.7
    borda = np.maximum(np.maximum(-XX, XX - SIZE), np.maximum(-ZZ, ZZ - SIZE))
    H = H + sstep(-6, 14, borda) * (5.0 + (n3 - 0.5) * 6)
    # praça plana (y = 0) com uma beirada suave até a mata
    H = H * sstep(R_PRACA - 0.2, R_PRACA + 4.5, dc)
    # tablado do poço
    H = np.where(dc < R_TAB[0], H_TAB, np.where(dc < R_TAB[1], H_TAB * (R_TAB[1] - dc) / (R_TAB[1] - R_TAB[0]), H))
    # trilhas: rebaixa um pouco e alisa
    dt, lw = dist_trilhas()
    lisa = ndimage.gaussian_filter(H, 3)
    k = sstep(lw + 1.6, lw * 0.5, dt) * (dc > R_PRACA)
    H = H * (1 - k) + (lisa - 0.12) * k
    # Árvore-Mãe: um montinho onde as raízes se agarram
    da = np.hypot(XX - ARVORE_MAE[0], ZZ - ARVORE_MAE[1])
    H = H + sstep(9, 2, da) * 0.9 * (dc > R_PRACA - 1)
    M = dict(dc=dc, dt=dt, lw=lw, da=da, n1=n1)
    return H, M

# ---------------------------------------------------------------- santuário
def ang(a): return math.radians(a)
def polar(r, a, c=C): return (c[0] + r * math.cos(ang(a)), c[1] + r * math.sin(ang(a)))
# ângulos no plano (x, z): 0 = leste, 90 = sul (z cresce para o sul), 180 = oeste, 270 = norte
ARCOS = [0, 90, 180, 270]
MENIRES = [22.5 + 45 * k for k in range(8)]
ALTARES = [45, 135, 225, 315]

def santuario():
    S = []
    add = lambda t, x, z, ry=0, r=0, **kw: S.append(dict(t=t, x=round(x, 3), z=round(z, 3), ry=ry, r=r, **kw))
    add('poco', C[0], C[1], 0, R_POCO[1] + 0.15)
    for a in ARCOS:
        x, z = polar(R_ARCO, a); add('arco', x, z, -a + 90, 0, a=a)
    for k, a in enumerate(MENIRES):
        x, z = polar(R_MENIR, a); add('menir', x, z, -a + 90, 0.75, a=a, alt=[3.4, 2.7, 3.0, 2.5][k % 4], seed=k)
    for a in ALTARES:
        x, z = polar(9.3, a); add('altar', x, z, -a + 90, 0.9, a=a)
        for s in (-1, 1):
            xx, zz = polar(7.7, a + s * 6.5); add('almofada', xx, zz, -a + 90, 0, a=a)
    # oferendas e enfeites da praça
    for a in (15, 105, 200, 290):
        x, z = polar(6.3, a); add('vaso_oferenda', x, z, a, 0)
    for a in (60, 160, 245, 330):
        x, z = polar(10.0, a); add('lanterna_pedra', x, z, -a + 90, 0.55, a=a)
    # ruínas: colunas quebradas e pedras caídas na beirada da praça (o santuário é antigo)
    for (a, r, tipo) in ((118, 12.6, 'coluna'), (152, 13.4, 'coluna_caida'), (205, 12.9, 'coluna'), (338, 12.8, 'coluna_caida'), (28, 13.6, 'coluna'), (252, 13.8, 'pedras')):
        x, z = polar(r, a); add(tipo, x, z, (a * 37) % 360, 0.8 if tipo == 'coluna' else 0)
    return S

def menir_pos(): return [polar(R_MENIR, a) for a in MENIRES]

# ---------------------------------------------------------------- floresta (amostragem de disco de Poisson)
def floresta(H, M):
    print('floresta...')
    dt_f = lambda x, z: float(sample(M['dt'], x, z)[0]) - float(sample(M['lw'], x, z)[0])
    pts = []; tree = None
    cand = rng.uniform(X0 + 2, SIZE + EXT - 2, (26000, 2))
    keep = []
    grid = {}
    def livre(x, z, r):
        gx, gz = int(x // 4), int(z // 4)
        for i in range(gx - 2, gx + 3):
            for j in range(gz - 2, gz + 3):
                for (px, pz, pr) in grid.get((i, j), ()):
                    if (px - x) ** 2 + (pz - z) ** 2 < (r + pr) ** 2: return False
        return True
    for x, z in cand:
        dc = math.hypot(x - C[0], z - C[1])
        if dc < R_PRACA + 2.2: continue
        if math.hypot(x - ARVORE_MAE[0], z - ARVORE_MAE[1]) < 9.5: continue
        dtr = dt_f(x, z)
        if dtr < 1.4: continue
        dentro = -1 < x < SIZE + 1 and -1 < z < SIZE + 1
        # espaçamento: denso dentro do mapa, mais aberto lá fora (a névoa esconde)
        r = (1.6 if dentro else 2.5) + rng.random() * 0.45
        if not livre(x, z, r): continue
        grid.setdefault((int(x // 4), int(z // 4)), []).append((x, z, r))
        # tipo pela distância do poço: abençoada (azul) perto, escura no meio, roxa e seca longe
        cor = 0.5 + 0.5 * float(sample(M['n1'], x, z)[0])     # manchas de corrupção irregulares
        k = (dc - 19) / 20 + (cor - 0.5) * 0.7
        u = rng.random()
        if k < 0.15: tipo = 'azul' if u < 0.75 else 'escura'
        elif k < 0.7: tipo = 'escura' if u < 0.7 else ('roxa' if u < 0.92 else 'azul')
        else: tipo = 'roxa' if u < 0.6 else ('seca' if u < 0.82 else 'escura')
        h = (7.5 + rng.random() * 5.5) * (1.15 if not dentro else 1.0)
        g = float(sample(H, x, z)[0])
        keep.append(dict(t='arvore', tipo=tipo, x=round(float(x), 2), z=round(float(z), 2), y=round(g, 3), h=round(h, 2),
                         tr=round(0.32 + h * 0.03 + rng.random() * 0.12, 3), ry=round(float(rng.uniform(0, 360)), 1), seed=int(rng.integers(1 << 30)),
                         fora=not dentro, lod=0 if dentro else 1))
    return keep

def mato(H, M, arvores):
    """samambaias, capim, cogumelos que brilham, pedras, troncos caídos, raízes e espinheiros"""
    print('vegetação baixa...')
    E = []
    pos = np.array([[a['x'], a['z']] for a in arvores]); tr = cKDTree(pos)
    def ok(x, z, folga=0.9):
        if not (-3 < x < SIZE + 3 and -3 < z < SIZE + 3): return False
        dc = math.hypot(x - C[0], z - C[1])
        if dc < R_PRACA + 0.6: return False
        d, _ = tr.query([x, z]); return d > folga
    g = lambda x, z: round(float(sample(H, x, z)[0]), 3)
    dtl = lambda x, z: float(sample(M['dt'], x, z)[0]) - float(sample(M['lw'], x, z)[0])
    n = 0
    while n < 260:
        x, z = rng.uniform(-3, SIZE + 3, 2)
        if not ok(x, z) or dtl(x, z) < 0.3: continue
        E.append(dict(t='samambaia', x=round(x, 2), z=round(z, 2), y=g(x, z), s=round(rng.uniform(0.8, 1.5), 2), ry=round(rng.uniform(0, 360)))); n += 1
    n = 0
    while n < 220:
        x, z = rng.uniform(-3, SIZE + 3, 2)
        if not ok(x, z, 0.5) or dtl(x, z) < -0.3: continue
        E.append(dict(t='capim', x=round(x, 2), z=round(z, 2), y=g(x, z), s=round(rng.uniform(0.7, 1.3), 2), ry=round(rng.uniform(0, 360)))); n += 1
    # cogumelos: em grupos, perto dos troncos (azuis perto do poço, roxos longe)
    for a in rng.choice(len(arvores), 70, replace=False):
        t = arvores[a]
        if t['fora']: continue
        ang_ = rng.uniform(0, 6.283); r = t['tr'] + 0.5
        x, z = t['x'] + math.cos(ang_) * r, t['z'] + math.sin(ang_) * r
        dc = math.hypot(x - C[0], z - C[1])
        E.append(dict(t='cogumelos', x=round(x, 2), z=round(z, 2), y=g(x, z), cor='azul' if dc < 22 or rng.random() < 0.3 else 'roxo', seed=int(rng.integers(1 << 20))))
    # pedras com musgo e troncos caídos (estes são obstáculos)
    n = 0
    while n < 34:
        x, z = rng.uniform(0, SIZE, 2)
        if not ok(x, z, 1.6) or dtl(x, z) < 1.0: continue
        s = rng.uniform(0.5, 1.4)
        E.append(dict(t='pedra', x=round(x, 2), z=round(z, 2), y=g(x, z), s=round(s, 2), ry=round(rng.uniform(0, 360)), r=round(s * 0.8, 2), seed=int(rng.integers(1 << 20)))); n += 1
    n = 0
    while n < 7:
        x, z = rng.uniform(4, SIZE - 4, 2); a = rng.uniform(0, 180); L = rng.uniform(5, 8)
        ex, ez = math.cos(ang(a)) * L / 2, math.sin(ang(a)) * L / 2
        if not all(ok(x + ex * f, z + ez * f, 1.2) and dtl(x + ex * f, z + ez * f) > 0.8 for f in (-1, -0.5, 0, 0.5, 1)): continue
        E.append(dict(t='tronco', x=round(x, 2), z=round(z, 2), y=g(x, z), a=round(a, 1), L=round(L, 2), r=0.55, y1=g(x - ex, z - ez), y2=g(x + ex, z + ez))); n += 1
    # espinheiros roxos: só na mata corrompida (longe do santuário)
    n = 0
    while n < 26:
        x, z = rng.uniform(0, SIZE, 2)
        if math.hypot(x - C[0], z - C[1]) < 24 or not ok(x, z, 1.0) or dtl(x, z) < 1.2: continue
        E.append(dict(t='espinheiro', x=round(x, 2), z=round(z, 2), y=g(x, z), s=round(rng.uniform(0.9, 1.5), 2), ry=round(rng.uniform(0, 360)), seed=int(rng.integers(1 << 20)))); n += 1
    return E

# ---------------------------------------------------------------- colisão e obstáculos
def collision():
    segs = [[0, 0, SIZE, 0], [SIZE, 0, SIZE, SIZE], [SIZE, SIZE, 0, SIZE], [0, SIZE, 0, 0]]
    return [[round(v, 3) for v in s] + [999] for s in segs]

def obstacles(S, arvores, E):
    ob = []
    for s in S:
        if s.get('r'): ob.append([s['x'], s['z'], s['r']])
        if s['t'] == 'arco':                       # os dois pilares
            a = ang(s['a'] + 90)
            for k in (-1, 1): ob.append([round(s['x'] + math.cos(a) * 2.1 * k, 3), round(s['z'] + math.sin(a) * 2.1 * k, 3), 0.42])
    for t in arvores:
        if -2 < t['x'] < SIZE + 2 and -2 < t['z'] < SIZE + 2: ob.append([t['x'], t['z'], round(t['tr'] + 0.18, 2)])
    for e in E:
        if e['t'] == 'pedra': ob.append([e['x'], e['z'], e['r']])
        if e['t'] == 'tronco':
            for f in np.linspace(-0.5, 0.5, 5):
                ob.append([round(e['x'] + math.cos(ang(e['a'])) * e['L'] * f, 2), round(e['z'] + math.sin(ang(e['a'])) * e['L'] * f, 2), 0.55])
    # Árvore-Mãe: tronco grosso e as raízes maiores
    ob.append([ARVORE_MAE[0], ARVORE_MAE[1], 3.4])
    return ob

RAIZES = [(a, L) for a, L in ((20, 8.5), (75, 7.0), (128, 9.5), (176, 7.5), (222, 8.0), (275, 6.5), (322, 8.0))]

# ---------------------------------------------------------------- luzes (fontes que o mestre controla)
def lights(S, E):
    L = []
    add = lambda m, x, z, ry=0, aceso=True: L.append(dict(kind='luz', model=m, x=round(x, 2), z=round(z, 2), ry=math.radians(ry), scale=1, aceso=aceso))
    add('poco', C[0], C[1])
    for a in ARCOS:      # dois lampiões pendurados em cada arco
        x, z = polar(R_ARCO, a); p = ang(a + 90)
        for k in (-1, 1): add('lampiao', x + math.cos(p) * 1.15 * k, z + math.sin(p) * 1.15 * k, -a + 90)
    for s in S:
        if s['t'] == 'lanterna_pedra': add('toro', s['x'], s['z'], s['ry'])
        if s['t'] == 'altar': add('arcano', s['x'], s['z'])
    # trilha do sul: lanternas de pedra guiando até o santuário
    for t in (0.25, 0.55):
        k = int(t * (len(TRILHAS[0]) - 1)); x, z = TRILHAS[0][k]; nx, nz = TRILHAS[0][k + 2]
        tx, tz = nx - x, nz - z; l = math.hypot(tx, tz); ox, oz = -tz / l * 2.4, tx / l * 2.4
        add('toro', x + ox * (1 if t < 0.5 else -1), z + oz * (1 if t < 0.5 else -1))
    # Árvore-Mãe: brilho roxo nas raízes; fogos-fátuos na mata corrompida
    for a, Lr in RAIZES[1::3]:
        x, z = polar(Lr * 0.6, a, ARVORE_MAE); add('arcano', x, z)
    for (x, z) in ((14, 62), (66, 16), (12, 12), (70, 68), (24, 46)):
        add('fatuo', x, z)
    return L

# ---------------------------------------------------------------- mistura de texturas
def splat(H, M):
    print('mistura de texturas...')
    dc = M['dc']; n1 = fbm(8, 41); n2 = fbm(20, 42); n3 = fbm(3, 43, 3)
    folhas = sstep(0.35, 0.65, n2) * 0.8 + 0.2
    musgo = sstep(0.45, 0.62, n1) * 0.9
    musgo = np.maximum(musgo, sstep(R_PRACA + 5, R_PRACA + 0.5, dc) * 0.9)       # musgo em volta da praça
    terra = np.clip(0.15 + sstep(M['lw'] + 0.9, M['lw'] * 0.4, M['dt']) * 1.5, 0, 1.6)   # trilhas de terra
    terra = terra + sstep(4, 1, M['da']) * 0.4
    tot = folhas + musgo + terra + 1e-6
    A = np.stack([terra / tot, musgo / tot, folhas / tot], -1)
    piso = sstep(R_PRACA + 0.25, R_PRACA - 0.35, dc + (n3 - 0.5) * 0.9)
    piso = np.maximum(piso, (dc < R_TAB[1]).astype(float))
    lap = ndimage.gaussian_filter(H, 1.5) - ndimage.gaussian_filter(H, 5)
    ao = np.clip(-lap * 0.4, 0, 0.4) + sstep(R_PRACA + 6, R_PRACA + 16, dc) * 0.25      # a mata é mais escura
    ao = np.minimum(ao + sstep(5, 0, M['da']) * 0.25, 0.7)
    # corrupção: manchas roxas no chão, mais fortes longe do poço
    corr = np.clip(sstep(0.56, 0.74, fbm(14, 51)) * sstep(20, 36, dc) + sstep(0.62, 0.78, fbm(5, 52)) * sstep(14, 26, dc) * 0.6, 0, 1)
    corr = np.maximum(corr, sstep(7, 2.5, M['da']) * 0.7) * (1 - piso)
    Bm = np.stack([piso, ao, corr], -1)
    def save(arr, name, size=2048):
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).resize((size, size), Image.BILINEAR).save(os.path.join(OUT, name), optimize=True)
    save(A, 'mistura_a.png'); save(Bm, 'mistura_b.png')
    return A, Bm

def cells(H, M, E):
    """custo dos quadrados: raízes da Árvore-Mãe, espinheiros e mato fechado contam como terreno difícil"""
    dif = np.zeros((SQ, SQ), bool)
    for j in range(SQ):
        for i in range(SQ):
            x, z = (i + 0.5) * G, (j + 0.5) * G
            if math.hypot(x - ARVORE_MAE[0], z - ARVORE_MAE[1]) < 8.5: dif[j, i] = True
    for e in E:
        if e['t'] == 'espinheiro':
            i, j = int(e['x'] // G), int(e['z'] // G)
            if 0 <= i < SQ and 0 <= j < SQ: dif[j, i] = True
    return ''.join('b' if dif[j, i] else 'p' for j in range(SQ) for i in range(SQ))

def vida(arvores):
    """partículas e criaturinhas de luz (lidas por cenario.js)"""
    nevoa = []
    r2 = np.random.default_rng(91)
    for _ in range(14):
        while True:
            x, z = r2.uniform(2, SIZE - 2, 2)
            if math.hypot(x - C[0], z - C[1]) > R_PRACA + 3: break
        nevoa.append([round(x, 2), 0.25, round(z, 2), 'nevoa_mata'])
    return dict(
        magia=dict(c=list(C), y=H_TAB + 0.9, r=[0.4, R_POCO[0] + 0.3], n=110, alto=9.0, cores=[0x9fefff, 0x6fc8ff, 0xd8b4ff, 0xffffff]),
        runas=dict(c=list(C), y=2.6, r=6.2, n=14, vel=0.12, cor=0x8fe6ff, tam=0.9),
        vagalumes=dict(area=[-2, -2, SIZE + 2, SIZE + 2], evita=[C[0], C[1], R_PRACA - 2], n=90, y=[0.4, 3.5], cores=[0xb8ff8a, 0x8fe6ff, 0xc89cff]),
        brilho_mae=dict(c=list(ARVORE_MAE), r=[3, 11], y=[1.0, 16.0], n=40, cor=0xc07cff),
        fumaca=nevoa,
    )

def main():
    H, M = build()
    S = santuario()
    arvores = floresta(H, M)
    E = mato(H, M, arvores)
    A, Bm = splat(H, M)
    segs = collision()
    obst = obstacles(S, arvores, E)
    hq = np.clip(np.round(H * 100), -32000, 32000).astype('<i2')
    tx, tz = TRILHAS[0][-12]
    spawn = dict(x=round(float(TRILHAS[0][-20][0]), 2), z=round(float(TRILHAS[0][-20][1]), 2))
    tex_dir = os.path.join(OUT, 'tex')
    dados = dict(
        versao=2, nome='Poço da Lua', quadrados=SQ, ext=EXT, res=RES, n=NG, x0=X0,
        relevo=base64.b64encode(hq.tobytes()).decode(),
        agua=dict(pocas=[], rio=-4.0, cor=[0.1, 0.3, 0.4], fundo=[0.02, 0.06, 0.1]),        # sem água do jogo: o poço é do modelo
        texturas=dict(lama='terra.jpg', musgo='musgo.jpg', caverna='folhas.jpg', piso='lajes.jpg', rocha='rocha.jpg',
                      escalas=[6.0, 5.0, 4.5, 7.5], limo=[0.17, 0.08, 0.22], sombra=0.6, molhado=False),
        glb='poco.glb',
        fundo=dict(chao=[0.02, 0.035, 0.04], chao_y=4.0),
        ceu=dict(dia='ceu_dia.webp', noite='ceu_noite.webp', tarde='ceu_tarde.webp', raio=420, y=0.0, luar=0.09),
        tex_glb=sorted(f for f in os.listdir(tex_dir) if f not in ('terra.jpg', 'musgo.jpg', 'folhas.jpg', 'lajes.jpg', 'rocha.jpg', 'agua_n.png')),
        vida='vida.json',
        colisao=segs, obstaculos=obst, vegetacao=[], bioma='poco', spawn=spawn,
    )
    dados['fase3'] = 'fase3.json'   # fase 3: texturas novas, relevo e sombra de contato (public/js/cenario-detalhe.js)
    with open(os.path.join(OUT, 'dados.json'), 'w') as f: json.dump(dados, f, separators=(',', ':'))
    json.dump(vida(arvores), open(os.path.join(OUT, 'vida.json'), 'w'))
    # o Blender recebe o relevo numa grade mais grossa (só para assentar as peças)
    h2 = hq.reshape(NG, NG)[::2, ::2].copy()
    plano = dict(n=h2.shape[0], x0=X0, res=RES * 2, relevo=base64.b64encode(h2.astype('<i2').tobytes()).decode(),
                 c=list(C), r_praca=R_PRACA, r_tab=list(R_TAB), h_tab=H_TAB, r_poco=list(R_POCO), r_menir=R_MENIR, r_arco=R_ARCO,
                 mae=list(ARVORE_MAE), raizes=RAIZES, santuario=S, arvores=arvores, mato=E, size=SIZE,
                 trilhas=[t.round(2).tolist() for t in TRILHAS], larg=LARG)
    with open(os.path.join(ROOT, 'fontes', 'mapas', 'pocodalua_plano.json'), 'w') as f: json.dump(plano, f, separators=(',', ':'))
    cl = cells(H, M, E)
    L = lights(S, E)
    pronto = dict(map=dict(name='Poço da Lua', w=SQ, h=SQ, walls=[], doors=[], lights=[], hasImage=False, floorMode='tiles',
                           terrain=dict(biome='poco', cells=cl), spawn=spawn, cenario='poco', hora='noite'), ents=L)
    with open(os.path.join(ROOT, 'mapas', 'prontos', 'poco-da-lua.json'), 'w') as f: json.dump(pronto, f, ensure_ascii=False)
    dentro = sum(1 for a in arvores if not a['fora'])
    print('relevo %.1f..%.1f | árvores %d (%d no mapa) | mato %d | obstáculos %d | luzes %d' % (H.min(), H.max(), len(arvores), dentro, len(E), len(obst), len(L)))
    print('tipos:', {t: sum(1 for a in arvores if a['tipo'] == t) for t in ('azul', 'escura', 'roxa', 'seca')})
    print('dados.json %.0f KB | plano %.0f KB' % (os.path.getsize(os.path.join(OUT, 'dados.json')) / 1024, os.path.getsize(os.path.join(ROOT, 'fontes', 'mapas', 'pocodalua_plano.json')) / 1024))
    # prévia de cima
    prev = A @ np.array([[0.35, 0.26, 0.2], [0.18, 0.32, 0.25], [0.32, 0.22, 0.24]])
    prev = prev * (1 - Bm[..., 0:1]) + Bm[..., 0:1] * np.array([0.55, 0.57, 0.6])
    prev = prev * (1 - Bm[..., 1:2] * 0.6) + Bm[..., 2:3] * np.array([0.2, 0.0, 0.25])
    shade = np.clip(1 + (np.gradient(H, axis=1) - np.gradient(H, axis=0)) * 0.5, 0.4, 1.6)
    prev = prev * shade[..., None]
    SC = 3
    img = Image.fromarray((np.clip(prev, 0, 1) * 255).astype(np.uint8)).resize((NG * SC, NG * SC))
    d = ImageDraw.Draw(img); T = lambda x, z: ((x - X0) / RES * SC, (z - X0) / RES * SC)
    cor = dict(azul=(120, 200, 230), escura=(40, 110, 80), roxa=(170, 80, 220), seca=(90, 70, 60))
    for a in arvores:
        p = T(a['x'], a['z']); rr = a['h'] * 0.38 / RES * SC
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], outline=cor[a['tipo']])
    for o in obst: p = T(o[0], o[1]); rr = o[2] / RES * SC; d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=(255, 60, 60))
    for l in L: a, b = T(l['x'], l['z']); d.ellipse([a - 5, b - 5, a + 5, b + 5], fill=(255, 220, 80))
    for s in S: a, b = T(s['x'], s['z']); d.rectangle([a - 3, b - 3, a + 3, b + 3], fill=(80, 200, 255))
    a, b = T(spawn['x'], spawn['z']); d.ellipse([a - 7, b - 7, a + 7, b + 7], fill=(0, 255, 0))
    d.rectangle([T(0, 0), T(SIZE, SIZE)], outline=(255, 255, 255))
    img.save('/tmp/poco_planta.png')

if __name__ == '__main__':
    main()
