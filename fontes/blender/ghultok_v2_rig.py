"""Ghult'ok (orc bárbaro), modelo novo: esqueleto, pesos, animações e exportação.

Entrada: fontes/recebidos/ghultok_v2_recebido.glb (o GLB enviado; não é alterado).
Saída:   public/assets/characters/ghultok/char_ghultok.glb (troca o modelo antigo; o antigo continua no histórico do git)

O modelo novo é uma peça só (24 mil triângulos): cabelo solto com tranças, barba, peito nu com correias, capa de
pele de animal nas costas (cai também sobre o ombro direito), braçadeiras, crânio no cinto, tanga vermelha,
franjas de pelo na cintura e nos joelhos, botas amarradas.
Ossos extras com os nomes do Ghult'ok antigo, para as animações antigas servirem:
  Hair1 (topo do cabelo), BackHair1-3 (aqui: a capa de pele nas costas), SkirtF1-3 (tanga), SkirtB1-3 (pelo de trás
  da cintura), SkirtL/R1-3 (franjas de pelo dos lados).
Ataque novo: soco com o punho esquerdo (no modelo novo os braços são livres; o antigo dava cabeçada).
Andar e corrida novos: passada pesada de orc grande, a capa de pele balança atrás com atraso.
Rodar: python3 fontes/blender/ghultok_v2_rig.py [-- qa]
"""
import math, os, sys
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import heroi_v2 as H
from heroi_v2 import X, Y, Z
from kaira import Pose
import ghultok_2_rig as G      # idle, ataque, magia, dano e morte do Ghult'ok antigo (mesmos nomes de ossos)
import acabamento as A

SRC = os.path.join(H.ROOT, 'fontes', 'recebidos', 'ghultok_v2_recebido.glb')
OUT = os.path.join(H.ROOT, 'public', 'assets', 'characters', 'ghultok')
ALTURA = 2.1
AY = -0.06
E = H.Escala(ALTURA, AY)

J = {
    'hips': (0, -0.06, 0.50), 'spine': (0, -0.06, 0.565), 'spine1': (0, -0.065, 0.64), 'spine2': (0, -0.065, 0.72),
    'neck0': (0, -0.07, 0.835), 'neck1': (0, -0.085, 0.87), 'headtop': (0, -0.09, 0.99),
    'clav': (0.04, -0.07, 0.80), 'sh': (0.150, -0.06, 0.775), 'el': (0.192, -0.065, 0.625), 'wr': (0.215, -0.075, 0.50), 'hand': (0.223, -0.085, 0.445),
    'hip': (0.078, -0.05, 0.445), 'knee': (0.108, -0.055, 0.255), 'ankle': (0.13, -0.045, 0.068), 'ball': (0.135, -0.125, 0.02), 'toe': (0.138, -0.185, 0.005),
}
EXTRAS = [
    ('Hair1', [(0, -0.07, 0.93), (0, -0.06, 0.995)], 'Head'),
    ('BackHair*', [(0, 0.02, 0.84), (0, 0.11, 0.66), (0, 0.15, 0.46), (0, 0.16, 0.26)], 'Spine2'),
    ('SkirtF*', [(0, -0.125, 0.52), (0, -0.13, 0.44), (0, -0.13, 0.36), (0, -0.13, 0.27)], 'Hips'),
    ('SkirtB*', [(0, 0.03, 0.53), (0, 0.06, 0.47), (0, 0.075, 0.42), (0, 0.08, 0.37)], 'Hips'),
    ('SkirtL*', [(0.13, -0.06, 0.53), (0.15, -0.06, 0.47), (0.16, -0.06, 0.42), (0.17, -0.06, 0.37)], 'Hips'),
    ('SkirtR*', [(-0.13, -0.06, 0.53), (-0.15, -0.06, 0.47), (-0.16, -0.06, 0.42), (-0.17, -0.06, 0.37)], 'Hips'),
]
SOCKETS = {
    'socket_hand_r': ((-0.223, -0.085, 0.445), (-0.223, -0.085, 0.425), 'RightHand'),
    'socket_hand_l': ((0.223, -0.085, 0.445), (0.223, -0.085, 0.425), 'LeftHand'),
    'socket_back': ((0, 0.06, 0.62), (0, 0.06, 0.67), 'Spine2'),
    'socket_head': ((0, -0.09, 0.99), (0, -0.09, 1.01), 'Head'),
}

