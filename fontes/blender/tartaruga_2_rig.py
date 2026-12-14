"""Tartaruga-dragão (modelo recebido do Tripo): esqueleto, pesos, animações e exportação.

Entrada: fontes/blender/tartaruga_reduzida.blend (etapa 1: 40 mil triângulos).
Saída:   public/assets/characters/tartaruga_dragao/char_tartaruga_dragao.glb

Skills usadas (blender-skills): blender-director (plano), creature-artist (anatomia de tartaruga marinha:
casco rígido, nadadeiras dianteiras longas que "voam" na água, traseiras de leme, pescoço curto que recolhe),
rigging (cadeias FK, mandíbula, até 4 influências por vértice, casco travado num osso só) e animation
(ciclos sem emenda, sobreposição em onda nas nadadeiras e na cauda, antecipação no sopro e na mordida,
ações no NLA, 30 quadros por segundo, tudo no lugar).

Medidas tiradas das vistas ortográficas do modelo recebido: cabeça para -X, Z para cima, 1 unidade de comprimento.
O modelo final fica com a cabeça para -Y (como os outros monstros), em metros, ~10 m de comprimento.
Clipes: idle (em terra), swim_idle (boiando), swim (nadando), walk (rastejando em terra), cast (sopro de vapor),
attack (mordida), hit, death.
"""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'fontes', 'blender', 'tartaruga_reduzida.blend')
OUT = os.path.join(ROOT, 'public', 'assets', 'characters', 'tartaruga_dragao')
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
TAU = 2 * math.pi; FPS = 30

# ---------------------------------------------------------------- normalização (unidades do modelo recebido -> metros)
CX, CY = 0.02, -0.01     # meio do casco
SCALE = 10.0             # 1 unidade = 10 m de comprimento (Gargantuan, bem maior que o navio de 5 quadrados de boca)
def T(x, y, z):
    """modelo recebido (cabeça -X) -> modelo final (cabeça -Y): gira 90° em Z, centra e escala"""
    return Vector((-(y - CY) * SCALE, (x - CX) * SCALE, z * SCALE))

# ---------------------------------------------------------------- articulações (coordenadas do modelo recebido)
CORE = {'Shell': ((0.03, 0, 0.13), (-0.12, 0, 0.14)), 'Pelvis': ((0.03, 0, 0.12), (0.20, -0.02, 0.09))}
NECK = [(-0.12, 0, 0.14), (-0.23, 0, 0.165), (-0.35, 0, 0.20), (-0.50, -0.005, 0.205)]
NECK_NAMES = ['Neck1', 'Neck2', 'Head']
JAW = [(-0.41, 0, 0.195), (-0.475, -0.005, 0.145)]
TAIL = [(0.20, -0.02, 0.09), (0.27, -0.05, 0.07), (0.34, -0.08, 0.05), (0.42, -0.07, 0.04), (0.47, -0.01, 0.04),
        (0.47, 0.07, 0.04), (0.43, 0.13, 0.04), (0.38, 0.17, 0.04), (0.32, 0.19, 0.04)]
TAIL_NAMES = [f'Tail{i}' for i in range(1, 9)]
# o modelo veio numa pose assimétrica (nadando): cada lado tem as suas medidas. +y no recebido = lado direito do bicho
FRONT = {'Left': [(-0.15, -0.09, 0.14), (-0.18, -0.21, 0.14), (-0.12, -0.31, 0.15), (-0.05, -0.43, 0.15)],
         'Right': [(-0.15, 0.09, 0.13), (-0.19, 0.21, 0.12), (-0.18, 0.31, 0.11), (-0.12, 0.43, 0.10)]}
HIND = {'Left': [(0.13, -0.09, 0.09), (0.18, -0.17, 0.06), (0.23, -0.25, 0.03), (0.27, -0.29, 0.02)],
        'Right': [(0.12, 0.08, 0.09), (0.17, 0.14, 0.06), (0.20, 0.19, 0.04), (0.23, 0.22, 0.03)]}
