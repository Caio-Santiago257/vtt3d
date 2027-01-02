"""Kaira (elfa feiticeira), modelo novo: esqueleto, pesos, animações e exportação.

Entrada: fontes/recebidos/kaira_v2_recebido.glb (o GLB enviado; não é alterado).
Saída:   public/assets/characters/kaira/char_kaira_modelo.glb (troca o modelo antigo; o antigo continua no histórico)

O modelo novo é uma peça só (12 mil triângulos): cabelo rosa comprido (mechas na frente e cascata nas costas),
vestido de véu com fenda, mangas longas que caem dos braços até o chão, cauda do vestido atrás, sandálias de salto.
Ossos extras com os nomes da Kaira antiga, para as animações antigas (idle, magia, dano, morte) servirem:
  Left/RightSleeve1-3 (mangas, penduradas do ombro), HairBackC/L/R1-5 (cabelo das costas),
  Left/RightHairFront1-4 (mechas da frente), Left/RightEarring, SkirtF/B/L/R1-3 (vestido; o de trás leva a cauda).
Andar e corrida novos: passo curto e elegante de vestido longo, cruzando um pouco à frente; a cauda e as mangas
seguem com atraso crescente.
Rodar: python3 fontes/blender/kaira_v2_rig.py [-- qa]
"""
import math, os, sys
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import heroi_v2 as H
from heroi_v2 import X, Y, Z
from kaira import Pose, base_arms, hair, skirt
import acabamento as A
import kaira as K              # idle, magia, dano e morte da Kaira antiga (mesmos nomes de ossos)

SRC = os.path.join(H.ROOT, 'fontes', 'recebidos', 'kaira_v2_recebido.glb')
OUT = os.path.join(H.ROOT, 'public', 'assets', 'characters', 'kaira')
ALTURA = 1.80
AY = -0.12
E = H.Escala(ALTURA, AY)

J = {
    'hips': (0, -0.12, 0.53), 'spine': (0, -0.12, 0.59), 'spine1': (0, -0.125, 0.66), 'spine2': (0, -0.12, 0.73),
    'neck0': (0, -0.11, 0.82), 'neck1': (0, -0.105, 0.86), 'headtop': (0, -0.10, 0.995),
    'clav': (0.025, -0.11, 0.80), 'sh': (0.077, -0.11, 0.79), 'el': (0.125, -0.11, 0.665), 'wr': (0.165, -0.12, 0.565), 'hand': (0.176, -0.13, 0.515),
    # as pernas não são espelhadas: a esquerda está à frente (passo) e a direita atrás, as duas perto de x = 0
    'hip_Left': (0.03, -0.135, 0.50), 'knee_Left': (0.0, -0.17, 0.29), 'ankle_Left': (0.0, -0.186, 0.085), 'ball_Left': (0.0, -0.222, 0.02), 'toe_Left': (0.0, -0.245, 0.004),
    'hip_Right': (-0.03, -0.08, 0.50), 'knee_Right': (0.005, -0.012, 0.28), 'ankle_Right': (0.0, 0.02, 0.095), 'ball_Right': (-0.005, -0.008, 0.02), 'toe_Right': (-0.008, -0.032, 0.003),
}
PERNA = {P: [J[f'{n}_{P}'] for n in ('hip', 'knee', 'ankle', 'ball', 'toe')] for P in ('Left', 'Right')}
def dperna(P, lado):
    q = PERNA[lado]; return min(_dseg(P, q[i], q[i + 1]) for i in range(4))
EXTRAS = []
for s, P in ((1, 'Left'), (-1, 'Right')):
    EXTRAS += [
        (P + 'Sleeve*', [(0.10 * s, -0.10, 0.74), (0.20 * s, -0.09, 0.50), (0.27 * s, -0.07, 0.25), (0.33 * s, -0.05, 0.03)], P + 'Shoulder'),
        (P + 'HairFront*', [(0.06 * s, -0.12, 0.90), (0.07 * s, -0.15, 0.80), (0.07 * s, -0.16, 0.72), (0.065 * s, -0.15, 0.66), (0.06 * s, -0.14, 0.62)], 'Head'),
        (P + 'Earring', [(0.068 * s, -0.10, 0.885), (0.069 * s, -0.10, 0.86)], 'Head'),
    ]