def _dseg(p, a, b):
    import numpy as np
    p, a, b = np.array(p), np.array(a), np.array(b); ab = b - a
    t = max(0.0, min(1.0, float(np.dot(p - a, ab) / np.dot(ab, ab)))); return float(np.linalg.norm(p - (a + t * ab)))

UPPER = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck'] + [p + n for p in ('Left', 'Right') for n in ('Shoulder', 'Arm')]
def classificar(raw, cor):
    out = []
    for (x, y, z), (r, g, b) in zip(raw, cor):
        ax = abs(x)
        vermelho = r > g + 0.15
        if z > 0.83 and ax < 0.095 and y < -0.005: c = 'topo' if z > 0.955 else 'cabeca'
        elif z > 0.83 and ax < 0.075: c = 'cabeca'                      # nuca e cabelo de trás
        elif ax < 0.24 and z < 0.86 and ((y > 0.012 and z >= 0.56) or (y > 0.075 and z > 0.24)): c = 'capa'    # capa de pele nas costas (embaixo, só a que fica longe das pernas)
        elif x < -0.215 and 0.24 < z < 0.80 and y > -0.06 and not (0.40 < z < 0.64 and y < -0.02): c = 'capa'   # a capa caída no ombro direito
        elif ax > 0.12 and 0.40 < z < 0.84 and (z > 0.64 or _dseg((ax, y, z), J['el'], J['hand']) < 0.052): c = 'mao' if z < 0.495 else 'braco'
        elif 0.26 < z < 0.56 and ((ax < 0.065 and y < -0.085) or (ax < 0.17 and y < -0.135 and z > 0.36)): c = 'tanga'   # tanga, crânio e cabos pendurados na frente
        elif z < 0.40 and ax < 0.23 and -0.22 < y < 0.06: c = 'perna'
        elif z < 0.56: c = 'cintura'
        elif z > 0.79 and ax > 0.075: c = 'ombro'                        # gola de pelo e ombreira
        else: c = 'tronco'
        out.append(c)
    return out

def lado(nomes):
    return lambda p: [('Left' if p.x > 0 else 'Right') + n for n in nomes]
def cand_cintura(p):
    s = 'L' if p.x > 0 else 'R'
    return ['Hips', 'Spine'] + [f'Skirt{s}{i}' for i in (1, 2, 3)] + [f'SkirtB{i}' for i in (1, 2, 3)]
CAND = {
    'cabeca': ['Head', 'Neck'], 'topo': ['Head', 'Hair1'], 'capa': ['Spine2', 'Spine1', 'BackHair1', 'BackHair2', 'BackHair3'],
    'mao': lado(['ForeArm', 'Hand']), 'braco': lado(['Shoulder', 'Arm', 'ForeArm', 'Hand']),
    'perna': lado(['UpLeg', 'Leg', 'Foot', 'ToeBase']), 'tanga': ['Hips', 'Spine', 'SkirtF1', 'SkirtF2', 'SkirtF3'],
    'cintura': cand_cintura, 'ombro': lado(['Shoulder', 'Arm']) , 'tronco': UPPER,
}
SIG = {'capa': 0.08, 'tronco': 0.05, 'cintura': 0.06, 'tanga': 0.06, 'braco': 0.05, 'ombro': 0.06}
BIAS = {'Head': 0.7, 'Spine2': 1.25, 'Spine1': 1.4, 'Hips': 1.2}

