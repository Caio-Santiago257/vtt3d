"""Guy (halfling clérigo), modelo novo: esqueleto, pesos, animações e exportação.

Entrada: fontes/recebidos/guy_v2_recebido.glb (o GLB enviado; não é alterado).
Saída:   public/assets/characters/guy/char_guy.glb (troca o modelo antigo; o antigo continua no histórico do git)

O modelo novo é uma peça só (13 mil triângulos): cabelo com topete, óculos, capa branca com capuz caído nas costas,
túnica azul com tabardo branco, cinto com livros e frasco, calça bufante e botas.
Ossos extras com os nomes do Guy antigo, para as animações antigas servirem:
  Hair1-2 (topete), Hood1-2 (capuz), SkirtF1-3 (tabardo da frente), SkirtB1-3 (capa atrás), SkirtL/R1-3 (capa dos lados).
A capa pende dos ombros (pai Spine2), não do quadril como o manto antigo.
Andar e corrida novos: passo curto de halfling com quique, a capa balança atrás com atraso.
Rodar: python3 fontes/blender/guy_v2_rig.py [-- qa]
"""
import math, os, sys
import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import heroi_v2 as H
import acabamento as A
from heroi_v2 import X, Y, Z
from kaira import Pose
import guy_2_rig as G          # idle, magia, ataque, dano e morte do Guy antigo (mesmos nomes de ossos)

SRC = os.path.join(H.ROOT, 'fontes', 'recebidos', 'guy_v2_recebido.glb')
OUT = os.path.join(H.ROOT, 'public', 'assets', 'characters', 'guy')
ALTURA = 1.0
AY = -0.06
E = H.Escala(ALTURA, AY)

J = {
    'hips': (0, -0.06, 0.40), 'spine': (0, -0.06, 0.47), 'spine1': (0, -0.06, 0.55), 'spine2': (0, -0.06, 0.63),
    'neck0': (0, -0.05, 0.745), 'neck1': (0, -0.05, 0.785), 'headtop': (0, -0.05, 0.965),
    'clav': (0.025, -0.06, 0.70), 'sh': (0.095, -0.06, 0.69), 'el': (0.135, -0.07, 0.565), 'wr': (0.158, -0.09, 0.47), 'hand': (0.165, -0.105, 0.415),
    'hip': (0.055, -0.05, 0.33), 'knee': (0.08, -0.065, 0.19), 'ankle': (0.10, -0.045, 0.062), 'ball': (0.10, -0.11, 0.02), 'toe': (0.10, -0.165, 0.005),
}
EXTRAS = [
    ('Hair*', [(0, -0.06, 0.925), (0, -0.08, 0.965), (-0.02, -0.10, 1.0)], 'Head'),
    ('Hood*', [(0, 0.02, 0.775), (0, 0.045, 0.70), (0, 0.035, 0.62)], 'Spine2'),
    ('SkirtF*', [(0, -0.115, 0.56), (0, -0.125, 0.47), (0, -0.13, 0.37), (0, -0.13, 0.27)], 'Hips'),
    ('SkirtB*', [(0, 0.02, 0.67), (0, 0.07, 0.49), (0, 0.12, 0.30), (0, 0.17, 0.10)], 'Spine2'),
    ('SkirtL*', [(0.12, -0.05, 0.665), (0.17, -0.04, 0.47), (0.22, -0.03, 0.29), (0.27, -0.01, 0.10)], 'Spine2'),
    ('SkirtR*', [(-0.12, -0.05, 0.665), (-0.17, -0.04, 0.47), (-0.22, -0.03, 0.29), (-0.27, -0.01, 0.10)], 'Spine2'),
]
SOCKETS = {
    'socket_hand_r': ((-0.165, -0.105, 0.415), (-0.165, -0.105, 0.385), 'RightHand'),
    'socket_hand_l': ((0.165, -0.105, 0.415), (0.165, -0.105, 0.385), 'LeftHand'),
    'socket_back': ((0, 0.0, 0.58), (0, 0.0, 0.65), 'Spine2'),
    'socket_head': ((0, -0.05, 0.965), (0, -0.05, 0.995), 'Head'),
}

