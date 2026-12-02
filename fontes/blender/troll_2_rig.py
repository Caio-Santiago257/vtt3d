"""Etapa 2 do Troll Corrompido (monstro do Poço da Lua): escala, esqueleto, pesos, animações e exportação.

Entrada: fontes/blender/troll_reduzido.blend (etapa 1: o modelo do Meshy reduzido de 4,4 mi para 100 mil triângulos).
Saída:   public/assets/characters/troll/char_troll.glb

O modelo é uma peça só: troll do pântano corcunda, braços compridos até os joelhos, presas, e uma pelagem grossa de
musgo e pelos que cobre a corcunda, os ombros, os braços e o peito, em fios pendurados.
Esqueleto (mesmos nomes de ossos dos outros personagens, para o jogo tratar igual):
  - coluna curvada (a corcunda), pescoço curto que sai para a frente, cabeça e mandíbula (Jaw)
  - braços longos com mão e garras; pernas com coxa, canela, pé e dedos
  - pelagem: ossos próprios que balançam por cima do corpo, com atraso:
      FurBack1..3   o manto da corcunda, pendurado nas costas
      FurShoulderL/R1..2  os fios que caem dos ombros por cima dos braços
      FurChest1..2  os fios pendurados embaixo do queixo, no peito
Os pesos da pelagem são somados por cima dos do corpo: perto da raiz o pelo segue o corpo, nas pontas segue o osso da
pelagem. Os fios que pendem dos braços (longe do osso do braço) ficam com os ossos dos ombros.

Animações (30 quadros por segundo, amostradas quadro a quadro):
  idle  4 s: respiração funda e lenta (duas por ciclo): o peito e a corcunda sobem, os ombros abrem e a pelagem
        acompanha, levantando na inspiração e assentando com atraso na expiração; a cabeça fareja e olha devagar,
        bufa pela boca, os dedos se mexem
  walk  1,3 s: passada pesada e larga, corpo balançando de um lado para o outro, braços soltos quase arrastando,
        cabeça baixa; a pelagem sacode a cada passo, atrasada em relação ao corpo
"""
import math, os, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from kaira import Pose, X, Y, Z
from guy_2_rig import smooth_weights

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'fontes', 'blender', 'troll_reduzido.blend')
OUT = os.path.join(ROOT, 'public', 'assets', 'characters', 'troll')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- normalização
HEIGHT = float(os.environ.get('ALTURA', '2.8'))       # troll (Grande): 2,8 m até o alto da corcunda
RAW_FLOOR, RAW_TOP = -0.948, 0.947
SCALE = HEIGHT / (RAW_TOP - RAW_FLOOR)
def T(x, y, z): return Vector((x * SCALE, y * SCALE, (z - RAW_FLOOR) * SCALE))

# articulações medidas nas vistas ortográficas (coordenadas originais; frente = -y)
J = {
    'hips': (0, 0.10, -0.02), 'spine': (0, 0.12, 0.14), 'spine1': (0, 0.10, 0.32), 'spine2': (0, 0.02, 0.50),
    'neck0': (0, -0.10, 0.60), 'neck1': (0, -0.22, 0.60), 'headtip': (0, -0.52, 0.58),
    'jaw0': (0, -0.30, 0.53), 'jaw1': (0, -0.50, 0.48),
    'clav': (0.08, -0.02, 0.50), 'sh': (0.28, -0.04, 0.42), 'el': (0.45, -0.10, 0.10), 'wr': (0.48, -0.20, -0.20), 'hand': (0.48, -0.26, -0.44),
    'hip': (0.13, 0.10, -0.06), 'knee': (0.17, 0.08, -0.40), 'ankle': (0.20, 0.27, -0.82), 'ball': (0.20, -0.02, -0.92), 'toe': (0.22, -0.14, -0.95),
}
def jp(n, s=1):
    x, y, z = J[n]; return T(x * s, y, z)

