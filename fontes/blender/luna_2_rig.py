"""Etapa 2 da Luna (golden retriever de armadura, mascote do grupo): escala, esqueleto de quadrúpede, pesos,
animações e exportação.

Entrada: fontes/blender/luna_reduzido.blend (etapa 1: 4,75 mi -> 70 mil triângulos).
Saída:   public/assets/characters/luna/char_luna.glb

O modelo recebido vem girado uns 25° no chão: aqui ele é endireitado (focinho para -y) antes de tudo.
Esqueleto de cão: quadril, coluna em três partes, pescoço, cabeça, mandíbula e orelhas; cauda em 4 ossos;
patas da frente (escápula, braço, antebraço, pata) e de trás (coxa, canela, jarrete, pata).
Pelagem e pano com ossos próprios, somados por cima do corpo:
  FurChest1..2  a juba do peito, embaixo do pescoço
  FurBelly1..2  a franja da barriga
  Cape1..3      a capa vermelha caída do lado direito
Animações (30 quadros por segundo):
  idle    4 s: respira ofegante (língua de fora), a juba do peito e a franja da barriga sobem e descem com atraso,
          rabo abanando, orelhas mexendo, olha em volta e inclina a cabeça
  walk    1 s: trote (patas em diagonal)
  run     0,53 s: galope: a coluna encolhe e estica, as orelhas e o rabo vão para trás, a pelagem e a capa voam
  attack  1 s: mordida (recua, salta com a boca aberta e fecha)
  bark    1 s: latido (dois latidos com o peito)
Os pés tocam o chão: depois de cada pose, o quadril sobe ou desce até a pata mais baixa encostar (y = 0).
"""
import math, os, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from kaira import Pose, X, Y, Z
from guy_2_rig import smooth_weights

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'fontes', 'blender', 'luna_reduzido.blend')
OUT = os.path.join(ROOT, 'public', 'assets', 'characters', 'luna')
os.makedirs(OUT, exist_ok=True)

GIRO = -25.5                                         # endireita o modelo recebido (graus em z)
HEIGHT = float(os.environ.get('ALTURA', '1.0'))      # alto da cabeça a 1 m: um cão grande de armadura
RAW_TOP = 0.647
SCALE = HEIGHT / RAW_TOP
CX = 0.02                                            # o meio do corpo em x (o modelo não é centrado)
def T(x, y, z): return Vector((x * SCALE, y * SCALE, z * SCALE))

# articulações medidas nas vistas (já endireitadas; frente = -y; a esquerda da Luna é +x)
J = {
    'hips': (CX, 0.20, 0.40), 'spine': (CX, 0.06, 0.42), 'chest': (CX, -0.10, 0.43), 'neck0': (CX, -0.24, 0.44),
    'neck1': (CX, -0.33, 0.52), 'headtip': (CX, -0.53, 0.50), 'jaw0': (CX, -0.38, 0.47), 'jaw1': (CX, -0.50, 0.46),
    'ear0': (0.08, -0.30, 0.58), 'ear1': (0.11, -0.28, 0.44),
    'tail': [(CX, 0.22, 0.42), (CX, 0.32, 0.50), (CX, 0.42, 0.52), (CX, 0.52, 0.46), (CX, 0.58, 0.40)],
    'scap': (0.07, -0.20, 0.42), 'sh': (0.11, -0.32, 0.30), 'el': (0.12, -0.30, 0.19), 'wr': (0.12, -0.31, 0.07), 'ftoe': (0.12, -0.38, 0.01),
    'hip': (0.10, 0.14, 0.34), 'kn': (0.12, 0.11, 0.20), 'hock': (0.12, 0.20, 0.08), 'rtoe': (0.12, 0.11, 0.01),
}
def jp(n, s=1):
    x, y, z = J[n]; return T(CX + (x - CX) * s, y, z)
FUR = {
    'FurChest': [(CX, -0.34, 0.42), (CX, -0.40, 0.30), (CX, -0.38, 0.18)],
    'FurBelly': [(CX, -0.06, 0.30), (CX, 0.00, 0.22), (CX, 0.04, 0.13)],
    'Cape': [(-0.06, 0.02, 0.43), (-0.17, 0.10, 0.32), (-0.23, 0.17, 0.20), (-0.25, 0.22, 0.10)],
}