# ---------------------------------------------------------------- andar e corrida novos
TAU = 2 * math.pi
sn = lambda t: math.sin(TAU * t); cs = lambda t: math.cos(TAU * t)
def pose_move(t, run=False):
    """passada pesada de orc grande: o corpo desce logo depois de cada contato e sobe na passagem; quadril vai para o
    lado da perna de apoio e gira com as pernas; ombros e tronco giram ao contrário com atraso; braços grossos
    balançam afastados do corpo; a capa de pele vai atrás e ondula com atraso."""
    P = Pose()
    stride = 36 if run else 25; knee_max = 88 if run else 55; lift = 16 if run else 9; push = 22 if run else 15
    lean = -12 if run else -3
    for s, off in ((1, 0.0), (-1, 0.5)):
        a, k, f, toe = H.perna((t + off) % 1.0, stride, knee_max, lift, push, absorb=12 if run else 15)
        P.side(s, 'UpLeg', (X, a), (Y, -2.5 * s)); P.side(s, 'Leg', (X, k)); P.side(s, 'Foot', (X, f)); P.side(s, 'ToeBase', (X, toe))
    bounce = 0.5 + 0.5 * cs(2 * t - 0.14)
    P.move('Hips', (0.016 * sn(t - 0.1), 0.0, -(0.045 if run else 0.026) * bounce))
    P.add('Hips', (Z, 7 * cs(t)), (Y, 4 * sn(t)), (X, lean * 0.4 - 1.5 * bounce))
    P.add('Spine', (Z, -4 * cs(t - 0.04)), (X, lean * 0.25 + 1.0 * bounce), (Y, -1.8 * sn(t - 0.04)))
    P.add('Spine1', (Z, -4 * cs(t - 0.07)), (X, lean * 0.2 + 0.7 * bounce), (Y, -1.0 * sn(t - 0.07)))
    P.add('Spine2', (Z, -3.5 * cs(t - 0.1)), (X, lean * 0.15 + 0.5 * bounce))
    for s in (1, -1): P.side(s, 'Shoulder', (X, 3 * s * cs(t - 0.08)), (Y, -1.5 * bounce))
    P.add('Neck', (Z, 3 * cs(t - 0.12)), (X, -lean * 0.3)); P.add('Head', (Z, 3.2 * cs(t - 0.14)), (X, -lean * 0.4 - 1.2 * bounce), (Y, -1.0 * sn(t - 0.12)))
    aw = 30 if run else 20
    swL = aw * cs(t - 0.07); swR = -aw * cs(t - 0.07)
    elL = (-55 if run else -22) - 12 * max(0, -cs(t - 0.16)); elR = (-55 if run else -22) - 12 * max(0, cs(t - 0.16))
    G.arms(P, swing=(swL - 4, swR - 4), elbow=(elL, elR), out=(8 + 2 * bounce, 8 + 2 * bounce), hand=(-3 + 4 * cs(t - 0.22), -3 - 4 * cs(t - 0.22)))
    lag = [H.perna((t - 0.07 + off) % 1.0, stride, knee_max, lift, push)[0] for off in (0.0, 0.5)]
    front = max(0.0, -lag[0], -lag[1]); back = max(0.0, lag[0], lag[1])
    G.flaps(P, f=3 + front * 0.6, b=(6 if run else 2) + back * 0.4, l=-lag[0] * 0.3 + 2 * bounce, r=-lag[1] * 0.3 + 2 * bounce, wave=3 * cs(2 * t - 0.3))
    # capa de pele (ossos BackHair): abre atrás com a velocidade e ondula com o quique, cada osso mais atrasado
    for i in (1, 2, 3):
        P.add(f'BackHair{i}', (X, (14 if run else 4) * (0.5 + 0.25 * i) + (5 if run else 2.5) * cs(2 * t - 0.2 - 0.1 * i) * (0.6 + 0.3 * i)),
              (Z, 2.0 * sn(t - 0.1 * i)))
    P.add('Hair1', (X, 3 * sn(2 * t - 0.2)))
    return P