for tag, x in (('C', 0.0), ('L', 0.06), ('R', -0.06)):
    EXTRAS.append((f'HairBack{tag}*', [(x * 0.6, -0.08, 0.93), (x, -0.05, 0.85), (x, -0.03, 0.77), (x, -0.01, 0.69), (x, 0.01, 0.62), (x, 0.02, 0.55)], 'Head'))
EXTRAS += [
    ('SkirtF*', [(0, -0.17, 0.50), (0, -0.19, 0.33), (0, -0.20, 0.17), (0, -0.21, 0.02)], 'Hips'),
    ('SkirtB*', [(0, -0.07, 0.52), (0, 0.0, 0.33), (0, 0.10, 0.15), (0, 0.22, 0.01)], 'Hips'),
    ('SkirtL*', [(0.09, -0.12, 0.50), (0.13, -0.11, 0.33), (0.17, -0.10, 0.17), (0.21, -0.09, 0.02)], 'Hips'),
    ('SkirtR*', [(-0.09, -0.12, 0.50), (-0.13, -0.11, 0.33), (-0.17, -0.10, 0.17), (-0.21, -0.09, 0.02)], 'Hips'),
]
SOCKETS = {
    'socket_hand_r': ((-0.176, -0.13, 0.515), (-0.176, -0.13, 0.48), 'RightHand'),
    'socket_hand_l': ((0.176, -0.13, 0.515), (0.176, -0.13, 0.48), 'LeftHand'),
    'socket_back': ((0, -0.05, 0.67), (0, -0.05, 0.74), 'Spine2'),
    'socket_head': ((0, -0.10, 0.995), (0, -0.10, 1.03), 'Head'),
}

def _dseg(p, a, b):
    import numpy as np
    p, a, b = np.array(p), np.array(a), np.array(b); ab = b - a
    t = max(0.0, min(1.0, float(np.dot(p - a, ab) / np.dot(ab, ab)))); return float(np.linalg.norm(p - (a + t * ab)))

UPPER = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck'] + [p + n for p in ('Left', 'Right') for n in ('Shoulder', 'Arm')]
def classificar(raw, cor):
    out = []
    for (x, y, z), (r, g, b) in zip(raw, cor):
        ax = abs(x); P = (ax, y, z)
        pele = r - b > 0.11 and g - b > 0.03
        cabelo = b > g + 0.04 and g < 0.77
        da = min(_dseg(P, J['sh'], J['el']), _dseg(P, J['el'], J['wr']))
        dm = _dseg(P, J['wr'], J['hand'])
        Pr = (x, y, z); dl = min(dperna(Pr, 'Left'), dperna(Pr, 'Right'))
        if z > 0.86 and ax < 0.085 and y < -0.055: c = 'cabeca'
        elif cabelo and y > -0.085 and z > 0.50 and ax < 0.13: c = 'cabelo_tras'
        elif cabelo and y < -0.105 and 0.58 < z < 0.92 and 0.035 < ax < 0.11: c = 'cabelo_frente'
        elif z > 0.84 and ax < 0.11: c = 'cabeca'
        elif dm < 0.035 and pele: c = 'mao'
        elif da < 0.03 and z > 0.55: c = 'braco'
        elif ax > 0.095 and z < 0.74 and y < 0.06 and da >= 0.03: c = 'manga'
        elif dl < (0.05 if z > 0.30 else 0.038) and z < 0.50 and (pele or z < 0.11): c = 'perna'   # pernas e sandálias
        elif z < 0.56: c = 'saia'
        else: c = 'tronco'
        out.append(c)
    return out

def lado(nomes):
    return lambda p: [('Left' if p.x > 0 else 'Right') + n for n in nomes]
def cand_perna(p):
    # a perna mais perto (coordenada final -> do modelo recebido)
    r = (p.x / ALTURA, p.y / ALTURA + AY, p.z / ALTURA)
    S = 'Left' if dperna(r, 'Left') < dperna(r, 'Right') else 'Right'
    return [S + n for n in ('UpLeg', 'Leg', 'Foot', 'ToeBase')]