FP = ['FlipUpper', 'FlipLower', 'FlipHand']
HP = ['HindUpper', 'HindLower', 'HindFoot']
SIDES = (('Left', 1), ('Right', -1))
# casco visto de cima (elipse) e a altura da borda: o que estiver dentro e acima é casco rígido
SHELL_C, SHELL_A, SHELL_B, SHELL_Z = (0.025, -0.015), 0.245, 0.185, 0.155

def build_rig():
    ad = bpy.data.armatures.new('ARM_Tartaruga'); arm = lib.link(bpy.data.objects.new('ARM_Tartaruga', ad))
    lib.activate(arm); bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
    def bone(name, h, t, parent=None, connect=False, deform=True):
        b = eb.new(name); b.head = T(*h); b.tail = T(*t); b.use_deform = deform
        if parent: b.parent = eb[parent]; b.use_connect = connect
    bone('Shell', *CORE['Shell'])
    bone('Pelvis', *CORE['Pelvis'], 'Shell')
    for i, n in enumerate(NECK_NAMES):
        bone(n, NECK[i], NECK[i + 1], 'Shell' if i == 0 else NECK_NAMES[i - 1], i > 0)
    bone('Jaw', JAW[0], JAW[1], 'Head')
    for i, n in enumerate(TAIL_NAMES):
        bone(n, TAIL[i], TAIL[i + 1], 'Pelvis' if i == 0 else TAIL_NAMES[i - 1], i > 0)
    for side, _ in SIDES:
        for chain, names, parent in ((FRONT[side], FP, 'Shell'), (HIND[side], HP, 'Pelvis')):
            for i, part in enumerate(names):
                bone(side + part, chain[i], chain[i + 1], parent if i == 0 else side + names[i - 1], i > 0)
    # ponto de onde sai o sopro (o jogo procura 'socket_mouth'): na boca, apontando para a frente
    bone('socket_mouth', (-0.46, -0.005, 0.175), (-0.56, -0.005, 0.175), 'Head', deform=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

# ---------------------------------------------------------------- pesos por classe
def in_shell(x, y, z):
    return ((x - SHELL_C[0]) / SHELL_A) ** 2 + ((y - SHELL_C[1]) / SHELL_B) ** 2 < 1.0 and z > SHELL_Z

def is_jaw(x, y, z):
    if abs(y) > 0.06 or x > -0.37: return False
    if x < -0.465: line = 0.162                     # o bico de cima desce até 0.165 na ponta
    elif x < -0.41: line = 0.20                     # dentes de baixo até o canto da boca
    else: line = 0.20 - 0.06 * (x + 0.41) / 0.04     # o ramo da mandíbula some na garganta
    return z < line

def assign(obj, arm, raw):
    segs = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones if b.use_deform}
    for n in segs: obj.vertex_groups.new(name=n)
    chains = {'core': ['Shell', 'Pelvis'], 'neck': NECK_NAMES, 'tail': TAIL_NAMES}
    for side, _ in SIDES:
        chains['front' + side] = [side + p for p in FP]; chains['hind' + side] = [side + p for p in HP]
    cand = {'core': ['Shell', 'Pelvis'], 'neck': ['Shell'] + NECK_NAMES, 'tail': ['Pelvis'] + TAIL_NAMES, 'jaw': ['Jaw', 'Head']}
    for side, _ in SIDES:
        cand['front' + side] = ['Shell'] + chains['front' + side]; cand['hind' + side] = ['Pelvis'] + chains['hind' + side]
    bias = {'core': 0.92, 'neck': 1.0, 'tail': 1.0}
    stats = {}; out = []
    for v, (x, y, z) in zip(obj.data.vertices, raw):
        if is_jaw(x, y, z): c = 'jaw'
        elif in_shell(x, y, z): c = 'core'
        else:
            best = None
            for k, names in chains.items():
                d = min(lib.seg_dist(v.co, *segs[n]) for n in names) * bias.get(k, 1.0)
                if k.startswith('front') and x > 0.02: d *= 3     # nada da metade de trás vai para a nadadeira da frente
                if k.startswith('hind') and x < -0.02: d *= 3
                if k == 'neck' and x > -0.18: d *= 2               # dentro do casco o pescoço não manda
                if best is None or d < best[0]: best = (d, k)
            c = best[1]
        if c == 'core':
            # o casco é rígido: o Shell manda; só a traseira cede um pouco para a pelve
            w = max(0.0, min(1.0, (x - 0.10) / 0.12)) * 0.6
            obj.vertex_groups['Shell'].add([v.index], 1 - w, 'REPLACE')
            if w > 0.01: obj.vertex_groups['Pelvis'].add([v.index], w, 'REPLACE')
        else:
            sg = 0.025 if c == 'jaw' else 0.035
            ds = [(lib.seg_dist(v.co, *segs[n]) / SCALE * (1.25 if n in ('Shell', 'Pelvis') else 1.0), n) for n in cand[c]]
            dmin = min(d for d, _ in ds)
            for d, n in ds:
                w = math.exp(-((d - dmin) / sg) ** 2)
                if w > 0.01: obj.vertex_groups[n].add([v.index], w, 'REPLACE')
        stats[c] = stats.get(c, 0) + 1; out.append(c)
    print('classes:', stats)
    return out