def build_rig():
    ad = bpy.data.armatures.new('luna_rig'); arm = lib.link(bpy.data.objects.new('luna_rig', ad))
    lib.activate(arm); bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
    def bone(name, head, tail, parent=None, connect=False, deform=True):
        b = eb.new(name); b.head = head; b.tail = tail
        if parent: b.parent = eb[parent]; b.use_connect = connect
        b.use_deform = deform
    bone('Hips', jp('hips'), jp('spine'))
    bone('Spine', jp('spine'), jp('chest'), 'Hips', True)
    bone('Chest', jp('chest'), jp('neck0'), 'Spine', True)
    bone('Neck', jp('neck0'), jp('neck1'), 'Chest', True)
    bone('Head', jp('neck1'), jp('headtip'), 'Neck', True)
    bone('Jaw', jp('jaw0'), jp('jaw1'), 'Head')
    tl = [T(*p) for p in J['tail']]
    for i in range(4): bone(f'Tail{i + 1}', tl[i], tl[i + 1], 'Hips' if i == 0 else f'Tail{i}', i > 0)
    for s, P in ((1, 'Left'), (-1, 'Right')):
        bone(P + 'Ear', jp('ear0', s), jp('ear1', s), 'Head')
        bone(P + 'Scapula', jp('scap', s), jp('sh', s), 'Chest')
        bone(P + 'FrontUpper', jp('sh', s), jp('el', s), P + 'Scapula', True)
        bone(P + 'FrontLower', jp('el', s), jp('wr', s), P + 'FrontUpper', True)
        bone(P + 'FrontPaw', jp('wr', s), jp('ftoe', s), P + 'FrontLower', True)
        bone(P + 'Thigh', jp('hip', s), jp('kn', s), 'Hips')
        bone(P + 'Shin', jp('kn', s), jp('hock', s), P + 'Thigh', True)
        bone(P + 'Hock', jp('hock', s), jp('rtoe', s), P + 'Shin', True)
    for nome, pai in (('FurChest', 'Neck'), ('FurBelly', 'Spine'), ('Cape', 'Spine')):
        pts = FUR[nome]
        for i in range(len(pts) - 1):
            bone(f'{nome}{i + 1}', T(*pts[i]), T(*pts[i + 1]), pai if i == 0 else f'{nome}{i}', i > 0)
    bone('socket_head', T(CX, -0.4, 0.62), T(CX, -0.4, 0.7), 'Head', deform=False)
    bone('socket_back', T(CX, 0.0, 0.48), T(CX, 0.0, 0.56), 'Spine', deform=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

def segs_of(arm):
    return {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones if b.use_deform}

def classify(obj, raw):
    out = []
    for (x, y, z) in raw:
        ax = x - CX
        if y < -0.30 and z > 0.40: c = 'cabeca'
        elif y > 0.23 and z > 0.30: c = 'cauda'
        elif ax < -0.12 and 0.08 < z < 0.44 and -0.12 < y < 0.32 and not (z < 0.26 and abs(y - 0.15) < 0.1 and ax > -0.2): c = 'capa'
        elif z < 0.27 and -0.46 < y < -0.18 and abs(ax) > 0.02: c = 'frente'
        elif z < 0.27 and 0.02 < y < 0.30 and abs(ax) > 0.02: c = 'tras'
        else: c = 'tronco'
        out.append(c)
    return out

TRONCO = ['Hips', 'Spine', 'Chest', 'Neck'] + [p + n for p in ('Left', 'Right') for n in ('Scapula', 'FrontUpper', 'Thigh')]
def assign(obj, arm, raw, cls):
    segs = segs_of(arm)
    for n in segs: obj.vertex_groups.new(name=n)
    for v, (x, y, z), c in zip(obj.data.vertices, raw, cls):
        p = v.co; S = 'Left' if x > CX else 'Right'
        cand = {'cabeca': ['Neck', 'Head', 'Jaw', 'LeftEar', 'RightEar'], 'cauda': ['Hips', 'Tail1', 'Tail2', 'Tail3', 'Tail4'],
                'capa': ['Spine', 'Hips', 'Cape1', 'Cape2', 'Cape3'], 'tronco': TRONCO,
                'frente': [S + 'Scapula', S + 'FrontUpper', S + 'FrontLower', S + 'FrontPaw'], 'tras': ['Hips', S + 'Thigh', S + 'Shin', S + 'Hock']}[c]
        sig = 0.025 * SCALE
        bias = {'Hips': 1.15, 'Jaw': 1.3, 'LeftEar': 1.1, 'RightEar': 1.1}
        ds = [(lib.seg_dist(p, *segs[n]) * bias.get(n, 1.0), n) for n in cand]
        if c == 'cabeca':
            if not (y < -0.40 and z < 0.475): ds = [d for d in ds if d[1] != 'Jaw']            # só o queixo vai com a mandíbula
            if not (abs(x - CX) > 0.06 and y > -0.36 and z < 0.58): ds = [d for d in ds if 'Ear' not in d[1]]
        dmin = min(d for d, _ in ds)
        for d, n in ds:
            w = math.exp(-((d - dmin) / sig) ** 2)
            if w > 0.01: obj.vertex_groups[n].add([v.index], w, 'REPLACE')

def fur_layer(obj, raw, cls):
    me = obj.data; nv = len(me.vertices); groups = {g.name: g.index for g in obj.vertex_groups}
    W = np.zeros((nv, len(groups)), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    raw = np.array(raw); x, y, z = raw[:, 0], raw[:, 1], raw[:, 2]; ax = np.abs(x - CX); cls = np.array(cls)
    sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0, 1))
    co = np.array([v.co[:] for v in me.vertices])
    def chain(nome, pts, mask, amt):
        P = [np.array(T(*q)) for q in pts]
        best = np.full(nv, 1e9); bi = np.zeros(nv, int); tt = np.zeros(nv)
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]; ab = b - a
            t = np.clip(((co - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(co - (a + t[:, None] * ab), axis=1)
            upd = d < best; best[upd] = d[upd]; bi[upd] = i; tt[upd] = (i + t[upd]) / (len(P) - 1)
        f = mask * amt * (0.3 + 0.7 * tt)
        for i in range(len(P) - 1):
            gi = groups[f'{nome}{i + 1}']; sel = (bi == i) & (f > 0.01)
            W[sel] *= (1 - f[sel])[:, None]; W[sel, gi] += f[sel]
    # juba do peito: na frente do peito, abaixo do pescoço
    chest = sm(-0.30, -0.36, y) * sm(0.14, 0.24, z) * (z < 0.47) * sm(0.16, 0.08, ax) * np.isin(cls, ['tronco', 'cabeca'])
    chain('FurChest', FUR['FurChest'], chest, 0.6)
    # franja da barriga: pelo pendurado embaixo do tronco
    belly = sm(0.30, 0.22, z) * sm(0.10, 0.16, z) * sm(-0.22, -0.14, y) * sm(0.16, 0.10, y) * (cls == 'tronco')
    chain('FurBelly', FUR['FurBelly'], belly, 0.55)
    for gi in range(len(groups)): obj.vertex_groups[gi].remove(list(range(nv)))
    top = np.argsort(-W, axis=1)[:, :4]
    for vi in range(nv):
        ws = W[vi, top[vi]]; ws = ws / max(ws.sum(), 1e-6)
        for gi, w in zip(top[vi], ws):
            if w > 0.01: obj.vertex_groups[int(gi)].add([vi], float(w), 'REPLACE')
    print('pelagem: peito %d, barriga %d vértices' % ((chest > 0.05).sum(), (belly > 0.05).sum()))

def topo_smooth(obj, iters=4, keep=4, lock=()):
    """suaviza os pesos pelas arestas da malha (vizinhos de verdade, de qualquer classe): um triângulo não fica
    com um canto num osso e outro canto noutro osso que mexe ao contrário (era o que fazia as "lascas" esticadas)."""
    from scipy.sparse import coo_matrix, diags
    me = obj.data; nv = len(me.vertices); ng = len(obj.vertex_groups)
    W = np.zeros((nv, ng), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
    A = A + diags(np.ones(nv)); A = diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    fix = np.zeros(nv, bool)
    for gname in lock:
        if gname in obj.vertex_groups: fix |= W[:, obj.vertex_groups[gname].index] > 0.98
    W0 = W.copy()
    for _ in range(iters): W = A @ W; W[fix] = W0[fix]
    for gi in range(ng): obj.vertex_groups[gi].remove(list(range(nv)))
    top = np.argsort(-W, axis=1)[:, :keep]
    for vi in range(nv):
        ws = W[vi, top[vi]]; ws = ws / max(ws.sum(), 1e-6)
        for gi, w in zip(top[vi], ws):
            if w > 0.01: obj.vertex_groups[int(gi)].add([vi], float(w), 'REPLACE')

SOLTO = {frozenset(p) for p in (('frente', 'tras'), ('capa', 'tras'), ('capa', 'frente'), ('cauda', 'capa'))}
def split_classes(obj, cls):
    from collections import Counter
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
    fcls = {f.index: Counter(cls[v.index] for v in f.verts).most_common(1)[0][0] for f in bm.faces}
    cut = [e for e in bm.edges if len(e.link_faces) == 2 and frozenset((fcls[e.link_faces[0].index], fcls[e.link_faces[1].index])) in SOLTO]
    bmesh.ops.split_edges(bm, edges=cut)
    bm.verts.index_update(); bm.verts.ensure_lookup_table()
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
smooth = lambda u: u * u * (3 - 2 * u)
clamp01 = lambda u: max(0.0, min(1.0, u))
def win(t, a, b): return smooth(clamp01((t - a) / (b - a)))
def pulse(t, c, w): return math.exp(-((t - c) / w) ** 2)
# rotações no espaço do esqueleto: X + = pata para trás / cabeça para baixo / rabo para cima; Z + = vira para a esquerda (+x)

def tail(P, wag=0.0, up=0.0, ph=0.0, t=0.0, freq=1.0, back=0.0):
    for i in range(1, 5):
        P.add(f'Tail{i}', (X, up * (0.6 if i == 1 else 0.3) - back * 0.25 * i), (Z, wag * (0.5 + 0.25 * i) * sn(freq * t - ph - 0.07 * i)))

def fur(P, chest=0.0, belly=0.0, cape=0.0, cape_side=0.0, flap=0.0):
    """chest/belly > 0 afasta a pelagem do corpo (para a frente/baixo); cape > 0 levanta a capa para trás."""
    for i in (1, 2):
        P.add(f'FurChest{i}', (X, -chest * (0.6 + 0.4 * i) + flap * 0.5 * i))
        P.add(f'FurBelly{i}', (X, belly * (0.6 + 0.4 * i) - flap * 0.4 * i))
    for i in (1, 2, 3):
        P.add(f'Cape{i}', (X, cape * (0.4 + 0.3 * i) + flap * 0.4 * i), (Y, -cape_side * (0.5 + 0.3 * i)))

def leg_front(P, s, swing, bend=0.0, paw=0.0):
    P.side(s, 'FrontUpper', (X, swing)); P.side(s, 'FrontLower', (X, -bend)); P.side(s, 'FrontPaw', (X, paw))
def leg_rear(P, s, swing, bend=0.0, paw=0.0):
    P.side(s, 'Thigh', (X, swing)); P.side(s, 'Shin', (X, bend)); P.side(s, 'Hock', (X, paw - bend * 0.5))

def pose_idle(t):
    P = Pose()
    br = sn(4 * t)                           # ofegante: 4 respirações por ciclo
    lag = sn(4 * t - 0.12)
    P.add('Spine', (X, 0.8 * br)); P.add('Chest', (X, -1.2 * br))
    look = win(t, 0.08, 0.2) - win(t, 0.32, 0.42) - (win(t, 0.62, 0.72) - win(t, 0.86, 0.96))
    tilt = win(t, 0.44, 0.5) - win(t, 0.56, 0.62)
    P.add('Neck', (X, -2 - 1.2 * br), (Z, 12 * look)); P.add('Head', (X, 1.5 * br), (Z, 8 * look), (Y, 14 * tilt))
    P.add('Jaw', (X, 9 + 4 * br))            # boca entreaberta, ofegando
    tw = pulse(t, 0.25, 0.03) + pulse(t, 0.72, 0.03)
    for s in (1, -1): P.side(s, 'Ear', (X, -10 * tw - 6 * tilt * s), (Z, 6 * tw))
    P.add('Hips', (Y, 1.5 * sn(t)))
    tail(P, wag=26, up=6, t=t, freq=4)
    fur(P, chest=4 * lag + 1, belly=3 * lag + 1, cape=1.5 * sn(t), cape_side=2 * sn(2 * t + 0.2))
    return P

def pose_walk(t):   # trote: pata dianteira esquerda junto com a traseira direita
    P = Pose()
    for s, ph in ((1, 0.0), (-1, 0.5)):
        a = (t + ph) % 1.0; sw = cs(a)   # +1 = pata à frente
        lift = max(0.0, sn(a + 0.25))      # na fase de balanço a pata sobe
        leg_front(P, s, -22 * sw, bend=50 * lift ** 1.4, paw=30 * lift)
        b = (t + ph + 0.5) % 1.0; sw2 = cs(b); lift2 = max(0.0, sn(b + 0.25))
        leg_rear(P, s, -20 * sw2, bend=-40 * lift2, paw=-35 * lift2)
    bob = cs(2 * t)
    P.move('Hips', (0, 0, 0.015 * bob))
    P.add('Spine', (Z, 2 * sn(t))); P.add('Chest', (Z, -2 * sn(t)))
    P.add('Neck', (X, -3 + 2 * cs(2 * t - 0.1))); P.add('Head', (X, 2 * cs(2 * t - 0.15)), (Z, 2 * sn(t)))
    P.add('Jaw', (X, 8 + 2 * cs(2 * t)))
    for s in (1, -1): P.side(s, 'Ear', (X, 6 * cs(2 * t - 0.2)))
    tail(P, wag=14, up=4, t=t, freq=2)
    fur(P, chest=3 * cs(2 * t - 0.25), belly=3 * cs(2 * t - 0.3), cape=5 + 3 * cs(2 * t - 0.3), cape_side=3 * sn(t - 0.2), flap=2 * sn(2 * t - 0.35))
    return P

def pose_run(t):   # galope: traseiras empurram juntas (um pouco defasadas), dianteiras alcançam juntas
    P = Pose()
    flex = cs(t)                                  # +1 = encolhida (patas juntas embaixo), -1 = esticada (voo)
    for s, d in ((1, 0.0), (-1, 0.08)):
        a = (t + d) % 1.0
        sw = cs(a + 0.25)                          # dianteiras: à frente quando o corpo estica
        liftf = max(0.0, sn(a - 0.05))
        leg_front(P, s, -38 * sw - 4, bend=70 * liftf ** 1.2, paw=40 * liftf)
        b = (t + d + 0.5) % 1.0
        sw2 = cs(b + 0.25); liftr = max(0.0, sn(b - 0.05))
        leg_rear(P, s, -34 * sw2 + 4, bend=-50 * liftr, paw=-40 * liftr)
    P.add('Hips', (X, 7 * flex)); P.add('Spine', (X, -5 * flex)); P.add('Chest', (X, 5 * flex))
    P.move('Hips', (0, 0, 0.05 * max(0.0, -flex)))
    P.add('Neck', (X, -6 - 6 * flex)); P.add('Head', (X, 6 * flex))
    P.add('Jaw', (X, 14 + 4 * flex))
    for s in (1, -1): P.side(s, 'Ear', (X, 25 + 10 * cs(t - 0.15)), (Z, -10))
    tail(P, wag=6, up=-8, t=t, freq=1, back=18 + 6 * cs(t - 0.2))
    fur(P, chest=-6 + 5 * cs(t - 0.2), belly=-4 + 5 * cs(t - 0.25), cape=22 + 8 * cs(t - 0.25), cape_side=6, flap=6 * sn(t - 0.3))
    return P

def pose_attack(t):   # mordida: recua, salta para a frente com a boca bem aberta, fecha e volta
    P = Pose()
    back = win(t, 0.0, 0.25) * (1 - win(t, 0.3, 0.42))
    lunge = win(t, 0.3, 0.42) * (1 - win(t, 0.62, 0.95))
    open_ = win(t, 0.18, 0.36) * (1 - win(t, 0.42, 0.48))
    for s in (1, -1):
        leg_front(P, s, 12 * back - 18 * lunge, bend=20 * back, paw=8 * back)
        leg_rear(P, s, -10 * back + 14 * lunge, bend=-25 * back)
    P.move('Hips', (0, 0.12 * back - 0.16 * lunge, -0.05 * back))
    P.add('Hips', (X, -4 * back)); P.add('Chest', (X, 4 * lunge))
    P.add('Neck', (X, -8 * back + 10 * lunge)); P.add('Head', (X, -6 * back + 6 * lunge))
    P.add('Jaw', (X, 6 + 34 * open_))
    for s in (1, -1): P.side(s, 'Ear', (X, 20 * lunge - 10 * back))
    tail(P, wag=4, up=18 * back + 8 * lunge, t=t, freq=3)
    fur(P, chest=-4 * lunge + 3 * back, belly=2 * back, cape=10 * lunge, flap=5 * lunge)
    return P

def pose_bark(t):   # dois latidos: o peito empurra, a cabeça sobe e a boca abre
    P = Pose()
    b = pulse(t, 0.28, 0.07) + pulse(t, 0.62, 0.07)
    for s in (1, -1):
        leg_front(P, s, -4 * b, bend=6 * b)
    P.add('Chest', (X, -4 * b)); P.add('Neck', (X, -10 * b - 4)); P.add('Head', (X, -6 * b))
    P.add('Jaw', (X, 8 + 32 * b))
    for s in (1, -1): P.side(s, 'Ear', (X, -12 * b), (Z, 8 * b))
    tail(P, wag=20, up=22, t=t, freq=3)
    fur(P, chest=6 * b, belly=3 * b, flap=4 * b)
    return P

PAWS = ['LeftFrontPaw', 'RightFrontPaw', 'LeftHock', 'RightHock']
def ground_frame(arm, frame, P):
    """mede a pata mais baixa e sobe/desce o quadril para ela encostar no chão."""
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    low = min((arm.matrix_world @ arm.pose.bones[b].tail).z for b in PAWS)
    rest = min((arm.matrix_world @ arm.data.bones[b].tail_local).z for b in PAWS)
    loc = P.loc.get('Hips', Vector((0, 0, 0)))
    P.move('Hips', (loc.x, loc.y, loc.z - (low - rest)))
    lib.key_pose(arm, frame, P.r, P.loc)

def bake(arm, name, fn, frames, loop=True):
    act = lib.new_action(arm, name)
    for f in range(frames + 1):
        t = f / frames
        P = fn(t % 1.0 if loop else t)
        lib.key_pose(arm, f + 1, P.r, P.loc)
        ground_frame(arm, f + 1, P)
    lib.push_nla(arm, act)

def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    obj = bpy.data.objects['luna_src']; obj.name = 'luna'
    obj.data.transform(Matrix.Rotation(math.radians(GIRO), 4, 'Z')); obj.data.update()
    bm = bmesh.new(); bm.from_mesh(obj.data); n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    print('costuras soldadas: %d -> %d vértices' % (n0, len(obj.data.vertices)))
    raw = [tuple(v.co) for v in obj.data.vertices]
    for v in obj.data.vertices: v.co = T(*v.co)
    obj.data.update()
    arm = build_rig()
    cls = classify(obj, raw)
    from collections import Counter; print('classes:', Counter(cls))
    cls = split_classes(obj, cls)
    raw = [(v.co.x / SCALE, v.co.y / SCALE, v.co.z / SCALE) for v in obj.data.vertices]
    assign(obj, arm, raw, cls)
    smooth_weights(obj, cls, radius=0.025)
    fur_layer(obj, raw, cls)
    smooth_weights(obj, cls, radius=0.02, iters=2)
    topo_smooth(obj, iters=5)
    lib.bind(obj, arm)
    mat = obj.active_material; mat.name = 'luna'
    mat['ramp'] = 'soft'; mat['rim'] = 0.12; mat['noOutline'] = True
    bsdf = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for inp in ('Metallic', 'Roughness'):
        for l in list(bsdf.inputs[inp].links): mat.node_tree.links.remove(l)
    bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = 0.7
    for img in bpy.data.images:
        if img.size[0] > 2048: img.scale(2048, 2048)
    bpy.context.scene.render.fps = FPS
    bake(arm, 'idle', pose_idle, 120)
    bake(arm, 'walk', pose_walk, 30)
    bake(arm, 'run', pose_run, 16)
    bake(arm, 'attack', pose_attack, 30, loop=False)
    bake(arm, 'bark', pose_bark, 30, loop=False)
    print('triângulos', lib.tri_count(obj))
    for o in bpy.context.scene.objects: o.select_set(o in (obj, arm))
    path = os.path.join(OUT, 'char_luna.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_animations=True,
                              export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_skins=True, export_def_bones=False,
                              export_image_format='JPEG', export_jpeg_quality=88)
    print('GLB: %.1f MB' % (os.path.getsize(path) / 1e6))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'fontes', 'blender', 'luna_rig.blend'))

if __name__ == '__main__':
    main()