def cand_saia(p):
    # todos os painéis: o peso sai da distância (escolher o lado pelo sinal de x rasga o pano do meio)
    return ['Hips'] + [f'Skirt{t}{i}' for t in 'FBLR' for i in (1, 2, 3)]
def cand_cabelo_tras(p):
    t = 'L' if p.x > 0.03 else 'R' if p.x < -0.03 else 'C'
    return ['Head'] + [f'HairBack{t}{i}' for i in range(1, 6)]
CAND = {
    'cabeca': ['Head', 'Neck'], 'cabelo_tras': cand_cabelo_tras, 'cabelo_frente': lado(['HairFront1', 'HairFront2', 'HairFront3', 'HairFront4']),
    'mao': lado(['ForeArm', 'Hand']), 'braco': lado(['Shoulder', 'Arm', 'ForeArm']), 'manga': lado(['Shoulder', 'Arm', 'Sleeve1', 'Sleeve2', 'Sleeve3']),
    'perna': cand_perna, 'saia': cand_saia, 'tronco': UPPER,
}
SIG = {'saia': 0.10, 'manga': 0.06, 'tronco': 0.03, 'cabelo_tras': 0.05, 'cabelo_frente': 0.04}
BIAS = {'Head': 0.8, 'Hips': 1.2, 'LeftUpLeg': 1.5, 'RightUpLeg': 1.5, 'LeftArm': 1.6, 'RightArm': 1.6}

# ---------------------------------------------------------------- andar e corrida novos
# graus (coxa, joelho, pé) que levam cada perna da pose parada até a posição neutra, embaixo do quadril
CENTRO = {1: (9.5, 0.0, -4.0), -1: (-17.0, -7.0, 10.0)}
TAU = 2 * math.pi
sn = lambda t: math.sin(TAU * t); cs = lambda t: math.cos(TAU * t)
def pose_move(t, run=False):
    """passo de vestido longo: curto, cruzando um pouco à frente, o pé rola do calcanhar (salto) à ponta; o quadril
    rola para o lado da perna de apoio; tronco e ombros giram ao contrário com atraso; a cabeça segura o olhar;
    braços soltos com cotovelo e mão atrasados; mangas, cabelo e a cauda do vestido seguem com atraso crescente."""
    P = K.Pose()
    stride = 30 if run else 20; knee_max = 72 if run else 42; lift = 16 if run else 8; push = 20 if run else 14
    for s, off in ((1, 0.0), (-1, 0.5)):
        ph = (t + off) % 1.0
        a, k, f, toe = H.perna(ph, stride, knee_max, lift, push, absorb=10)
        apoio = 1.0 if ph < 0.5 else 0.0
        c = CENTRO[s]   # o modelo está parado com a esquerda à frente e a direita atrás: o passo é centrado no quadril
        P.side(s, 'UpLeg', (X, a + c[0]), (Y, 2.2 * apoio - 1.0)); P.side(s, 'Leg', (X, k + c[1])); P.side(s, 'Foot', (X, f + c[2])); P.side(s, 'ToeBase', (X, toe))
    bounce = 0.5 + 0.5 * cs(2 * t - 0.12)
    P.move('Hips', (0.012 * sn(t - 0.08), 0, -(0.03 if run else 0.015) * bounce))
    lean = -8 if run else -1.5
    P.add('Hips', (Z, 7 * cs(t)), (Y, 4.5 * sn(t)), (X, lean * 0.4))
    P.add('Spine', (Z, -3.5 * cs(t - 0.04)), (Y, -2.2 * sn(t - 0.04)), (X, lean * 0.3 + 0.8 * bounce))
    P.add('Spine1', (Z, -3.0 * cs(t - 0.07)), (Y, -1.2 * sn(t - 0.07)), (X, lean * 0.2 + 0.6 * bounce))
    P.add('Spine2', (Z, -2.5 * cs(t - 0.1)), (X, lean * 0.15 + 0.5 * bounce))
    P.add('Neck', (Z, 1.8 * cs(t - 0.12)), (X, -lean * 0.3)); P.add('Head', (Z, 2.2 * cs(t - 0.14)), (X, -lean * 0.45 - 1.0 * bounce), (Y, -1.2 * sn(t - 0.12)))
    for s in (1, -1): P.side(s, 'Shoulder', (X, 2 * s * cs(t - 0.06)), (Y, -1.2 * bounce))
    aw = 30 if run else 15
    a = cs(t - 0.06); el = cs(t - 0.14)
    K.base_arms(P, low=0, fwd=-4, elbow=-50 if run else -16, swing=(aw * a, -aw * a),
                elbow_extra=(-10 * max(0, -el), -10 * max(0, el)), sleeve_sway=(8 + 5 * cs(t - 0.2), 8 - 5 * cs(t - 0.2)))
    K.hair(P, t * 2 - 0.15, back=12 if run else 5, amp=2.6 if run else 1.6, freq=1, side_amp=1.4)
    lagged = [-H.perna((t - 0.06 + off) % 1.0, stride, 0, 0, 0)[0] for off in (0.0, 0.5)]
    front = max(0.0, *lagged); back = max(0.0, *(-x for x in lagged))
    # o vestido é um pano só com várias camadas: a frente é empurrada pela perna que avança e a cauda arrasta atrás,
    # mas sem os painéis irem para lados opostos (rasgaria os lados do vestido)
    K.skirt(P, t, f=2 + front * 0.45, b=(6 if run else 1.5) + 1.5 * cs(2 * t - 0.3) - front * 0.2, l=lagged[0] * 0.3, r=lagged[1] * 0.3)
    return P