UPPER = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck'] + [p + n for p in ('Left', 'Right') for n in ('Shoulder', 'Arm')]
def classificar(raw, cor):
    out = []
    for (x, y, z), (r, g, b) in zip(raw, cor):
        ax = abs(x); pele = r > 0.85 and r - b > 0.12 and g - b < 0.11 and r - g > 0.07
        azul = b > r + 0.05; claro = min(r, g, b) > 0.62 or (r > 0.8 and g > 0.7)   # capa branca/dourada
        bota = not claro and not azul
        if z > 0.935 and y < -0.03 and ax < 0.06: c = 'topete'
        elif z >= 0.79: c = 'cabeca'
        elif y > -0.005 and 0.60 < z and ax < 0.125: c = 'capuz'
        elif z >= 0.745 and ax < 0.09: c = 'cabeca'          # pescoço e gola
        elif z < 0.32 and ax < 0.16 and -0.2 < y < 0.04 and azul: c = 'perna'
        elif z < 0.17 and abs(ax - 0.10) < 0.066 and -0.20 < y < 0.035: c = 'perna'   # botas
        elif pele and ax > 0.12 and 0.36 < z < 0.50: c = 'mao'
        elif y < -0.075 and 0.41 < z < 0.61 and ax < 0.145: c = 'cinto'            # cinto, livros e frasco
        elif y < -0.095 and ax < 0.075 and 0.26 < z < 0.60: c = 'tabardo'
        elif ax < 0.115 and z >= 0.40: c = 'tronco'
        elif 0.10 <= ax <= 0.20 and 0.45 < z < 0.72 and y < 0.02: c = 'manga'
        else: c = 'capa'
        out.append(c)
    return out

def cand_capa(p):
    s = 'L' if p.x > 0 else 'R'
    return ['Spine2', 'Spine1', 'Hips', 'LeftShoulder', 'RightShoulder'] + [f'Skirt{t}{i}' for t in ('B', s) for i in (1, 2, 3)]
def cand_perna(p):
    S = 'Left' if p.x > 0 else 'Right'
    return [S + 'UpLeg', S + 'Leg', S + 'Foot', S + 'ToeBase']
def cand_lado(nomes):
    return lambda p: [('Left' if p.x > 0 else 'Right') + n for n in nomes]
CAND = {
    'cabeca': ['Head', 'Neck'], 'topete': ['Head', 'Hair1', 'Hair2'], 'capuz': ['Spine2', 'Hood1', 'Hood2'],
    'perna': cand_perna, 'mao': cand_lado(['ForeArm', 'Hand']), 'manga': cand_lado(['Shoulder', 'Arm', 'ForeArm', 'Hand']),
    'tabardo': ['Hips', 'Spine', 'SkirtF1', 'SkirtF2', 'SkirtF3'], 'cinto': ['Hips', 'Spine'], 'tronco': UPPER, 'capa': cand_capa,
}
SIG = {'capa': 0.05, 'tronco': 0.025, 'capuz': 0.04, 'tabardo': 0.04, 'manga': 0.03}
BIAS = {'Head': 0.7, 'Hips': 1.3, 'Spine2': 1.1, 'LeftShoulder': 1.6, 'RightShoulder': 1.6}