def win(t, a, b): return H.sm((t - a) / (b - a))
def pose_attack(t):
    """soco cruzado com o punho esquerdo (o direito fica guardado sob a capa de pele): o peso recua e o tronco gira
    para trás, o braço sobe armado; explode girando o quadril e o ombro, o punho vai à frente e um pouco para dentro;
    o corpo acompanha com o passo da perna esquerda e volta à guarda."""
    P = Pose()
    wind = win(t, 0.0, 0.3) * (1 - win(t, 0.34, 0.44))
    hit = win(t, 0.34, 0.46) * (1 - win(t, 0.70, 1.0))
    P.move('Hips', (0, 0.05 * wind - 0.10 * hit, -0.035 * wind - 0.03 * hit))
    P.add('Hips', (Z, 14 * wind - 18 * hit), (X, -3 * wind + 5 * hit))
    P.add('Spine', (Z, 6 * wind - 8 * hit), (X, -3 * wind + 5 * hit))
    P.add('Spine1', (Z, 8 * wind - 12 * hit), (X, -4 * wind + 7 * hit)); P.add('Spine2', (Z, 6 * wind - 9 * hit), (X, -3 * wind + 5 * hit))
    P.add('Neck', (Z, -8 * wind + 10 * hit)); P.add('Head', (Z, -8 * wind + 10 * hit), (X, -2 * wind + 4 * hit))
    # braço esquerdo: arma atrás e no alto, depois soco à frente e para dentro
    P.side(1, 'Shoulder', (X, 6 * wind - 8 * hit))
    P.side(1, 'Arm', (X, 25 * wind - 78 * hit), (Y, 30 * wind + 12 * hit), (Z, -10 * hit))
    P.side(1, 'ForeArm', (X, -95 * wind - 15 * hit), (Z, 20 * wind))
    P.side(1, 'Hand', (X, -10 * wind))
    # braço direito em guarda junto ao peito
    P.side(-1, 'Arm', (X, -20 * (wind + hit)), (Y, 6 * (wind + hit))); P.side(-1, 'ForeArm', (X, -70 * (wind + hit)))
    for s in (1, -1):
        P.side(s, 'HandFingers1', (X, -70)); P.side(s, 'HandFingers2', (X, -70)); P.side(s, 'HandIndex1', (X, -65)); P.side(s, 'HandIndex2', (X, -65))
    P.side(1, 'UpLeg', (X, 6 * wind - 24 * hit)); P.side(1, 'Leg', (X, 12 * wind + 20 * hit)); P.side(1, 'Foot', (X, -6 * wind + 4 * hit))
    P.side(-1, 'UpLeg', (X, -6 * wind + 14 * hit)); P.side(-1, 'Leg', (X, 14 * wind + 6 * hit))
    G.flaps(P, f=-3 * wind + 6 * hit, b=4 * wind + 6 * hit, wave=3 * hit)
    for i in (1, 2, 3): P.add(f'BackHair{i}', (X, (3 * wind + 10 * hit) * (0.5 + 0.25 * i)))
    return P

# ---------------------------------------------------------------- 1.3: mais golpes (alternam no jogo) e golpe em fúria
# Eixos (espaço do esqueleto): X negativo = braço para a frente; Z depois do X varre na horizontal (com side():
# negativo = para dentro). Ghult'ok tem peso: antecipação longa, golpe curto, parada seca.
def _fases(t, a0, a1, h0, h1, r0, r1):
    wind = H.sm((t - a0) / (a1 - a0)) * (1 - H.sm((t - h0) / (h1 - h0)))
    hit = H.sm((t - h0) / (h1 - h0)) * (1 - H.sm((t - r0) / (r1 - r0)))
    return wind, hit

def _punhos(P):
    for s in (1, -1):
        P.side(s, 'HandFingers1', (X, -70)); P.side(s, 'HandFingers2', (X, -70)); P.side(s, 'HandIndex1', (X, -65)); P.side(s, 'HandIndex2', (X, -65))

def pose_attack2(t):
    """gancho de baixo para cima com o punho direito: afunda e gira para a direita (o braço sai de baixo da capa),
    explode subindo e girando o quadril para a esquerda; o punho sobe à frente do queixo do alvo."""
    P = Pose(); wind, hit = _fases(t, 0.0, 0.32, 0.32, 0.44, 0.70, 1.0)
    P.move('Hips', (0, 0.03 * wind - 0.06 * hit, -0.05 * wind + 0.01 * hit))
    P.add('Hips', (Z, -14 * wind + 16 * hit), (X, 4 * wind - 2 * hit))
    P.add('Spine', (Z, -6 * wind + 7 * hit), (X, 3 * wind - 4 * hit))
    P.add('Spine1', (Z, -8 * wind + 10 * hit), (X, 4 * wind - 6 * hit)); P.add('Spine2', (Z, -5 * wind + 7 * hit), (X, 3 * wind - 4 * hit))
    P.add('Neck', (Z, 8 * wind - 8 * hit)); P.add('Head', (Z, 8 * wind - 10 * hit), (X, 3 * wind - 4 * hit))
    P.side(-1, 'Shoulder', (X, -4 * wind - 6 * hit))
    P.side(-1, 'Arm', (X, 18 * wind - 58 * hit), (Z, -4 * wind - 26 * hit))
    P.side(-1, 'ForeArm', (X, -70 * wind - 78 * hit))
    P.side(-1, 'Hand', (X, 8 * wind - 10 * hit))
    P.side(1, 'Arm', (X, -25 * (wind + hit)), (Y, 6 * (wind + hit))); P.side(1, 'ForeArm', (X, -75 * (wind + hit)))   # guarda
    _punhos(P)
    for s in (1, -1):
        P.side(s, 'UpLeg', (X, -14 * wind + 4 * hit)); P.side(s, 'Leg', (X, 26 * wind - 6 * hit)); P.side(s, 'Foot', (X, -10 * wind + 2 * hit))
    G.flaps(P, f=-4 * wind + 7 * hit, b=5 * wind + 4 * hit, wave=3 * hit)
    for i in (1, 2, 3): P.add(f'BackHair{i}', (X, (6 * wind + 8 * hit) * (0.5 + 0.25 * i)))
    return P