def pose_attack(t):
    """1.3: golpe da Kaira (ela não tinha). Feiticeira, sem arma: um giro de dança que termina num golpe de palma.
    O quadril gira antes do ombro, o ombro antes da mão; a mão direita varre de dentro para fora com o pulso solto
    e para à frente com a palma aberta; o pé esquerdo dá meio passo. Cabelo, mangas e saia chegam atrasados."""
    w = lambda a, b: max(0.0, min(1.0, (t - a) / (b - a)))
    e = lambda x: x * x * (3 - 2 * x)
    def fase(d=0.0):
        u = t - d
        wind = e(max(0.0, min(1.0, u / 0.30))) * (1 - e(max(0.0, min(1.0, (u - 0.30) / 0.14))))
        hit = e(max(0.0, min(1.0, (u - 0.30) / 0.14))) * (1 - e(max(0.0, min(1.0, (u - 0.68) / 0.32))))
        return wind, hit
    wq, hq = fase(0.0)          # quadril
    wo, ho = fase(0.025)        # ombros
    wm, hm = fase(0.05)         # mão e pulso
    wc, hc = fase(0.12)         # cabelo, mangas e saia (atrasados)
    P = Pose(); base_arms(P, sleeve_sway=(4 * hc - 6 * wc, -10 * wc + 22 * hc))
    P.add('Hips', (Z, 14 * wq - 8 * hq), (X, -2 * wq + 3 * hq)); P.move('Hips', (0.0, 0.03 * wq - 0.05 * hq, -0.02 * wq - 0.012 * hq))
    P.add('Spine', (Z, 5 * wo - 3 * ho)); P.add('Spine1', (Z, 8 * wo - 5 * ho), (X, -3 * wo + 4 * ho)); P.add('Spine2', (Z, 5 * wo - 3 * ho))
    P.add('Neck', (Z, -10 * wo + 4 * ho)); P.add('Head', (Z, -10 * wo + 5 * ho), (X, -2 * wo + 3 * ho))
    # braço direito: cruza o peito armando, depois varre para fora e estica à frente
    # (X: para a frente/trás; Z, depois do X: varre na horizontal; os valores do golpe são os da magia antiga)
    P.add('RightArm', (X, -45 * wm - 72 * hm), (Y, 8 * hm), (Z, 55 * wm + 18 * hm))
    P.add('RightForeArm', (X, -75 * wm + 26 * hm))
    P.add('RightHand', (X, -15 * wm + 30 * hm), (Z, 25 * hm))
    for n, a in (('HandFingers1', 14), ('HandFingers2', 18), ('HandIndex1', 8), ('HandIndex2', 12)):
        P.add('Right' + n, (X, a * hm))          # dedos abrem na palma
    # braço esquerdo: vai para trás no armar e equilibra no golpe
    P.add('LeftArm', (X, 16 * wm - 10 * hm), (Y, -8 * wm - 12 * hm)); P.add('LeftForeArm', (X, -10 * wm - 22 * hm))
    # pernas: meio passo da esquerda à frente, a direita empurra
    P.side(1, 'UpLeg', (X, 4 * wq - 16 * hq)); P.side(1, 'Leg', (X, 6 * wq + 12 * hq)); P.side(1, 'Foot', (X, -3 * wq + 4 * hq))
    P.side(-1, 'UpLeg', (X, -4 * wq + 10 * hq)); P.side(-1, 'Leg', (X, 8 * wq + 6 * hq))
    hair(P, t * 1.2, back=-4 * wc + 12 * hc, amp=1.5, side_amp=1.0 + 2 * hc)
    skirt(P, t, f=-3 * wc + 7 * hc, b=4 * wc + 9 * hc)
    return P