FUR = {   # cadeias da pelagem: pontos (x, y, z) em coordenadas originais
    'FurBack': [(0, 0.10, 0.90), (0, 0.26, 0.66), (0, 0.33, 0.42), (0, 0.33, 0.18)],
    'FurShoulder': [(0.24, 0.0, 0.72), (0.40, -0.02, 0.45), (0.47, -0.04, 0.16)],
    'FurChest': [(0, -0.24, 0.52), (0, -0.22, 0.36), (0, -0.20, 0.18)],
}

def build_rig():
    ad = bpy.data.armatures.new('troll_rig'); arm = lib.link(bpy.data.objects.new('troll_rig', ad))
    lib.activate(arm); bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
    def bone(name, head, tail, parent=None, connect=False, deform=True):
        b = eb.new(name); b.head = head; b.tail = tail
        if parent: b.parent = eb[parent]; b.use_connect = connect
        b.use_deform = deform
    bone('Hips', jp('hips'), jp('spine'))
    bone('Spine', jp('spine'), jp('spine1'), 'Hips', True)
    bone('Spine1', jp('spine1'), jp('spine2'), 'Spine', True)
    bone('Spine2', jp('spine2'), jp('neck0'), 'Spine1', True)
    bone('Neck', jp('neck0'), jp('neck1'), 'Spine2', True)
    bone('Head', jp('neck1'), jp('headtip'), 'Neck', True)
    bone('Jaw', jp('jaw0'), jp('jaw1'), 'Head')
    for s, P in ((1, 'Left'), (-1, 'Right')):
        sh, el, wr, hd = jp('sh', s), jp('el', s), jp('wr', s), jp('hand', s)
        d = (hd - wr).normalized()
        bone(P + 'Shoulder', jp('clav', s), sh, 'Spine2')
        bone(P + 'Arm', sh, el, P + 'Shoulder', True)
        bone(P + 'ForeArm', el, wr, P + 'Arm', True)
        bone(P + 'Hand', wr, hd, P + 'ForeArm', True)
        for n, a, b_ in (('HandIndex1', 0.0, 0.5), ('HandIndex2', 0.5, 1.0), ('HandFingers1', 0.0, 0.5), ('HandFingers2', 0.5, 1.0), ('HandThumb1', 0.0, 0.5), ('HandThumb2', 0.5, 1.0)):
            parent = P + ('Hand' if n.endswith('1') else n[:-1] + '1')
            bone(P + n, hd + d * 0.02 * a, hd + d * 0.02 * b_ + Vector((0, 0, -0.001)), parent, n.endswith('2'), deform=False)
        bone(P + 'UpLeg', jp('hip', s), jp('knee', s), 'Hips')
        bone(P + 'Leg', jp('knee', s), jp('ankle', s), P + 'UpLeg', True)
        bone(P + 'Foot', jp('ankle', s), jp('ball', s), P + 'Leg', True)
        bone(P + 'ToeBase', jp('ball', s), jp('toe', s), P + 'Foot', True)
        pts = FUR['FurShoulder']
        for i in range(len(pts) - 1):
            bone(f'FurShoulder{P[0]}{i + 1}', T(pts[i][0] * s, *pts[i][1:]), T(pts[i + 1][0] * s, *pts[i + 1][1:]), P + 'Shoulder' if i == 0 else f'FurShoulder{P[0]}{i}', i > 0)
    for nome, pai in (('FurBack', 'Spine2'), ('FurChest', 'Neck')):
        pts = FUR[nome]
        for i in range(len(pts) - 1):
            bone(f'{nome}{i + 1}', T(*pts[i]), T(*pts[i + 1]), pai if i == 0 else f'{nome}{i}', i > 0)
    bone('socket_hand_r', jp('hand', -1), jp('hand', -1) + Vector((0, 0, -0.05)), 'RightHand', deform=False)
    bone('socket_hand_l', jp('hand', 1), jp('hand', 1) + Vector((0, 0, -0.05)), 'LeftHand', deform=False)
    bone('socket_back', T(0, 0.2, 0.6), T(0, 0.2, 0.7), 'Spine2', deform=False)
    bone('socket_head', T(0, -0.3, 0.72), T(0, -0.3, 0.8), 'Head', deform=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

def segs_of(arm):
    return {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones if b.use_deform}

def classify(obj, raw):
    out = []
    for v, (x, y, z) in zip(obj.data.vertices, raw):
        p = v.co; ax = abs(x); s = 1 if x > 0 else -1
        darm = min(lib.seg_dist(p, jp(a, s), jp(b_, s)) for a, b_ in (('sh', 'el'), ('el', 'wr'), ('wr', 'hand')))
        dleg = min(lib.seg_dist(p, jp(a, s), jp(b_, s)) for a, b_ in (('hip', 'knee'), ('knee', 'ankle'), ('ankle', 'ball'), ('ball', 'toe')))
        if y < -0.22 and z > 0.44 and ax < 0.2:
            c = 'cabeca'
        elif z < 0.3 and darm < dleg and (ax > 0.28 or z < -0.12) and darm < 0.22 * SCALE:
            c = 'braco'                      # braço abaixo do ombro (inclui a pelagem pendurada nele e as garras)
        elif ax > 0.36 and darm < 0.2 * SCALE:
            c = 'braco'
        elif z < -0.12:
            c = 'perna'                      # tudo o que é baixo e não é braço é perna (dedos e o esporão do calcanhar)
        elif z < 0.08:
            c = 'quadril'
        else:
            c = 'tronco'
        out.append(c)
    return out

UPPER = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck'] + [p + n for p in ('Left', 'Right') for n in ('Shoulder', 'Arm')]
def assign(obj, arm, raw, cls):
    segs = segs_of(arm)
    for n in segs: obj.vertex_groups.new(name=n)
    stats = {}
    for v, (x, y, z), c in zip(obj.data.vertices, raw, cls):
        p = v.co; S = 'Left' if x > 0 else 'Right'
        stats[c] = stats.get(c, 0) + 1
        cand = {'cabeca': ['Spine2', 'Neck', 'Head', 'Jaw'], 'tronco': UPPER, 'braco': [S + 'Shoulder', S + 'Arm', S + 'ForeArm', S + 'Hand'],
                'perna': [S + 'UpLeg', S + 'Leg', S + 'Foot', S + 'ToeBase'], 'quadril': ['Hips', 'Spine', S + 'UpLeg']}[c]
        sig = {'tronco': 0.04, 'quadril': 0.04, 'cabeca': 0.03}.get(c, 0.03) * SCALE
        bias = {'Hips': 1.0, 'Jaw': 1.4}
        ds = [(lib.seg_dist(p, *segs[n]) * bias.get(n, 1.0), n) for n in cand]
        if c == 'cabeca' and not (z < 0.535 + (y + 0.3) * 0.3 and y < -0.3): ds = [d for d in ds if d[1] != 'Jaw']   # só o queixo segue a mandíbula
        dmin = min(d for d, _ in ds)
        for d, n in ds:
            w = math.exp(-((d - dmin) / sig) ** 2)
            if w > 0.01: obj.vertex_groups[n].add([v.index], w, 'REPLACE')
    print('classes:', stats)

def fur_layer(obj, raw, cls):
    """soma a pelagem por cima dos pesos do corpo: fios longe do 'miolo' do corpo e regiões peludas."""
    me = obj.data; nv = len(me.vertices); groups = {g.name: g.index for g in obj.vertex_groups}
    W = np.zeros((nv, len(groups)), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    raw = np.array(raw); x, y, z = raw[:, 0], raw[:, 1], raw[:, 2]; ax = np.abs(x)
    sm = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    cls = np.array(cls)
    def chain(nome, pts, mask, amt):
        # cada vértice vai para o osso mais perto da cadeia, com força crescente da raiz para a ponta
        P = [T(*q) for q in pts]
        co = np.array([v.co[:] for v in me.vertices])
        best = np.full(nv, 1e9); bi = np.zeros(nv, int); tt = np.zeros(nv)
        for i in range(len(P) - 1):
            a, b = np.array(P[i]), np.array(P[i + 1]); ab = b - a
            t = np.clip(((co - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(co - (a + t[:, None] * ab), axis=1)
            upd = d < best; best[upd] = d[upd]; bi[upd] = i; tt[upd] = (i + t[upd]) / (len(P) - 1)
        f = mask * amt * (0.35 + 0.65 * tt)
        for i in range(len(P) - 1):
            gi = groups[f'{nome}{i + 1}']; sel = (bi == i) & (f > 0.01)
            W[sel] *= (1 - f[sel])[:, None]; W[sel, gi] += f[sel]
    # manto das costas: tudo o que fica atrás da coluna, do alto da corcunda até a cintura
    back = sm(0.08, 0.22, y - (0.02 + 0.2 * np.clip((0.6 - z) / 0.6, 0, 1))) * sm(0.12, 0.3, z) * (cls != 'braco') * (cls != 'cabeca')
    chain('FurBack', FUR['FurBack'], back, 0.75)
    # peito: fios pendurados embaixo do queixo
    chest = sm(-0.12, -0.2, y) * sm(0.16, 0.3, z) * (z < 0.5) * sm(0.28, 0.16, ax) * (cls == 'tronco')
    chain('FurChest', FUR['FurChest'], chest, 0.6)
    # ombros: os fios que caem por cima dos braços (longe do osso do braço) e o tufo do alto do ombro
    for s, L in ((1, 'L'), (-1, 'R')):
        side = (x * s > 0)
        darm = np.array([min(lib.seg_dist(v.co, jp('sh', s), jp('el', s)), lib.seg_dist(v.co, jp('el', s), jp('wr', s))) for v in me.vertices]) / SCALE
        m = side * sm(0.2, 0.32, ax) * sm(0.08, 0.3, z) * sm(0.07, 0.13, darm) * (cls != 'cabeca')
        m = np.maximum(m, side * sm(0.18, 0.28, ax) * sm(0.5, 0.62, z) * 0.6 * (cls != 'cabeca'))
        pts = [(q[0] * s, q[1], q[2]) for q in FUR['FurShoulder']]
        chain(f'FurShoulder{L}', pts, m, 0.7)
    for gi in range(len(groups)): obj.vertex_groups[gi].remove(list(range(nv)))
    names = {i: n for n, i in groups.items()}
    top = np.argsort(-W, axis=1)[:, :4]
    for vi in range(nv):
        ws = W[vi, top[vi]]; ws = ws / max(ws.sum(), 1e-6)
        for gi, w in zip(top[vi], ws):
            if w > 0.01: obj.vertex_groups[int(gi)].add([vi], float(w), 'REPLACE')
    print('pelagem: costas %d, peito %d vértices' % ((back > 0.05).sum(), (chest > 0.05).sum()))

SOLTO = {frozenset(p) for p in (('braco', 'quadril'), ('braco', 'perna'), ('braco', 'tronco'))}
def split_classes(obj, cls):
    from collections import Counter
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    fcls = {f.index: Counter(cls[v.index] for v in f.verts).most_common(1)[0][0] for f in bm.faces}
    cut = [e for e in bm.edges if len(e.link_faces) == 2 and frozenset((fcls[e.link_faces[0].index], fcls[e.link_faces[1].index])) in SOLTO]
    cut = [e for e in cut if not ({fcls[e.link_faces[0].index], fcls[e.link_faces[1].index]} == {'braco', 'tronco'} and min(v.co.z for v in e.verts) > T(0, 0, 0.25).z)]
    bmesh.ops.split_edges(bm, edges=cut)
    bm.verts.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    new = []
    for v in bm.verts:
        c = Counter(fcls.get(f.index, 'tronco') for f in v.link_faces).most_common(1)
        new.append(c[0][0] if c else 'tronco')
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    print('arestas cortadas:', len(cut))
    return new

# ================================================================ animações
FPS = 30; TAU = 2 * math.pi
sn = lambda t: math.sin(TAU * t)
cs = lambda t: math.cos(TAU * t)
smooth = lambda x: x * x * (3 - 2 * x)
clamp01 = lambda x: max(0.0, min(1.0, x))
def win(t, a, b): return smooth(clamp01((t - a) / (b - a)))

def claws(P, close=0.0):
    for s in (1, -1):
        P.side(s, 'HandFingers1', (X, -15 - 45 * close)); P.side(s, 'HandFingers2', (X, -18 - 45 * close))
        P.side(s, 'HandIndex1', (X, -12 - 40 * close)); P.side(s, 'HandIndex2', (X, -14 - 40 * close)); P.side(s, 'HandThumb1', (Z, -8 - 20 * close))

def fur(P, back=0.0, sway=0.0, shoulder=(0.0, 0.0), chest=0.0, flap=0.0):
    """pelagem: back > 0 levanta o manto das costas (para trás); sway balança de lado; shoulder abre os fios dos
    ombros para fora; chest afasta os fios do peito para a frente; flap = sacudida que corre da raiz para a ponta."""
    for i in range(1, 4):
        k = 0.5 + 0.35 * i
        P.add(f'FurBack{i}', (X, -(back * k) - flap * 0.6 * k), (Z, sway * k))
    for s, L in ((1, 'L'), (-1, 'R')):
        o = shoulder[0 if s > 0 else 1]
        for i in range(1, 3):
            k = 0.7 + 0.5 * i
            P.add(f'FurShoulder{L}{i}', (Y, s * o * k), (X, -flap * 0.5 * k))
    for i in range(1, 3):
        P.add(f'FurChest{i}', (X, -chest * (0.6 + 0.5 * i) + flap * 0.4 * i), (Z, sway * 0.6 * i))

def stance(P, k=1.0):
    """postura do troll: joelhos um pouco dobrados, corcunda, cabeça baixa à frente."""
    for s in (1, -1):
        P.side(s, 'UpLeg', (X, -8 * k)); P.side(s, 'Leg', (X, 12 * k)); P.side(s, 'Foot', (X, -4 * k))

def arms(P, swing=(0.0, 0.0), elbow=(-12.0, -12.0), out=(0.0, 0.0), hand=(-4.0, -4.0)):
    for k, s in enumerate((1, -1)):
        P.side(s, 'Arm', (Y, out[k]), (X, swing[k]))
        P.side(s, 'ForeArm', (X, elbow[k]))
        P.side(s, 'Hand', (X, hand[k]))

# ---- pés no chão (mesma ideia do kobold: o quadril desce/sobe para o pé de apoio encostar no chão)
def _vec(a, b): A, B = jp(a), jp(b); return (B.y - A.y, B.z - A.z)
LEG_V = None
def _rot(v, deg):
    a = math.radians(deg); c, s_ = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s_, v[0] * s_ + v[1] * c)
def _xsum(P, bone): return sum(d for ax, d in P.r.get(bone, []) if ax == X)
def ground(P, extra=0.0):
    global LEG_V
    if LEG_V is None: LEG_V = [_vec('hip', 'knee'), _vec('knee', 'ankle'), _vec('ankle', 'ball'), _vec('ball', 'toe')]
    hp = _xsum(P, 'Hips'); lows = []
    for S in ('Left', 'Right'):
        acc = hp; pz = 0.0; low = 0.0; rz = 0.0; rest_low = 0.0
        for v, b in zip(LEG_V, ('UpLeg', 'Leg', 'Foot', 'ToeBase')):
            acc += _xsum(P, S + b); dy, dz = _rot(v, acc); pz += dz; low = min(low, pz)
            rz += v[1]; rest_low = min(rest_low, rz)
        lows.append(low - rest_low)
    loc = P.loc.get('Hips', Vector((0, 0, 0)))
    P.move('Hips', (loc.x, loc.y, -min(lows) + extra))
    return P

def pose_idle(t):
    P = Pose(); stance(P)
    br = sn(2 * t - 0.25)                          # respiração: duas por ciclo (+1 = peito cheio)
    ins = 0.5 + 0.5 * br
    lag = 0.5 + 0.5 * sn(2 * t - 0.25 - 0.09)     # a pelagem vem atrás do peito
    lag2 = 0.5 + 0.5 * sn(2 * t - 0.25 - 0.16)
    sh = sn(t)
    P.move('Hips', (0.012 * sh, 0, 0.006 * br))
    P.add('Hips', (Y, 1.5 * sh))
    P.add('Spine', (X, 1.0 * br)); P.add('Spine1', (X, 2.4 * br)); P.add('Spine2', (X, 2.6 * br))
    # cabeça: fareja (sobe e desce rápido) e olha devagar para os lados
    look = win(t, 0.1, 0.25) - win(t, 0.5, 0.65) - (win(t, 0.62, 0.75) - win(t, 0.9, 1.0))
    sniff = math.exp(-((t - 0.42) / 0.035) ** 2) + math.exp(-((t - 0.5) / 0.035) ** 2)
    P.add('Neck', (X, -1.8 * br + 3 * sniff), (Z, 10 * look)); P.add('Head', (X, -1.5 * br - 4 * sniff), (Z, 7 * look))
    P.add('Jaw', (X, 7 * (1 - ins) + 3 * math.exp(-((t - 0.78) / 0.05) ** 2)))     # bufa pela boca na expiração
    for s in (1, -1):
        P.side(s, 'Shoulder', (X, -2.4 * br), (Z, 2.0 * br))
        P.side(s, 'UpLeg', (X, -1.2 * s * sh)); P.side(s, 'Leg', (X, 2.0 * s * sh))
    arms(P, swing=(-2 + 2 * br + 2 * sn(t + 0.2), -2 + 2 * br - 2 * sn(t + 0.2)), elbow=(-10 - 3 * br, -10 - 3 * br), out=(3 + 2 * ins, 3 + 2 * ins))
    claws(P, 0.25 + 0.2 * (0.5 + 0.5 * sn(3 * t + 0.4)))
    # pelagem: levanta na inspiração, assenta depois (com atraso), e um tremor leve ao bufar
    fur(P, back=6 * lag - 3, sway=1.8 * sh, shoulder=(5 * lag2 - 1.5, 5 * lag2 - 1.5), chest=5 * lag - 2,
        flap=1.2 * math.exp(-((t - 0.8) / 0.06) ** 2))
    return P

def leg(ph, stride, lift):
    """passada pesada: no apoio a coxa vai de frente para trás com o joelho cedendo; no balanço o pé sobe pouco."""
    thigh = -stride * cs(ph)
    if ph < 0.5:
        u = ph / 0.5; knee = 10 + 12 * math.sin(math.pi * u); foot = -5 * math.sin(math.pi * u) + 8 * smooth(clamp01((u - 0.6) / 0.4)); toe = -6 * smooth(clamp01((u - 0.65) / 0.35))
    else:
        u = (ph - 0.5) / 0.5; knee = 12 + lift * math.sin(math.pi * u) ** 0.9; foot = 8 * (1 - smooth(clamp01(u / 0.3))) - lift * 0.4 * math.sin(math.pi * u); toe = -6 * (1 - smooth(clamp01(u / 0.25))) + 8 * math.sin(math.pi * u)
    return thigh, knee, foot, toe

def pose_walk(t):
    P = Pose(); stance(P)
    for s, off in ((1, 0.0), (-1, 0.5)):
        a, k, f, toe = leg((t + off) % 1.0, 20, 30)
        P.side(s, 'UpLeg', (X, a), (Y, -3 * s)); P.side(s, 'Leg', (X, k)); P.side(s, 'Foot', (X, f)); P.side(s, 'ToeBase', (X, toe))
    bounce = 0.5 + 0.5 * cs(2 * t - 0.1)          # 1 = no alto do passo
    P.move('Hips', (0.03 * sn(t - 0.08), 0, -0.03 * (1 - bounce)))
    P.add('Hips', (Z, 7 * cs(t)), (Y, 6 * sn(t)), (X, -4))
    P.add('Spine', (Z, -3 * cs(t - 0.04)), (Y, -3 * sn(t - 0.04))); P.add('Spine1', (Z, -3 * cs(t - 0.07)), (X, -1.5 * bounce)); P.add('Spine2', (Z, -2 * cs(t - 0.1)), (Y, -2 * sn(t - 0.1)))
    P.add('Neck', (X, 3 + 2 * bounce), (Z, 3 * cs(t - 0.14))); P.add('Head', (X, 2 - 3 * cs(2 * t - 0.3)), (Z, 2 * cs(t - 0.16)))
    P.add('Jaw', (X, 4 + 3 * max(0, sn(2 * t))))
    aw = 16
    arms(P, swing=(-4 + aw * cs(t - 0.08), -4 - aw * cs(t - 0.08)), elbow=(-14 - 14 * max(0, -cs(t - 0.18)), -14 - 14 * max(0, cs(t - 0.18))), out=(5 + 2 * sn(t), 5 - 2 * sn(t)), hand=(-6 + 8 * cs(t - 0.22), -6 - 8 * cs(t - 0.22)))
    claws(P, 0.3)
    for s in (1, -1): P.side(s, 'Shoulder', (X, -2 * s * cs(t - 0.05)))
    # pelagem: atrasada, sacode quando o pé bate (quadril desce) e balança contra o quadril
    lagb = cs(2 * t - 0.32)
    fur(P, back=2 + 4 * lagb, sway=-5 * cs(t - 0.2), shoulder=(3 + 4 * cs(t - 0.25), 3 - 4 * cs(t - 0.25)), chest=2 + 4 * cs(2 * t - 0.36),
        flap=2.5 * sn(2 * t - 0.4))
    return P

def bake(arm, name, fn, frames, loop=True, grounded=True):
    act = lib.new_action(arm, name)
    for f in range(frames + 1):
        t = f / frames
        P = fn(t % 1.0 if loop else t)
        if grounded: ground(P)
        lib.key_pose(arm, f + 1, P.r, P.loc)
    lib.push_nla(arm, act)

def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    obj = bpy.data.objects['troll_src']; obj.name = 'troll'
    bm = bmesh.new(); bm.from_mesh(obj.data); n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0008)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    print('costuras soldadas: %d -> %d vértices' % (n0, len(obj.data.vertices)))
    raw = [tuple(v.co) for v in obj.data.vertices]
    for v in obj.data.vertices: v.co = T(*v.co)
    obj.data.update()
    arm = build_rig()
    cls = classify(obj, raw)
    cls = split_classes(obj, cls)
    raw = [(v.co.x / SCALE, v.co.y / SCALE, v.co.z / SCALE + RAW_FLOOR) for v in obj.data.vertices]
    assign(obj, arm, raw, cls)
    smooth_weights(obj, cls, radius=0.03)
    fur_layer(obj, raw, cls)
    smooth_weights(obj, cls, radius=0.03, iters=2)
    lib.bind(obj, arm)
    mat = obj.active_material; mat.name = 'troll'
    mat['ramp'] = 'soft'; mat['rim'] = 0.08; mat['noOutline'] = True
    bsdf = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for inp in ('Metallic', 'Roughness'):
        for l in list(bsdf.inputs[inp].links): mat.node_tree.links.remove(l)
    bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = 0.75
    for img in bpy.data.images:
        if img.size[0] > 2048: img.scale(2048, 2048)
    bpy.context.scene.render.fps = FPS
    bake(arm, 'idle', pose_idle, 120)          # 4 s, duas respirações
    bake(arm, 'walk', pose_walk, 40)           # 1,33 s por ciclo de passos
    print('triângulos', lib.tri_count(obj))
    for o in bpy.context.scene.objects: o.select_set(o in (obj, arm))
    path = os.path.join(OUT, 'char_troll.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_animations=True,
                              export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_skins=True, export_def_bones=False,
                              export_image_format='JPEG', export_jpeg_quality=88)
    print('GLB: %.1f MB' % (os.path.getsize(path) / 1e6))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'fontes', 'blender', 'troll_rig.blend'))

if __name__ == '__main__':
    main()