# ---------------------------------------------------------------- andar e corrida novos
TAU = 2 * math.pi
sn = lambda t: math.sin(TAU * t); cs = lambda t: math.cos(TAU * t)
def pose_move(t, run=False):
    """passo curto e rápido de halfling, com quique; a capa vai atrás com atraso, o tabardo bate nas coxas."""
    P = Pose()
    stride = 36 if run else 28; knee_max = 90 if run else 62; lift = 20 if run else 12; push = 24 if run else 18
    lean = -11 if run else -4
    for s, off in ((1, 0.0), (-1, 0.5)):
        a, k, f, toe = H.perna((t + off) % 1.0, stride, knee_max, lift, push, absorb=14)
        P.side(s, 'UpLeg', (X, a), (Y, -3 * s)); P.side(s, 'Leg', (X, k)); P.side(s, 'Foot', (X, f)); P.side(s, 'ToeBase', (X, toe))
    bounce = 0.5 + 0.5 * cs(2 * t - 0.12)
    P.move('Hips', (0.005 * sn(t - 0.1), 0.0, -(0.02 if run else 0.012) * bounce))
    P.add('Hips', (Z, 8 * cs(t)), (Y, 3.5 * sn(t)), (X, lean * 0.5 - 2 * bounce))
    P.add('Spine', (Z, -4.5 * cs(t - 0.03)), (X, lean * 0.25 + 1.2 * bounce), (Y, -2 * sn(t - 0.04)))
    P.add('Spine1', (Z, -3.5 * cs(t - 0.06)), (X, lean * 0.2 + 1.0 * bounce))
    P.add('Spine2', (Z, -3 * cs(t - 0.08)), (X, lean * 0.15 + 0.8 * bounce))
    P.add('Neck', (Z, 2.5 * cs(t - 0.1)), (X, -lean * 0.3)); P.add('Head', (Z, 2.5 * cs(t - 0.12)), (X, -lean * 0.45 - 1.5 * bounce), (Y, -1.5 * sn(t - 0.1)))
    for s in (1, -1): P.side(s, 'Shoulder', (X, 2 * s * cs(t - 0.05)), (Y, -1.2 * bounce))
    # braços dentro da capa: balanço curto, cotovelo e mão atrasados
    aw = 26 if run else 14
    swL = aw * cs(t - 0.06); swR = -aw * cs(t - 0.06)
    elL = (-60 if run else -22) - 10 * max(0, -cs(t - 0.14)); elR = (-60 if run else -22) - 10 * max(0, cs(t - 0.14))
    G.arms(P, low=0, swing=(swL - 3, swR - 3), elbow=(elL, elR), out=(4 + 2 * bounce, 4 + 2 * bounce), hand=(-4 + 4 * cs(t - 0.2), -4 - 4 * cs(t - 0.2)))
    # capa: atrás abre com a velocidade e ondula; os lados seguem os braços; o tabardo segue as coxas com atraso
    lag = [H.perna((t - 0.07 + off) % 1.0, stride, knee_max, lift, push)[0] for off in (0.0, 0.5)]
    front = max(0.0, -lag[0], -lag[1])
    for i in (1, 2, 3):
        k = (0.45, 0.8, 1.0)[i - 1]; w = (4 if run else 2.5) * cs(2 * t - 0.25 - 0.08 * i) * (i - 1) * 0.6
        P.add(f'SkirtF{i}', (X, -(2 + front * 0.7) * k))
        P.add(f'SkirtB{i}', (X, ((16 if run else 6) + 3 * bounce) * k + w))
        P.add(f'SkirtL{i}', (X, (swL * 0.25 + (6 if run else 2)) * k * 0.6 + w * 0.5), (Y, (3 + 2 * bounce) * k))
        P.add(f'SkirtR{i}', (X, (swR * 0.25 + (6 if run else 2)) * k * 0.6 + w * 0.5), (Y, -(3 + 2 * bounce) * k))
    G.hood(P, t, base=10 if run else 4, amp=4 if run else 2.5, freq=2)
    G.hair(P, t, base=-8 if run else -4, amp=9 if run else 6, freq=2, lag=0.16)
    return P

def animar(arm):
    bpy.context.scene.render.fps = H.FPS
    H.gravar(arm, 'idle', G.pose_idle, 108)
    H.gravar(arm, 'walk', lambda t: pose_move(t, False), 18)
    H.gravar(arm, 'run', lambda t: pose_move(t, True), 13)
    H.gravar(arm, 'cast', G.pose_cast, 42, loop=False)
    H.gravar(arm, 'attack', G.pose_attack, 26, loop=False)
    H.gravar(arm, 'hit', G.pose_hit, 18, loop=False)
    H.gravar(arm, 'death', G.pose_death, 46, loop=False)
    H.gravar_nado(arm, E, J)                     # v44: nadando e boiando

# ---------------------------------------------------------------- acabamento de textura (1.3)
def _cor(px, Hs, ctx):
    """o Guy é o mais bem acabado: só os olhos. A íris castanha ganha cor e contraste (lê melhor atrás dos óculos
    no celular); a pupila escurece um pouco."""
    h, s, v = Hs
    rosto = ctx['regiao'](['cabeca'])
    iris = rosto & (h > 12) & (h < 42) & (s > 0.45) & (v > 0.15) & (v < 0.72)
    w = A.borrar(iris.astype(np.float32), 1)
    s2 = np.clip(s * (1 + 0.18 * w), 0, 1)
    v2 = np.clip(v + w * (v - 0.42) * 0.35, 0, 1)
    return A.de_hsv(h, s2, v2)