def animar(arm):
    # mesmos ajustes do modelo antigo: braços já abaixados no repouso, saia e cabelo mais contidos
    K.LOWER = 0; K.SKIRT_K = 0.6; K.SLEEVE_K = 0.0; K.STRIDE_K = 0.65; K.HAIR_K = 0.6
    bpy.context.scene.render.fps = H.FPS
    H.gravar(arm, 'idle', K.pose_idle, 72)
    H.gravar(arm, 'walk', lambda t: pose_move(t, False), 28)
    H.gravar(arm, 'run', lambda t: pose_move(t, True), 20)
    H.gravar(arm, 'attack', pose_attack, 24, loop=False)      # 1.3: a Kaira não tinha golpe
    H.gravar(arm, 'cast', K.pose_cast, 36, loop=False)
    H.gravar(arm, 'hit', K.pose_hit, 18, loop=False)
    H.gravar(arm, 'death', K.pose_death, 48, loop=False)
    H.gravar_nado(arm, E, J)                     # v44: nadando e boiando

# ---------------------------------------------------------------- acabamento de textura (1.3)
def _cor(px, Hs, ctx):
    """pele das pernas e das mãos estava amarelada e mais escura que a do rosto e dos braços (remendos de cor), e
    partes do véu do vestido saíram em verde-amarelado. A pele amarelada vai para o tom do rosto; o véu
    amarelado vai para o rosa do vestido. O dourado (saturado) dos bordados e das joias fica."""
    h, s, v = Hs
    sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    amarelo = sm(18, 26, h) * (1 - sm(52, 70, h)) * (1 - sm(0.46, 0.52, s)) * sm(0.45, 0.6, v)
    pele = A.borrar(ctx['regiao'](['perna', 'mao', 'braco']).astype(np.float32), 4)
    veu = A.borrar(ctx['regiao'](['saia', 'manga']).astype(np.float32), 4) * (1 - pele)
    wp = amarelo * pele; wv = amarelo * veu
    h2 = h.copy(); s2 = s.copy(); v2 = v.copy()
    h2 = h2 * (1 - wp) + 14 * wp; s2 = s2 * (1 - wp) + s * 0.72 * wp; v2 = v2 * (1 - wp) + np.minimum(1, v * 1.13) * wp
    h2 = (np.where(h2 > 180, h2 - 360, h2) * (1 - wv) - 8 * wv) % 360   # -8 = 352, o rosa do vestido, pelo arco curto
    s2 = s2 * (1 - wv) + s * 0.75 * wv; v2 = v2 * (1 - wv) + np.minimum(1, v * 1.08) * wv
    return A.de_hsv(h2, s2, v2)