def pose_attack3(t):
    """agarra e dá cabeçada: as duas mãos vão à frente agarrar, o tronco e a cabeça vão para trás bem longe, e
    tudo volta de uma vez para a frente (o golpe do Ghult'ok antigo, agora com os braços puxando)."""
    P = Pose(); wind, hit = _fases(t, 0.0, 0.38, 0.38, 0.47, 0.72, 1.0)
    P.move('Hips', (0, 0.04 * wind - 0.08 * hit, -0.02 * wind - 0.02 * hit))
    for n, a, b in (('Spine', -6, 9), ('Spine1', -8, 12), ('Spine2', -6, 9)): P.add(n, (X, a * wind + b * hit))
    P.add('Neck', (X, -14 * wind + 16 * hit)); P.add('Head', (X, -12 * wind + 18 * hit))
    for s in (1, -1):
        P.side(s, 'Arm', (X, -62 * wind - 40 * hit), (Z, -10 * wind - 18 * hit))
        P.side(s, 'ForeArm', (X, -35 * wind - 85 * hit))
        P.side(s, 'Hand', (X, -10 * wind + 10 * hit))
        P.side(s, 'HandFingers1', (X, -30 * wind - 70 * hit)); P.side(s, 'HandFingers2', (X, -30 * wind - 70 * hit))
        P.side(s, 'HandIndex1', (X, -25 * wind - 65 * hit)); P.side(s, 'HandIndex2', (X, -25 * wind - 65 * hit))
    P.side(1, 'UpLeg', (X, 4 * wind - 20 * hit)); P.side(1, 'Leg', (X, 8 * wind + 18 * hit))
    P.side(-1, 'UpLeg', (X, -4 * wind + 12 * hit)); P.side(-1, 'Leg', (X, 10 * wind + 4 * hit))
    G.flaps(P, f=-4 * wind + 8 * hit, b=6 * wind + 5 * hit, wave=3 * hit)
    for i in (1, 2, 3): P.add(f'BackHair{i}', (X, (-4 * wind + 14 * hit) * (0.5 + 0.25 * i)))
    P.add('Hair1', (X, -6 * wind + 8 * hit))
    return P

def pose_attack_furia(t):
    """golpe em fúria: ergue os dois punhos juntos bem acima da cabeça (antecipação longa, o corpo arqueia para
    trás), desce com tudo à frente, afunda a base e para seco; um tremor curto no fim da pancada."""
    P = Pose(); wind, hit = _fases(t, 0.0, 0.46, 0.46, 0.54, 0.80, 1.0)
    trem = math.sin(TAU * 9 * t) * math.exp(-((t - 0.58) / 0.05) ** 2) * 2.0
    P.move('Hips', (0, 0.02 * wind - 0.07 * hit, 0.02 * wind - 0.14 * hit))
    for n, a, b in (('Spine', -6, 12), ('Spine1', -8, 16), ('Spine2', -7, 12)): P.add(n, (X, a * wind + b * hit + trem * 0.5))
    P.add('Neck', (X, -6 * wind + 6 * hit)); P.add('Head', (X, -8 * wind + 4 * hit + trem))
    for s in (1, -1):
        P.side(s, 'Shoulder', (X, -6 * wind + 4 * hit))
        P.side(s, 'Arm', (X, -150 * wind - 55 * hit), (Z, -22 * wind - 24 * hit))
        P.side(s, 'ForeArm', (X, -70 * wind - 20 * hit))
        P.side(s, 'Hand', (X, 15 * wind - 10 * hit))
        P.side(s, 'UpLeg', (X, -6 * wind - 42 * hit), (Y, 4 * hit)); P.side(s, 'Leg', (X, 10 * wind + 70 * hit)); P.side(s, 'Foot', (X, -4 * wind - 28 * hit))
    _punhos(P)
    G.flaps(P, f=-6 * wind + 10 * hit, b=6 * wind + 10 * hit, wave=4 * hit)
    for i in (1, 2, 3): P.add(f'BackHair{i}', (X, (-6 * wind + 18 * hit) * (0.5 + 0.25 * i)))
    P.add('Hair1', (X, -8 * wind + 10 * hit))
    return P