def _classes(px, Hs, ctx):
    h, s, v = Hs
    cab = ctx['regiao'](['cabeca', 'topete'])
    metal = (h > 35) & (h < 56) & (s > 0.45) & (v > 0.55)
    cabelo = cab & (h > 188) & (h < 218) & (s > 0.45)
    pele = (h < 30) & (s > 0.2) & (s < 0.5) & (v > 0.8) & ~metal
    couro = (h > 8) & (h < 32) & (v < 0.36) & (s > 0.3)
    tecido = ~metal & ~cabelo & ~pele & ~couro
    return {'pele': pele, 'metal': metal, 'cabelo': cabelo, 'couro': couro, 'tecido': tecido}

RELEVO = {'tecido': 0.45, 'metal': 0.8, 'cabelo': 0.5, 'pele': 0.15, 'couro': 0.8, 'resto': 0.45}

def main(qa=False):
    obj = H.importar(SRC, 'guy')
    raw = [tuple(v.co) for v in obj.data.vertices]
    cls = classificar(raw, H.cores_por_vertice(obj) ** (1 / 2.2))
    n, forca = H.soltar(obj, cls, {'mao'})                      # as mãos encostam na capa: solta para não esticar o pano
    raw = [tuple(v.co) for v in obj.data.vertices]
    cls = classificar(raw, H.cores_por_vertice(obj) ** (1 / 2.2))
    cls = H.aplicar_forca(cls, forca, {'mao'}, lambda i: 'capa')
    for v in obj.data.vertices: v.co = E(*v.co)
    obj.data.update()
    print('faces soltas:', n, '| partes:', {c: cls.count(c) for c in set(cls)})
    arm = H.construir_rig('guy_rig', E, J, EXTRAS, dedo=0.02, sockets=SOCKETS)
    H.marcar_partes(obj, cls)
    H.pesos(obj, arm, cls, CAND, SIG, BIAS)
    H.suavizar(obj, cls, radius=0.025)
    H.suavizar_malha(obj, iters=4)
    lib.bind(obj, arm)
    H.material_jogo(obj, 'guy')
    A.normais(obj, cls)                                          # só une as normais nas costuras da UV
    A.acabar(obj, arm, 'guy', cls=cls, cor=_cor, classes=_classes, relevo=RELEVO, ao=0.35, ao_dist=0.03, ao_classes={'cabelo': 0.25})
    animar(arm)
    print('triângulos', lib.tri_count(obj))
    H.exportar(obj, arm, os.path.join(OUT, 'char_guy.glb'), os.path.join(H.ROOT, 'fontes', 'blender', 'guy_v2_rig.blend'))
    import gestos as GE                      # 1.4: gestos das magias, num GLB à parte
    GE.gravar(arm, 'Guy', OUT, 'char_guy_gestos.glb', [('guy_curar_ferimentos', GE.guy_curar_ferimentos, 36, 0.5, 'tronco'),
                                                        ('guy_chama_do_altar', GE.guy_chama_do_altar, 50, 0.54, 'tronco'),
        ('guy_palavra_curativa', GE.guy_palavra_curativa, 28, 0.5, 'tronco'), ('guy_chama_sagrada', GE.guy_chama_sagrada, 24, 0.5, 'tronco'),
        ('guy_raio_guia', GE.guy_raio_guia, 36, 0.53, 'tronco'), ('guy_bencao', GE.guy_bencao, 36, 0.5, 'tronco'),
        ('guy_guardioes', GE.guy_guardioes, 60, 0.55, 'corpo'), ('guy_arma_espiritual', GE.guy_arma_espiritual, 34, 0.5, 'tronco'),
        ('guy_coluna_chamas', GE.guy_coluna_chamas, 60, 0.54, 'corpo'), ('guy_revivificar', GE.guy_revivificar, 60, 0.55, 'corpo')] + GE.familias('Guy'))   # fase 2: famílias de gestos (níveis B e C)
    if qa:
        H.vistas(obj, arm, '/tmp/qa_guy.png', frames=[('walk', 1), ('walk', 5), ('walk', 10), ('run', 4), ('idle', 30), ('attack', 14), ('cast', 25)])

if __name__ == '__main__':
    main(qa='qa' in sys.argv)