def _classes(px, Hs, ctx):
    h, s, v = Hs
    cab = ctx['regiao'](['cabelo_tras', 'cabelo_frente', 'cabeca'])
    metal = (s > 0.5) & (h > 25) & (h < 55) & (v > 0.45)
    cabelo = cab & ((h > 300) | (h < 4)) & (s > 0.3)
    pele = (h < 24) & (s > 0.12) & (s < 0.36) & (v > 0.78) & ~cabelo & ~metal
    tecido = ~metal & ~cabelo & ~pele
    return {'pele': pele, 'metal': metal, 'cabelo': cabelo, 'tecido': tecido}

RELEVO = {'tecido': 0.35, 'metal': 0.8, 'cabelo': 0.4, 'pele': 0.15, 'resto': 0.35}

def main(qa=False):
    obj = H.importar(SRC, 'kaira')
    raw = [tuple(v.co) for v in obj.data.vertices]
    cls = classificar(raw, H.cores_por_vertice(obj) ** (1 / 2.2))
    n, forca = H.soltar(obj, cls, {'mao', 'braco', 'perna'})   # braços, mãos e pernas soltos das mangas e do vestido
    raw = [tuple(v.co) for v in obj.data.vertices]
    cls = classificar(raw, H.cores_por_vertice(obj) ** (1 / 2.2))
    cls = H.aplicar_forca(cls, forca, {'mao', 'braco', 'perna'}, lambda i: 'saia' if raw[i][2] < 0.52 and abs(raw[i][0]) < 0.1 else 'manga' if raw[i][2] < 0.74 else 'tronco')
    for v in obj.data.vertices: v.co = E(*v.co)
    obj.data.update()
    print('faces soltas:', n, '| partes:', {c: cls.count(c) for c in set(cls)})
    arm = H.construir_rig('kaira_rig', E, J, EXTRAS, dedo=0.04, sockets=SOCKETS)
    H.marcar_partes(obj, cls)
    H.pesos(obj, arm, cls, CAND, SIG, BIAS)
    H.suavizar(obj, cls, radius=0.04)
    H.suavizar_malha(obj, iters=6)
    lib.bind(obj, arm)
    H.material_jogo(obj, 'kaira')
    A.normais(obj, cls, suavizar={'saia', 'manga', 'perna'})      # tira o facetado da saia e as emendas das pernas
    A.acabar(obj, arm, 'kaira', cls=cls, cor=_cor, classes=_classes, relevo=RELEVO, ao=0.35, ao_classes={'cabelo': 0.25})
    animar(arm)
    print('triângulos', lib.tri_count(obj))
    H.exportar(obj, arm, os.path.join(OUT, 'char_kaira_modelo.glb'), os.path.join(H.ROOT, 'fontes', 'blender', 'kaira_v2_rig.blend'))
    import gestos as GE                      # 1.4: gestos das magias, num GLB à parte
    GE.gravar(arm, 'Kaira', OUT, 'char_kaira_gestos.glb', [('kaira_bola_de_fogo', GE.kaira_bola_de_fogo, 54, 0.55, 'corpo'),
        ('kaira_sopro', GE.kaira_sopro, 40, 0.48, 'tronco'), ('kaira_maos_flamejantes', GE.kaira_maos_flamejantes, 34, 0.5, 'corpo'),
        ('kaira_relampago', GE.kaira_relampago, 54, 0.52, 'corpo'), ('kaira_misseis', GE.kaira_misseis, 40, 0.5, 'tronco'),
        ('kaira_raio_gelo', GE.kaira_raio_gelo, 24, 0.5, 'tronco'), ('kaira_tempestade_gelo', GE.kaira_tempestade_gelo, 60, 0.53, 'corpo'),
        ('kaira_padrao', GE.kaira_padrao, 56, 0.5, 'tronco'), ('kaira_muralha_fogo', GE.kaira_muralha_fogo, 60, 0.55, 'corpo'),
        ('kaira_porta', GE.kaira_porta, 42, 0.5, 'corpo')] + GE.familias('Kaira'))   # fase 2: famílias de gestos (níveis B e C)
    if qa:
        H.vistas(obj, arm, '/tmp/qa_kaira.png', frames=[('attack', 1), ('attack', 8), ('attack', 11), ('attack', 14), ('attack', 18), ('walk', 8), ('idle', 30)])

if __name__ == '__main__':
    main(qa='qa' in sys.argv)