def animar(arm):
    bpy.context.scene.render.fps = H.FPS
    H.gravar(arm, 'idle', G.pose_idle, 120)
    H.gravar(arm, 'walk', lambda t: pose_move(t, False), 30)
    H.gravar(arm, 'run', lambda t: pose_move(t, True), 20)
    H.gravar(arm, 'attack', pose_attack, 28, loop=False)
    H.gravar(arm, 'attack2', pose_attack2, 26, loop=False)         # 1.3: os três se alternam no jogo
    H.gravar(arm, 'attack3', pose_attack3, 28, loop=False)
    H.gravar(arm, 'attack_furia', pose_attack_furia, 40, loop=False)
    H.gravar(arm, 'cast', G.pose_cast, 48, loop=False)
    H.gravar(arm, 'hit', G.pose_hit, 18, loop=False)
    H.gravar(arm, 'death', G.pose_death, 50, loop=False)
    H.gravar_nado(arm, E, J)                     # v44: nadando e boiando

def ilhas(obj):
    """índice da peça solta (ilha de malha ligada) de cada vértice, e o tamanho de cada peça."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
    il = [-1] * len(bm.verts); n = []
    for v in bm.verts:
        if il[v.index] >= 0: continue
        st = [v]; il[v.index] = len(n); c = 0
        while st:
            a = st.pop(); c += 1
            for e in a.link_edges:
                o = e.other_vert(a)
                if il[o.index] < 0: il[o.index] = len(n); st.append(o)
        n.append(c)
    bm.free()
    return il, n

def corrigir_bracos(raw, cls, il, tam):
    """1.3: o lado de fora das braçadeiras ficava longe demais do osso e ia para a cintura ou o tronco (a braçadeira
    esquerda rasgava quando o braço subia), as fivelas soltas ficavam meio braço, meio tronco, e a ponta do pelo da
    cintura junto ao punho ia para a mão. Agora:
      - peça pequena (fivela, tira) cujo centro está no braço: a peça inteira é braço;
      - peça grande que não é o corpo (tanga e pelo da cintura): nada nela é braço;
      - no corpo, o que está mais para fora que a cintura (|x| > 0,185) e perto do braço é braço (a capa caída no
        ombro direito continua capa)."""
    import numpy as np
    P = np.array(raw); corpo = int(np.argmax(tam)); out = list(cls)
    def dbraco(p):
        s = 1 if p[0] > 0 else -1
        el = (J['el'][0] * s,) + J['el'][1:]; hd = (J['hand'][0] * s,) + J['hand'][1:]; sh = (J['sh'][0] * s,) + J['sh'][1:]
        return min(_dseg(p, el, hd), _dseg(p, sh, el))
    parte = lambda z: 'mao' if z < 0.495 else 'braco'
    fora = lambda p: 'cintura' if p[2] < 0.56 else 'tronco'
    centros = {}
    for i, k in enumerate(il): centros.setdefault(k, []).append(i)
    mud = 0
    for k, vs in centros.items():
        c = P[vs].mean(0)
        if k != corpo and tam[k] < 200 and abs(c[0]) > 0.12 and 0.40 < c[2] < 0.84 and dbraco(c) < 0.07:
            for i in vs:
                if out[i] != parte(c[2]): out[i] = parte(c[2]); mud += 1
        elif k != corpo and tam[k] >= 200:
            for i in vs:
                if out[i] in ('mao', 'braco'): out[i] = fora(raw[i]); mud += 1
        elif k == corpo:
            for i in vs:
                x, y, z = raw[i]
                if out[i] in ('cintura', 'tronco') and abs(x) > 0.185 and 0.40 < z < 0.84 and dbraco(raw[i]) < 0.09:
                    out[i] = parte(z); mud += 1
    print('braços corrigidos (1.3):', mud, 'vértices')
    return out

# ---------------------------------------------------------------- acabamento de textura (1.3)
def _cor(px, Hs, ctx):
    """abre os valores: pele e couro estavam escuros demais para o rosto ler no celular. Sobe os escuros e meios-tons
    (curva tipo gama 0,8, que some acima de 0,85), um pouco mais no rosto; o cabelo sobe menos, para ficar escuro."""
    h, s, v = Hs
    rosto = A.borrar(ctx['regiao'](['cabeca', 'topo']).astype(np.float32), 8)
    g = 0.8 - 0.08 * rosto
    v2 = np.where(v < 0.85, v ** g * (1 - np.clip((v - 0.7) / 0.15, 0, 1)) + v * np.clip((v - 0.7) / 0.15, 0, 1), v)
    s2 = s * (1 - 0.06 * rosto)
    return A.de_hsv(h, s2, np.clip(v2, 0, 1))

def _classes(px, Hs, ctx):
    h, s, v = Hs
    cab = ctx['regiao'](['cabeca', 'topo'])
    vermelho = ((h < 12) | (h > 340)) & (s > 0.6)
    cabelo = cab & (v < 0.36) & ~vermelho
    metal = (s < 0.2) & (v > 0.35)
    pelo = ~cab & (v > 0.66) & (s < 0.5) & (h > 18) & (h < 42)
    couro = (v < 0.5) & ~cabelo & ~vermelho & ~metal
    pele = ~pelo & ~couro & ~cabelo & ~vermelho & ~metal & (h > 4) & (h < 30) & (s > 0.28)
    return {'pele': pele, 'metal': metal, 'cabelo': cabelo, 'pelo': pelo, 'tecido': vermelho, 'couro': couro}

RELEVO = {'couro': 0.9, 'pelo': 1.0, 'tecido': 0.5, 'metal': 0.6, 'cabelo': 0.8, 'pele': 0.2, 'resto': 0.5}

def main(qa=False):
    obj = H.importar(SRC, 'ghultok')
    raw = [tuple(v.co) for v in obj.data.vertices]
    il, tam = ilhas(obj)
    cls = corrigir_bracos(raw, classificar(raw, H.cores_por_vertice(obj) ** (1 / 2.2)), il, tam)
    n, forca = H.soltar(obj, cls, {'mao', 'braco'})            # braços soltos da capa de pele e da cintura
    raw = [tuple(v.co) for v in obj.data.vertices]
    cls = classificar(raw, H.cores_por_vertice(obj) ** (1 / 2.2))
    def fora(i):
        x, y, z = raw[i]
        return 'capa' if y > 0.012 else ('cintura' if z < 0.56 else 'tronco')
    cls = H.aplicar_forca(cls, forca, {'mao', 'braco'}, fora)
    for v in obj.data.vertices: v.co = E(*v.co)
    obj.data.update()
    print('faces soltas:', n, '| partes:', {c: cls.count(c) for c in set(cls)})
    arm = H.construir_rig('ghultok_rig', E, J, EXTRAS, dedo=0.03, sockets=SOCKETS)
    H.marcar_partes(obj, cls)
    H.pesos(obj, arm, cls, CAND, SIG, BIAS)
    H.suavizar(obj, cls, radius=0.05)
    H.suavizar_malha(obj, iters=4)
    lib.bind(obj, arm)
    H.material_jogo(obj, 'ghultok')
    A.normais(obj, cls)                                          # só une as normais nas costuras da UV
    A.acabar(obj, arm, 'ghultok', cls=cls, cor=_cor, classes=_classes, relevo=RELEVO)
    animar(arm)
    print('triângulos', lib.tri_count(obj))
    H.exportar(obj, arm, os.path.join(OUT, 'char_ghultok.glb'), os.path.join(H.ROOT, 'fontes', 'blender', 'ghultok_v2_rig.blend'))
    import gestos as GE                      # 1.4: gestos das magias, num GLB à parte
    GE.gravar(arm, 'Ghultok', OUT, 'char_ghultok_gestos.glb', [('ghultok_furia', GE.ghultok_furia, 48, 0.5, 'corpo')])
    if qa:
        H.vistas(obj, arm, '/tmp/qa_ghultok.png', frames=[('attack2', 9), ('attack2', 13), ('attack3', 11), ('attack3', 14), ('attack_furia', 19), ('attack_furia', 23), ('attack_furia', 30)])

if __name__ == '__main__':
    main(qa='qa' in sys.argv)
