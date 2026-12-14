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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import heroi_v2 as H
from heroi_v2 import X, Y, Z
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

def animar(arm):
    # mesmos ajustes do modelo antigo: braços já abaixados no repouso, saia e cabelo mais contidos
    K.LOWER = 0; K.SKIRT_K = 0.6; K.SLEEVE_K = 0.0; K.STRIDE_K = 0.65; K.HAIR_K = 0.6
    bpy.context.scene.render.fps = H.FPS
    H.gravar(arm, 'idle', K.pose_idle, 72)
    H.gravar(arm, 'walk', lambda t: pose_move(t, False), 28)
    H.gravar(arm, 'run', lambda t: pose_move(t, True), 20)
    H.gravar(arm, 'cast', K.pose_cast, 36, loop=False)
    H.gravar(arm, 'hit', K.pose_hit, 18, loop=False)
    H.gravar(arm, 'death', K.pose_death, 48, loop=False)
    H.gravar_nado(arm, E, J)                     # v44: nadando e boiando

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
    animar(arm)
    print('triângulos', lib.tri_count(obj))
    H.exportar(obj, arm, os.path.join(OUT, 'char_kaira_modelo.glb'), os.path.join(H.ROOT, 'fontes', 'blender', 'kaira_v2_rig.blend'))
    if qa:
        H.vistas(obj, arm, '/tmp/qa_kaira.png', frames=[('walk', 1), ('walk', 8), ('walk', 15), ('run', 5), ('idle', 30), ('cast', 20), ('hit', 6)])

if __name__ == '__main__':
    main(qa='qa' in sys.argv)