def smooth_weights(obj, cls, iters=3, k=10, radius=0.6, keep=4):
    """suaviza só entre vizinhos da mesma classe (a nadadeira não puxa o casco; a mandíbula não puxa o bico)"""
    from scipy.spatial import cKDTree
    me = obj.data; nv = len(me.vertices); ng = len(obj.vertex_groups)
    W = np.zeros((nv, ng), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    co = np.array([v.co[:] for v in me.vertices]); cls = np.array(cls)
    d = np.full((nv, k), np.inf); idx = np.tile(np.arange(nv)[:, None], (1, k))
    for c in set(cls.tolist()):
        sel = np.where(cls == c)[0]
        dd, ii = cKDTree(co[sel]).query(co[sel], k=min(k, len(sel)), distance_upper_bound=radius)
        dd = dd.reshape(len(sel), -1); ii = ii.reshape(len(sel), -1); m = dd.shape[1]
        d[sel, :m] = dd; idx[sel, :m] = np.where(np.isfinite(dd), sel[np.minimum(ii, len(sel) - 1)], sel[:, None])
    ok = np.isfinite(d); idx = np.where(ok, idx, np.arange(nv)[:, None])
    wt = np.where(ok, np.exp(-(d / (radius * 0.6)) ** 2), 0.0).astype(np.float32); wt /= wt.sum(1, keepdims=True)
    for _ in range(iters): W = np.einsum('nk,nkg->ng', wt, W[idx])
    for gi in range(ng): obj.vertex_groups[gi].remove(list(range(nv)))
    top = np.argsort(-W, axis=1)[:, :keep]
    for vi in range(nv):
        ws = W[vi, top[vi]]; ws = ws / max(ws.sum(), 1e-6)
        for gi, w in zip(top[vi], ws):
            if w > 0.01: obj.vertex_groups[int(gi)].add([vi], float(w), 'REPLACE')

# ================================================================ animações
class Pose:
    def __init__(self): self.r = {}; self.loc = {}
    def add(self, b, *rots): self.r.setdefault(b, []).extend(rots); return self
    def move(self, v): self.loc['Shell'] = self.loc.get('Shell', Vector((0, 0, 0))) + Vector(v); return self

sn = lambda t: math.sin(TAU * t)
cs = lambda t: math.cos(TAU * t)
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def win(t, a, b): return sm((t - a) / (b - a))
def bump(t, a, b, c, d): return win(t, a, b) * (1 - win(t, c, d))   # sobe em a..b, fica, desce em c..d

# o modelo veio com a nadadeira direita mais caída e a esquerda mais para trás: estes desvios deixam as duas iguais
FRONT_FIX = {'Left': (-1.0, -7.0), 'Right': (5.0, 4.0)}     # (sobe, varre para trás) em graus

def flipper(P, side, s, up=0.0, back=0.0, feather=0.0, bend=(0.0, 0.0), twist=(0.0, 0.0), sweep=(0.0, 0.0)):
    """nadadeira da frente. up: ponta para cima; back: ponta para trás; feather: borda de ataque para baixo
    (gira em torno do próprio comprimento). bend/twist/sweep: o mesmo nos dois segmentos de fora (onda)."""
    fu, fb = FRONT_FIX[side]
    P.add(side + 'FlipUpper', (X, feather), (Z, s * (back + fb)), (Y, -s * (up + fu)))
    P.add(side + 'FlipLower', (X, twist[0]), (Z, s * sweep[0]), (Y, -s * bend[0]))
    P.add(side + 'FlipHand', (X, twist[1]), (Z, s * sweep[1]), (Y, -s * bend[1]))

def hind(P, side, s, up=0.0, back=0.0, feather=0.0, bend=(0.0, 0.0)):
    P.add(side + 'HindUpper', (X, feather), (Z, s * back), (Y, -s * up))
    P.add(side + 'HindLower', (Y, -s * bend[0]))
    P.add(side + 'HindFoot', (Y, -s * bend[1]), (X, feather * 0.6))

# a cauda veio enrolada para o lado direito; 'uncurl' 0..1 desfaz a curva (1 = reta para trás)
def _tail_turns():
    ang = [math.atan2(TAIL[i + 1][1] - TAIL[i][1], TAIL[i + 1][0] - TAIL[i][0]) for i in range(len(TAIL) - 1)]
    prev = [0.0] + ang[:-1]
    return [math.degrees(math.atan2(math.sin(a - p), math.cos(a - p))) for a, p in zip(ang, prev)]
TAIL_TURN = _tail_turns()

def tail(P, t, uncurl=0.0, amp=4.0, lag=0.1, freq=1.0, lift=0.0):
    for i, n in enumerate(TAIL_NAMES):
        k = 0.4 + i * 0.12
        P.add(n, (Z, -TAIL_TURN[i] * uncurl + amp * k * sn(freq * t - lag * i)), (X, lift + amp * 0.3 * k * sn(freq * t - lag * i + 0.25)))

def neck(P, pitch=(0, 0, 0), yaw=(0, 0, 0)):
    """pitch positivo = abaixa a cabeça; yaw positivo = vira para a esquerda do bicho"""
    for n, p, y in zip(NECK_NAMES, pitch, yaw): P.add(n, (X, p), (Z, y))

# ---------------------------------------------------------------- na água
def stroke(P, ph, amp=1.0, lag=0.0):
    """uma remada de tartaruga marinha (ph 0..1), as duas nadadeiras juntas como asas:
    descida (0..0.5) com a borda de ataque para baixo, varrendo para trás; subida com a borda para cima,
    voltando à frente. Os segmentos de fora vêm atrasados (a ponta chicoteia)."""
    for side, s in SIDES:
        p = ph + (lag if s < 0 else 0.0)
        up = -3 + 38 * amp * cs(p)
        back = 10 - 15 * amp * cs(p)
        feather = 24 * amp * sn(p)
        bend = (13 * amp * cs(p - 0.12), 17 * amp * cs(p - 0.22))
        twist = (9 * amp * sn(p - 0.1), 7 * amp * sn(p - 0.2))
        sweep = (-6 * amp * cs(p - 0.1), -6 * amp * cs(p - 0.2))
        flipper(P, side, s, up, back, feather, bend, twist, sweep)

def pose_swim(t):
    """nadando: duas remadas por ciclo; o corpo sobe e avança a cada descida (o casco acompanha com atraso);
    traseiras esticadas como leme, remando de leve; cauda desenrolada ondulando; pescoço esticado e cabeça firme."""
    P = Pose(); ph = (2 * t) % 1.0
    stroke(P, ph, amp=1.0, lag=0.02)
    heave = -cs(ph - 0.08)                 # mais baixo no começo da descida, mais alto no fim dela
    surge = sn(ph - 0.05)
    P.move((0, -0.12 * surge, 0.10 * heave))
    pitch = -2.2 * sn(ph - 0.12)           # nariz sobe na descida
    P.add('Shell', (X, pitch), (Y, 1.2 * sn(t)))
    P.add('Pelvis', (X, -1.0 * sn(ph - 0.25)))
    neck(P, pitch=(-4 - pitch * 0.4, 3 - pitch * 0.3, 4 - pitch * 0.3 + 1.5 * sn(ph - 0.3)),
         yaw=(3 * sn(t), 2.5 * sn(t - 0.08), 2 * sn(t - 0.16)))
    P.add('Jaw', (X, 2 + 1.5 * max(0.0, sn(t))))
    for side, s in SIDES:
        p = ph + 0.35 + (0.5 if s < 0 else 0.0) * 0.3
        hind(P, side, s, up=4 + 8 * sn(p), back=24, feather=14 * cs(p), bend=(8 * sn(p - 0.12), 10 * sn(p - 0.22)))
    tail(P, t, uncurl=0.85, amp=5.0, lag=0.12, freq=2, lift=1.5)
    return P

def pose_swim_idle(t):
    """boiando parada: sobe e desce com a água, balança devagar, as nadadeiras fazem um 'oito' curto para se
    manter no lugar (a esquerda um pouco atrasada), traseiras remam alternadas, a cabeça olha em volta
    e no fim solta um bufo pela boca."""
    P = Pose()
    bob = sn(t) * 0.07 + sn(2 * t + 0.3) * 0.025
    P.move((0.02 * sn(t + 0.15), 0.03 * sn(t - 0.1), bob))
    P.add('Shell', (X, 1.6 * sn(t + 0.6)), (Y, 2.2 * sn(t + 0.25)))
    for side, s in SIDES:
        p = 3 * t + (0.08 if s > 0 else 0.0)
        up = 2 + 7 * sn(p) + 3 * sn(t)
        back = 4 + 9 * cs(p)
        flipper(P, side, s, up, back, 20 * cs(p), bend=(5 * sn(p - 0.12), 7 * sn(p - 0.24)),
                twist=(6 * cs(p - 0.1), 5 * cs(p - 0.2)), sweep=(-3 * cs(p - 0.1), -3 * cs(p - 0.2)))
        q = 2 * t + (0.5 if s > 0 else 0.0)
        hind(P, side, s, up=2 + 6 * sn(q), back=12 + 6 * cs(q), feather=10 * cs(q), bend=(5 * sn(q - 0.15), 6 * sn(q - 0.3)))
    look = sn(t); snort = math.exp(-((t - 0.78) / 0.045) ** 2)
    neck(P, pitch=(-3 + 2 * sn(t + 0.3) - 4 * snort, 1.5 * sn(2 * t), 3 * sn(t - 0.2) + 6 * snort),
         yaw=(9 * look, 8 * sn(t - 0.07), 9 * sn(t - 0.14)))
    P.add('Jaw', (X, 2 + 2 * max(0.0, sn(2 * t - 0.2)) + 14 * snort))
    tail(P, t, uncurl=0.45, amp=4.0, lag=0.09, freq=1)
    return P

# ---------------------------------------------------------------- em terra
def rest_flippers(P, t=0.0, breathe=0.0):
    """nadadeiras apoiadas no chão (abertas para os lados, pontas encostando) e traseiras para trás"""
    for side, s in SIDES:
        flipper(P, side, s, up=-6 + 1.5 * breathe, back=12, feather=6, bend=(-4, -6))
        hind(P, side, s, up=-3, back=16, feather=4, bend=(-3, -4))

def pose_idle(t):
    """em terra: respira devagar (o casco sobe e desce), olha em volta, pisca a mandíbula e balança a cauda"""
    P = Pose(); br = sn(2 * t)
    P.move((0, 0, 0.035 * br))
    P.add('Shell', (X, -0.6 * br), (Y, 0.8 * sn(t)))
    rest_flippers(P, t, br)
    look = sn(t)
    neck(P, pitch=(-2 * br, 1.5 * br + 3 * sn(t + 0.3), 2 * sn(2 * t - 0.2)), yaw=(10 * look, 9 * sn(t - 0.06), 10 * sn(t - 0.12)))
    P.add('Jaw', (X, 2 + 3 * max(0.0, sn(2 * t - 0.35))))
    tail(P, t, uncurl=0.2, amp=3.0, lag=0.08, freq=1)
    return P

def pose_walk(t):
    """rastejando em terra como tartaruga marinha: as duas da frente empurram juntas, o casco é arrastado
    para a frente e sobe um pouco; as traseiras empurram alternadas; a cabeça balança com o esforço."""
    P = Pose(); ph = t % 1.0
    # apoio 0..0.55 (a ponta crava no chão e o corpo passa por cima), balanço 0.55..1 (a nadadeira volta à frente)
    if ph < 0.55:
        u = ph / 0.55; back = -18 + 46 * sm(u); up = -10 + 4 * math.sin(math.pi * u); lift = 0.0
    else:
        u = (ph - 0.55) / 0.45; back = 28 - 46 * sm(u); up = -6 + 22 * math.sin(math.pi * u); lift = math.sin(math.pi * u)
    push = math.sin(math.pi * min(1.0, ph / 0.55))
    P.move((0, 0.25 * (sm(min(1.0, ph / 0.55)) - 0.5) * -1, 0.12 * push - 0.04))
    P.add('Shell', (X, -2.5 * push + 1.0), (Y, 1.0 * sn(t)))
    for side, s in SIDES:
        flipper(P, side, s, up=up, back=back, feather=8 + 14 * lift, bend=(-6 + 10 * lift, -8 + 12 * lift),
                twist=(4 * lift, 4 * lift))
        q = (ph + (0.0 if s > 0 else 0.5)) % 1.0
        hp = math.sin(math.pi * q / 0.5) if q < 0.5 else 0.0
        hind(P, side, s, up=-2 + 10 * (0 if q < 0.5 else math.sin(math.pi * (q - 0.5) / 0.5)), back=10 + 22 * hp, feather=6, bend=(-4, -6 + 8 * hp))
    neck(P, pitch=(2 + 3 * push, 2 * push, -3 * push), yaw=(2 * sn(t), 2 * sn(t - 0.1), 2 * sn(t - 0.2)))
    P.add('Jaw', (X, 2 + 4 * push))
    tail(P, t, uncurl=0.6, amp=3.0, lag=0.1, freq=1)
    return P

# ---------------------------------------------------------------- ações
def base_water(P, t, k=1.0):
    """a pose de boiar parada que as ações usam como base (para emendar com swim_idle)"""
    for side, s in SIDES:
        flipper(P, side, s, up=2 * k, back=6 * k, feather=10 * k)
        hind(P, side, s, up=2 * k, back=14 * k, feather=6 * k)
    tail(P, t, uncurl=0.45, amp=2.0, lag=0.09, freq=1)

def pose_cast(t):
    """SOPRO DE VAPOR (2,8 s): antecipação (o pescoço recolhe para dentro do casco, o corpo incha e empina,
    as nadadeiras sobem e se firmam), a cabeça dispara para a frente e a boca escancara, solta o vapor por
    mais de 1 s varrendo o cone de um lado ao outro com o corpo tremendo, e volta devagar."""
    P = Pose()
    inhale = win(t, 0.0, 0.24) * (1 - win(t, 0.24, 0.32))
    thrust = win(t, 0.25, 0.33) * (1 - win(t, 0.80, 1.0))
    exhale = bump(t, 0.30, 0.36, 0.74, 0.84)
    shake = exhale * (math.sin(TAU * 11 * t) * 0.6 + math.sin(TAU * 17 * t + 1.0) * 0.4)
    sweep = exhale * math.sin(math.pi * (t - 0.33) / 0.45) if 0.33 < t < 0.78 else 0.0
    P.move((0, 0.35 * inhale - 0.25 * thrust, 0.22 * inhale + 0.04 * shake))
    P.add('Shell', (X, -7 * inhale + 3 * thrust + 0.4 * shake), (Y, 1.5 * shake))
    P.add('Pelvis', (X, 3 * inhale))
    neck(P, pitch=(-14 * inhale + 6 * thrust, 18 * inhale - 3 * thrust + 1.2 * shake, -10 * inhale + 5 * thrust),
         yaw=(-4 * inhale + 7 * sweep, 9 * sweep, 6 * sweep))
    P.add('Jaw', (X, 2 - 2 * inhale + 40 * thrust * (0.7 + 0.3 * exhale) + 2.5 * shake))
    for side, s in SIDES:
        flipper(P, side, s, up=2 + 26 * inhale - 22 * thrust, back=6 - 20 * inhale + 12 * thrust, feather=10 - 12 * inhale + 18 * thrust,
                bend=(10 * inhale - 6 * thrust, 12 * inhale - 8 * thrust))
        hind(P, side, s, up=2 - 8 * thrust, back=14 + 10 * thrust, feather=6)
    tail(P, t, uncurl=0.45 - 0.3 * inhale + 0.3 * thrust, amp=2.0 + 3 * exhale, lag=0.09, freq=3)
    return P

def pose_attack(t):
    """MORDIDA (1,2 s): recolhe a cabeça e abre a boca, o corpo avança e o pescoço estica num bote,
    a mandíbula fecha com força (com um tranco) e volta."""
    P = Pose()
    wind = win(t, 0.0, 0.32) * (1 - win(t, 0.32, 0.44))
    lunge = win(t, 0.33, 0.46) * (1 - win(t, 0.62, 1.0))
    bite = win(t, 0.44, 0.50)
    jolt = math.exp(-((t - 0.5) / 0.04) ** 2)
    P.move((0, 0.3 * wind - 1.1 * lunge, 0.1 * wind - 0.08 * lunge))
    P.add('Shell', (X, -4 * wind + 5 * lunge), (Z, 4 * wind - 3 * lunge))
    neck(P, pitch=(-12 * wind + 10 * lunge, 16 * wind - 6 * lunge, -8 * wind + 6 * lunge + 6 * jolt),
         yaw=(-6 * wind + 4 * lunge, -4 * wind, 3 * jolt))
    P.add('Jaw', (X, 2 + 30 * win(t, 0.05, 0.3) * (1 - bite) + 1.5 * jolt))
    for side, s in SIDES:
        flipper(P, side, s, up=2 + 14 * wind - 18 * lunge, back=6 - 12 * wind + 18 * lunge, feather=10 + 10 * lunge, bend=(6 * wind, 8 * wind - 6 * lunge))
        hind(P, side, s, up=2, back=14 + 10 * lunge, feather=6)
    tail(P, t, uncurl=0.45, amp=3.0, lag=0.09, freq=2)
    return P

def pose_hit(t):
    """dano (0,7 s): tranco para trás e de lado, a cabeça recolhe, as nadadeiras encolhem e voltam"""
    P = Pose()
    k = math.exp(-((t - 0.18) / 0.12) ** 2) if t > 0.18 else sm(t / 0.18)
    k2 = math.sin(TAU * 1.5 * t) * math.exp(-4 * t) * 0.4
    P.move((0.15 * k, 0.35 * k, -0.08 * k))
    P.add('Shell', (X, -5 * k), (Y, -6 * k + 4 * k2), (Z, 3 * k))
    neck(P, pitch=(-10 * k, 14 * k, -6 * k), yaw=(-8 * k, -5 * k, 3 * k2))
    P.add('Jaw', (X, 2 + 12 * k))
    for side, s in SIDES:
        flipper(P, side, s, up=2 + 18 * k, back=6 - 14 * k, feather=10 + 8 * k2, bend=(14 * k, 16 * k))
        hind(P, side, s, up=2 + 8 * k, back=14 - 6 * k, feather=6)
    tail(P, t, uncurl=0.45 - 0.3 * k, amp=2.0, lag=0.09, freq=1)
    return P

def pose_death(t):
    """morte (3 s): se debate (duas remadas desesperadas com a boca aberta), perde a força, vira de barriga para
    cima e afunda devagar com as nadadeiras soltas"""
    P = Pose()
    thrash = 1 - win(t, 0.25, 0.42)
    roll = win(t, 0.3, 0.8)
    limp = win(t, 0.35, 0.75)
    ph = (t * 3.2) % 1.0
    if thrash > 0.01:
        stroke(P, ph, amp=0.9 * thrash, lag=0.07)
    for side, s in SIDES:
        if thrash <= 0.01:
            flipper(P, side, s, up=8 * limp + 3 * math.sin(TAU * 0.8 * t), back=-6 * limp, feather=20 * limp, bend=(10 * limp, 14 * limp))
        hind(P, side, s, up=6 * limp, back=14 + 10 * limp, feather=10 * limp)
    P.move((0, 0, 0.1 * thrash * sn(ph) - 1.6 * win(t, 0.5, 1.0)))
    P.add('Shell', (X, -6 * thrash * sn(ph) + 6 * limp), (Y, -165 * roll))
    neck(P, pitch=(-10 * thrash + 14 * limp, 6 * limp, 12 * limp), yaw=(8 * thrash * sn(ph), 6 * limp, 4 * limp))
    P.add('Jaw', (X, 2 + 26 * thrash + 14 * limp))
    tail(P, t, uncurl=0.45 * (1 - limp) + 0.2, amp=4.0 * thrash + 1.0, lag=0.1, freq=2)
    return P

def bake(arm, name, fn, frames, loop=True):
    act = lib.new_action(arm, name)
    for f in range(frames + 1):
        t = f / frames
        P = fn(t % 1.0 if loop else t)
        # todo osso animado em algum clipe é chaveado em todos (assim um clipe não herda a pose de outro)
        for b in ANIMATED:
            P.r.setdefault(b, [])
        P.loc.setdefault('Shell', Vector((0, 0, 0)))
        lib.key_pose(arm, f + 1, P.r, P.loc)
    lib.push_nla(arm, act)

ANIMATED = []
def build_animations(arm):
    global ANIMATED
    ANIMATED = [b.name for b in arm.data.bones if b.use_deform]
    bpy.context.scene.render.fps = FPS
    bake(arm, 'swim_idle', pose_swim_idle, 180)                  # 6 s
    bake(arm, 'swim', pose_swim, 72)                             # 2 remadas em 2,4 s
    bake(arm, 'idle', pose_idle, 150)                            # 5 s
    bake(arm, 'walk', pose_walk, 54)                             # 1,8 s por arrancada
    bake(arm, 'cast', pose_cast, 84, loop=False)                 # sopro de vapor
    bake(arm, 'attack', pose_attack, 36, loop=False)             # mordida
    bake(arm, 'hit', pose_hit, 21, loop=False)
    bake(arm, 'death', pose_death, 90, loop=False)

def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    obj = bpy.data.objects['tartaruga_src']; obj.name = 'SM_Tartaruga'
    raw = [tuple(v.co) for v in obj.data.vertices]
    for v in obj.data.vertices: v.co = T(*v.co)
    obj.data.update()
    co = np.array([v.co[:] for v in obj.data.vertices])
    print('largura %.2f m, comprimento %.2f m, altura %.2f m' % tuple(np.ptp(co, 0)))
    arm = build_rig()
    cls = assign(obj, arm, raw)
    smooth_weights(obj, cls)
    lib.bind(obj, arm)
    mat = obj.active_material; mat.name = 'MAT_Tartaruga'
    mat['ramp'] = 'soft'; mat['rim'] = 0.4; mat['noOutline'] = True
    bsdf = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for inp in ('Metallic', 'Roughness'):
        for l in list(bsdf.inputs[inp].links): mat.node_tree.links.remove(l)
    bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = 0.5   # couro molhado
    for img in bpy.data.images:
        print('textura', img.name, tuple(img.size))
        if img.size[0] > 2048: img.scale(2048, 2048)
    if os.environ.get('SO_RIG'):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'fontes', 'blender', 'tartaruga_rig.blend')); return
    build_animations(arm)
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects: o.select_set(o in (obj, arm))
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT, 'char_tartaruga_dragao.glb'), export_format='GLB', use_selection=True,
        export_extras=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_skins=True, export_def_bones=False, export_image_format='JPEG', export_jpeg_quality=88)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'fontes', 'blender', 'tartaruga_rig.blend'))

if __name__ == '__main__':
    main()
