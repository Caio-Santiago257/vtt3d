"""NPCs do Observatório de Letarion: nove personagens feitos do zero por script, com esqueleto e animações.

Rodar:   python3 fontes/blender/npcs_letarion.py            (todos)
         python3 fontes/blender/npcs_letarion.py pip        (só um)
Saída:   public/assets/characters/npcs/npc_<id>.glb  (+ fontes/blender/npcs/<id>.blend)

Estilo: o mesmo das heroínas feitas por script (material de faixas 'anime', contorno, cabeça grande), mas simples:
cada NPC é montado de peças (tubos, anéis empilhados, esferas) e tem silhueta, cores, cabelo, barba, chapéu e objetos
próprios. Todos usam o mesmo esqueleto (nomes de ossos iguais aos dos heróis) e as mesmas funções de animação.

Personagens:
  ysolde      astrônoma-chefe: senhora alta, túnica azul-noite com estrelas, coque branco, óculos, caderno
  bartolomeu  bibliotecário: velho barrigudo, túnica marrom, careca de barba longa branca, óculos, livro na mão
  pip         aprendiz gnomo: gorro vermelho pontudo, túnica verde, carrega uma pilha de livros
  merinda     alquimista: vestido verde-musgo, avental de couro, rabo de cavalo ruivo, óculos de proteção, concha
  corvin      recepcionista: colete vermelho, camisa branca, bigode, cabelo preto penteado
  thalia      visitante elfa: vestido verde, capa azul, cabelo loiro longo, orelhas pontudas
  osric       viajante: casaco longo cinza, capuz baixado, mochila, cajado, barba castanha
  brann       barqueiro anão: camisa listrada, gorro de lã azul, barba ruiva trançada
  garrick     guarda: tabardo azul com o brasão do observatório, cota de malha, chapéu de ferro e lança

Animações (30 quadros/s): idle, walk e as poses paradas de cada um:
  olhar (mão no queixo, olhando para cima), olhar_ceu (mãos para trás, olhando o céu), ler (livro aberto à frente),
  anotar (escreve no caderno), conversar (gesticula), mexer (mexe o caldeirão), trabalhar (mãos na bancada),
  idle_carregar / walk_carregar (Pip, com a pilha de livros).
"""
import math, os, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'public', 'assets', 'characters', 'npcs')
BL = os.path.join(ROOT, 'fontes', 'blender', 'npcs')
os.makedirs(OUT, exist_ok=True); os.makedirs(BL, exist_ok=True)

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def lin(c): return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
TAU = 2 * math.pi

# ================================================================ PERSONAGENS
NPCS = {
    'ysolde': dict(H=1.70, larg=0.92, cab=1.0, roupa='tunica', cor='#1d2a5c', estampa='estrelas', faixa='#d8b25a', pele='#f1d6be',
                   cabelo='#ecebf2', penteado='coque', oculos=True, olhos='#5a7ab0', velha=True, mulher=True, manga='larga',
                   props=['caderno'], clips=['olhar_ceu', 'anotar', 'olhar']),
    'bartolomeu': dict(H=1.62, larg=1.05, barriga=0.35, cab=1.0, roupa='tunica', cor='#6b4a2e', faixa='#8a2a2a', pele='#ebc8a8',
                       cabelo='#dedede', penteado='careca', barba='longa', oculos=True, olhos='#4a3a2a', velha=True, manga='larga',
                       corcunda=8, props=['livro'], clips=['ler', 'olhar']),
    'pip': dict(H=1.00, larg=1.15, cab=1.3, roupa='calca', cor='#3f7a3a', calca='#6a4a2a', bota='#4a2e1a', pele='#f4cfae', cabelo='#7a4a22',
                penteado='curto', chapeu='gorro_pontudo', chapeu_cor='#b8322f', nariz=1.8, olhos='#3a6a3a', faixa='#c8a040',
                props=['pilha'], clips=['idle_carregar', 'walk_carregar'], parado='idle_carregar', andar='walk_carregar'),
    'merinda': dict(H=1.66, larg=0.95, cab=1.0, roupa='tunica', cor='#4a5e48', avental='#7a4a2a', pele='#f2d2b8', cabelo='#b8502a',
                    penteado='rabo', oculos_testa=True, olhos='#3a7a5a', mulher=True, manga='justa', manga_cor='#e8dcc0', faixa='#3a2a1a',
                    props=['concha'], clips=['mexer', 'trabalhar', 'olhar']),
    'corvin': dict(H=1.78, larg=1.0, cab=1.0, roupa='calca', cor='#eeeae0', colete='#8a2228', calca='#2a2a35', bota='#1e1a18', pele='#e2b994',
                   cabelo='#1e1a1a', penteado='curto', bigode=True, olhos='#2a2a2a', faixa='#d8b25a', clips=['conversar', 'olhar']),
    'thalia': dict(H=1.75, larg=0.86, cab=1.0, roupa='tunica', cor='#3a7a5a', capa='#2a4a7a', faixa='#d8c070', pele='#f5ddc8', cabelo='#ead27e',
                   penteado='longo', orelhas=True, olhos='#4aa07a', mulher=True, manga='justa', clips=['conversar', 'olhar']),
    'osric': dict(H=1.80, larg=1.05, cab=1.0, roupa='tunica', cor='#6f675e', faixa='#4a3a2a', pele='#d9ae8a', cabelo='#5a3a22', penteado='curto',
                  barba='cheia', capuz=True, mochila=True, olhos='#5a4a3a', manga='justa', props=['cajado'], segura='Left', clips=['conversar', 'olhar']),
    'brann': dict(H=1.35, larg=1.4, barriga=0.45, cab=1.1, roupa='calca', cor='#ffffff', estampa='listras', calca='#2a3a5a', bota='#3a2a1a',
                  pele='#e8b896', cabelo='#c0602a', penteado='curto', barba='trancada', chapeu='gorro', chapeu_cor='#2c4a8a', nariz=1.5,
                  olhos='#3a5a8a', faixa='#5a3a22', clips=['trabalhar', 'olhar']),
    'garrick': dict(H=1.84, larg=1.12, cab=1.0, roupa='calca', cor='#8a8a92', estampa='malha', tabardo='#22336e', calca='#3a3a3a', bota='#2a2018',
                    pele='#d8b08c', cabelo='#4a3a2a', penteado='curto', bigode=True, chapeu='elmo', chapeu_cor='#9aa0a8', olhos='#4a4a4a',
                    faixa='#5a3a22', props=['lanca'], segura='Right', clips=['olhar']),
}

# ================================================================ TEXTURAS (pintadas aqui e embutidas no GLB)
def arr_from(img): return np.asarray(img.convert('RGBA'), np.float32) / 255
def tex_rosto(P, S=256):
    """rosto pintado no estilo anime: olhos grandes com brilho, sobrancelhas, boca; rugas nos mais velhos"""
    pele = tuple(int(v * 255) for v in hexc(P['pele']))
    img = Image.new('RGBA', (S, S), pele + (255,)); d = ImageDraw.Draw(img)
    olho = tuple(int(v * 255) for v in hexc(P['olhos'])); cab = tuple(int(v * 255 * 0.75) for v in hexc(P['cabelo']))
    ey = int(S * 0.53); ex = int(S * 0.19); w = int(S * 0.075); h = int(S * 0.095 if not P.get('velha') else S * 0.075)
    for s in (-1, 1):
        cx = S // 2 + s * ex
        d.ellipse([cx - w, ey - h, cx + w, ey + h], fill=(250, 250, 250, 255))
        d.ellipse([cx - w * 0.78, ey - h * 0.85, cx + w * 0.78, ey + h], fill=olho + (255,))
        d.ellipse([cx - w * 0.4, ey - h * 0.35, cx + w * 0.4, ey + h * 0.6], fill=(25, 20, 30, 255))
        d.ellipse([cx - w * 0.55, ey - h * 0.75, cx - w * 0.05, ey - h * 0.2], fill=(255, 255, 255, 255))
        d.line([(cx - w * 1.15, ey - h * 1.0), (cx + w * 1.05, ey - h * 1.15)], fill=(40, 28, 26, 255), width=5)   # cílios de cima
        by = ey - h - int(S * 0.05)
        d.line([(cx - w * 1.1 * s * -1 if False else cx - w * 1.1, by + (4 if s > 0 else 0)), (cx + w * 1.1, by + (0 if s > 0 else 4))], fill=cab + (255,), width=6)   # sobrancelha
        if P.get('velha'):
            d.arc([cx - w * 1.2, ey + h * 0.4, cx + w * 1.2, ey + h * 1.6], 20, 160, fill=tuple(int(v * 0.8) for v in pele) + (255,), width=2)
            d.line([(cx + s * w * 1.25, ey - h * 0.2), (cx + s * w * 1.6, ey - h * 0.5)], fill=tuple(int(v * 0.8) for v in pele) + (255,), width=2)
    # nariz e boca
    d.arc([S // 2 - 6, int(S * 0.62), S // 2 + 6, int(S * 0.67)], 200, 340, fill=tuple(int(v * 0.75) for v in pele) + (255,), width=3)
    my = int(S * 0.74)
    d.arc([S // 2 - 16, my - 8, S // 2 + 16, my + 6], 20, 160, fill=(150, 70, 70, 255), width=4)
    for s in (-1, 1):   # bochechas coradas
        cx = S // 2 + s * int(S * 0.27); d.ellipse([cx - 14, int(S * 0.64), cx + 14, int(S * 0.68)], fill=(240, 150, 140, 110))
    return arr_from(img)

def tex_estampa(P, S=256):
    base = tuple(int(v * 255) for v in hexc(P['cor']))
    img = Image.new('RGBA', (S, S), base + (255,)); d = ImageDraw.Draw(img)
    e = P.get('estampa')
    if e == 'estrelas':
        rng = np.random.default_rng(7); ouro = tuple(int(v * 255) for v in hexc(P['faixa']))
        for _ in range(26):
            x, y = rng.random(2) * S; r = rng.uniform(3, 7)
            pts = []
            for k in range(10):
                a = k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.45
                pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
            d.polygon(pts, fill=ouro + (255,))
        for _ in range(60):
            x, y = rng.random(2) * S; d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(220, 220, 240, 255))
    elif e == 'listras':
        for k in range(0, S, 32): d.rectangle([0, k, S, k + 15], fill=(40, 70, 140, 255))
    elif e == 'malha':
        for y in range(0, S, 8):
            for x in range(0, S, 8): d.ellipse([x + (4 if (y // 8) % 2 else 0), y, x + 7 + (4 if (y // 8) % 2 else 0), y + 7], outline=(90, 90, 100, 255), width=2)
    return arr_from(img)

def tex_brasao(P, S=256):
    """tabardo do guarda: azul com a estrela de oito pontas do observatório"""
    base = tuple(int(v * 255) for v in hexc(P['tabardo']))
    img = Image.new('RGBA', (S, S), base + (255,)); d = ImageDraw.Draw(img)
    ouro = (214, 172, 82, 255)
    d.rectangle([4, 4, S - 5, S - 5], outline=ouro, width=8)
    cx, cy = S // 2, int(S * 0.42)
    for k in range(8):
        a = k * math.pi / 4; R = 60 if k % 2 == 0 else 34
        d.polygon([(cx, cy), (cx + math.cos(a - 0.25) * 14, cy + math.sin(a - 0.25) * 14), (cx + math.cos(a) * R, cy + math.sin(a) * R), (cx + math.cos(a + 0.25) * 14, cy + math.sin(a + 0.25) * 14)], fill=ouro)
    return arr_from(img)

# ================================================================ PEÇAS
def tubo(name, path, rs, N=10, caps=(True, True)):
    """tubo ao longo de um caminho; rs: raio (ou (rx, ry)) em cada ponto"""
    path = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(path):
        a = path[max(0, i - 1)]; b = path[min(len(path) - 1, i + 1)]
        d = (b - a).normalized()
        ref = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
        u1 = d.cross(ref).normalized(); u2 = d.cross(u1).normalized()
        r = rs[i]; rx, ry = (r, r) if not isinstance(r, tuple) else r
        rings.append([tuple(p + u1 * math.cos(TAU * k / N) * rx + u2 * math.sin(TAU * k / N) * ry) for k in range(N)])
    v, f, uv = lib.loft(rings, closed=True, cap_top=caps[1], cap_bottom=caps[0])
    return lib.mesh_obj(name, v, f, uv)
def pilha(name, aneis, N=14, caps=(True, True)):
    """anéis empilhados: (z, rx, ry, cy[, cx]) de baixo para cima"""
    rings = []
    for a in aneis:
        z, rx, ry, cy = a[:4]; cx = a[4] if len(a) > 4 else 0.0
        rings.append([(cx + math.cos(TAU * k / N) * rx, cy + math.sin(TAU * k / N) * ry, z) for k in range(N)])
    v, f, uv = lib.loft(rings, closed=True, cap_top=caps[1], cap_bottom=caps[0])
    return lib.mesh_obj(name, v, f, uv)
def esfera(name, c, r, seg=12, rings=8, sc=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * sc[0] + c[0], v.co.y * sc[1] + c[1], v.co.z * sc[2] + c[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return lib.link(bpy.data.objects.new(name, me))
def caixa(name, c, s, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    M_ = Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*s, 1))
    bmesh.ops.transform(bm, matrix=M_, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return lib.link(bpy.data.objects.new(name, me))
def anel(name, c, R, r, eixo='z', seg=16, tseg=6):
    bm = bmesh.new(); vs = []
    for i in range(seg):
        a = TAU * i / seg
        for j in range(tseg):
            b = TAU * j / tseg
            p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            if eixo == 'y': p = Vector((p.x, p.z, p.y))
            if eixo == 'x': p = Vector((p.z, p.y, p.x))
            vs.append(bm.verts.new(p + Vector(c)))
    for i in range(seg):
        for j in range(tseg):
            bm.faces.new((vs[i * tseg + j], vs[i * tseg + (j + 1) % tseg], vs[((i + 1) % seg) * tseg + (j + 1) % tseg], vs[((i + 1) % seg) * tseg + j]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return lib.link(bpy.data.objects.new(name, me))
def juntar(name, objs):
    objs = [o for o in objs if o]
    lib.activate(objs[0])
    for o in objs: o.select_set(True)
    bpy.ops.object.join(); objs[0].name = name
    return objs[0]

# ================================================================ MONTAGEM DE UM NPC
class Medidas:
    def __init__(self, P):
        H = P['H']; L = P['larg']; c = P.get('cab', 1.0)
        self.H, self.L = H, L
        anao = H < 1.45
        # proporções estilizadas (cabeça grande); anões e gnomos mais atarracados
        self.hr = H * 0.105 * c * (1.18 if anao else 1.0)                      # raio da cabeça
        self.hc = H - self.hr * 1.02                                          # centro da cabeça
        self.chin = self.hc - self.hr * 0.95
        # o tronco se ajusta embaixo da cabeça (cabeças grandes empurram ombros e peito para baixo)
        self.knee = H * (0.25 if anao else 0.27); self.hip = H * (0.44 if anao else 0.47)
        self.shoulder = min(H * (0.71 if anao else 0.73), self.chin - H * 0.025)
        self.neck = self.shoulder + 0.35 * (self.chin - self.shoulder)
        self.chest = self.shoulder - H * 0.08; self.waist = min(H * 0.55, self.chest - H * 0.085)
        ak = self.shoulder / (H * 0.73)                                       # braços proporcionais ao tronco
        self.sw = H * 0.12 * L; self.hw = H * 0.075 * L                       # meia largura de ombros e quadril
        self.leg_x = H * 0.05 * L
        dirA = Vector((math.sin(math.radians(9)), 0, -math.cos(math.radians(9))))
        self.S = Vector((self.sw, 0.0, self.shoulder - H * 0.015))
        self.E = self.S + dirA * H * 0.17 * ak
        self.W = self.E + Vector((math.sin(math.radians(6)), -0.012, -math.cos(math.radians(6)))) * H * 0.15 * ak
        self.Hd = self.W + Vector((0.004, -0.004, -1)).normalized() * H * 0.06 * ak
        self.ankle = H * 0.055
def side(v, s): return Vector((v.x * s, v.y, v.z))

def construir(nome, P):
    lib.reset()
    m = Medidas(P); H = m.H
    anime = dict(ramp='anime', rim=0.3, outline=0.0028)
    MAT = {}
    def mt(key, cor, **kw):
        if key not in MAT: MAT[key] = lib.material(f'{nome}_{key}', lin(hexc(cor)) if isinstance(cor, str) else cor, **{**anime, **kw})
        return MAT[key]
    rosto_img = lib.image_from_array(f'tx_{nome}_rosto', tex_rosto(P))
    m_rosto = lib.material(f'{nome}_rosto', (1, 1, 1, 1), image=rosto_img, **anime)
    m_pele = mt('pele', P['pele'])
    if P.get('estampa'):
        m_roupa = lib.material(f'{nome}_roupa', (1, 1, 1, 1), image=lib.image_from_array(f'tx_{nome}_roupa', tex_estampa(P)), **anime)
    else:
        m_roupa = mt('roupa', P['cor'])
    m_cabelo = mt('cabelo', P['cabelo'], spec=0.3, specSize=0.92, double=True)
    m_faixa = mt('faixa', P.get('faixa', '#5a3a22'))
    m_bota = mt('bota', P.get('bota', '#3a2a1a'))
    m_metal = mt('metal', '#a8acb4', spec=0.9, specSize=0.88, metallic=1.0, roughness=0.3)
    m_madeira = mt('madeira', '#6a4424')
    m_couro = mt('couro', '#6a3a22')
    partes = []   # (obj, ossos ou 'Head' ou nome de osso único)
    tunica = P['roupa'] == 'tunica'

    # ---- pernas (sempre: aparecem pelos pés na túnica e balançam por baixo dela)
    for s in (1, -1):
        hp = Vector((m.leg_x * s, 0, m.hip)); kn = Vector((m.leg_x * s, -0.005, m.knee)); an = Vector((m.leg_x * s, 0.005, m.ankle))
        r0 = H * 0.052 * (1.15 if H < 1.45 else 1.0); r1 = H * 0.038; r2 = H * 0.03
        perna = tubo(f'perna{s}', [hp + Vector((0, 0, 0.02)), (hp + kn) / 2, kn, an], [r0, r0 * 0.9, r1, r2], N=10)
        lib.set_material(perna, mt('calca', P.get('calca', P['cor'])) if not tunica else m_pele)
        partes.append((perna, [('Left' if s > 0 else 'Right') + b for b in ('UpLeg', 'Leg')] + ['Hips']))
        # bota/sapato
        pe = pilha(f'pe{s}', [(0.0, H * 0.04, H * 0.075, -H * 0.03, m.leg_x * s), (H * 0.045, H * 0.042, H * 0.07, -H * 0.025, m.leg_x * s),
                              (H * 0.09, H * 0.034, H * 0.04, 0.0, m.leg_x * s)], N=10)
        bota = tubo(f'cano{s}', [an + Vector((0, 0, -0.01)), an + Vector((0, 0, H * 0.08))], [r2 * 1.25, r2 * 1.2], N=10) if not tunica else None
        for o in (pe, bota):
            if o: lib.set_material(o, m_bota); partes.append((o, [('Left' if s > 0 else 'Right') + b for b in ('Foot', 'Leg')]))
    # ---- tronco
    b = P.get('barriga', 0.0)
    tor = pilha('tronco', [
        (m.hip - H * 0.04, m.hw * 1.05, H * 0.06, 0.0), (m.hip + H * 0.02, m.hw * 1.1, H * 0.065, -H * 0.005 * b),
        (m.waist, m.hw * (1.0 + 0.25 * b), H * (0.06 + 0.035 * b), -H * 0.02 * b), (m.chest, m.sw * 0.9, H * (0.072 + 0.02 * b), -H * 0.01 * b),
        (m.shoulder - H * 0.02, m.sw * 1.0, H * 0.062, 0.0), (m.shoulder + H * 0.012, m.sw * 0.6, H * 0.05, 0.0),
        (m.neck - H * 0.005, H * 0.028, H * 0.028, 0.0)], N=16)
    lib.set_material(tor, m_roupa)
    partes.append((tor, ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'LeftShoulder', 'RightShoulder']))
    pesc = tubo('pescoco', [(0, 0, m.neck - H * 0.01), (0, 0, m.chin + m.hr * 0.25)], [H * 0.036, H * 0.032], N=10)
    lib.set_material(pesc, m_pele); partes.append((pesc, ['Neck', 'Head']))
    # cinto/faixa
    cinto = anel('cinto', (0, -H * 0.01 * b, m.waist), m.hw * (1.0 + 0.25 * b) * 1.03, H * 0.012, seg=18, tseg=4)
    cinto.scale = (1, (H * (0.06 + 0.035 * b)) / (m.hw * (1.0 + 0.25 * b)), 1); lib.activate(cinto); bpy.ops.object.transform_apply(scale=True)
    lib.set_material(cinto, m_faixa); partes.append((cinto, ['Hips', 'Spine']))
    if P.get('corcunda'):
        pass
    # ---- túnica / vestido até o chão (balança com as pernas)
    if tunica:
        rb = m.hw * (1.0 + 0.25 * b)
        aneis = [(m.waist, rb * 1.04, H * (0.064 + 0.035 * b), -H * 0.02 * b)]
        for k in range(1, 6):
            t = k / 5; z = lerp_(m.waist, H * 0.025, t)
            aneis.append((z, rb * (1.04 + 0.55 * t) , H * (0.066 + 0.035 * b * (1 - t) + 0.05 * t), -H * 0.02 * b * (1 - t)))
        saia = pilha('saia', aneis, N=18, caps=(False, False))
        lib.set_material(saia, m_roupa); partes.append((saia, 'saia'))
        if P.get('avental'):
            av = pilha('avental', [(m.chest, m.sw * 0.55, 0.003, -H * 0.068), (m.waist, rb * 0.8, 0.003, -H * (0.07 + 0.035 * b)), (H * 0.12, rb * 1.1, 0.003, -H * 0.12)], N=6, caps=(False, False))
            # só a metade da frente
            bm = bmesh.new(); bm.from_mesh(av.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > -H * 0.05], context='FACES')
            bm.to_mesh(av.data); bm.free()
            lib.set_material(av, mt('avental', P['avental'], double=True)); partes.append((av, 'saia'))
    else:
        # barra da camisa/túnica curta e colete/tabardo
        barra = pilha('barra', [(m.waist, m.hw * 1.08, H * 0.066, 0.0), (m.hip - H * 0.07, m.hw * 1.25, H * 0.08, 0.0)], N=16, caps=(False, False))
        lib.set_material(barra, m_roupa if not P.get('colete') else mt('colete', P['colete'])); partes.append((barra, ['Hips', 'LeftUpLeg', 'RightUpLeg']))
        if P.get('colete'):
            col = pilha('colete', [(m.waist - H * 0.01, m.hw * 1.07, H * 0.067, 0.0), (m.chest, m.sw * 0.84, H * 0.068, 0.0), (m.shoulder - H * 0.025, m.sw * 0.9, H * 0.058, 0.0)], N=16, caps=(False, False))
            lib.set_material(col, mt('colete', P['colete'])); partes.append((col, ['Hips', 'Spine', 'Spine1', 'Spine2']))
            for k in range(3): partes.append((esfera(f'botao{k}', (0, -H * 0.07, m.waist + k * H * 0.04), H * 0.008, 6, 4), ['Spine', 'Spine1']))
            for o, _ in partes[-3:]: lib.set_material(o, m_metal)
            gravata = esfera('gravata', (0, -H * 0.05, m.shoulder + H * 0.005), H * 0.02, 8, 6, sc=(1.6, 0.6, 0.8)); lib.set_material(gravata, mt('preto', '#1a1a1a')); partes.append((gravata, ['Spine2', 'Neck']))
        if P.get('tabardo'):
            img = lib.image_from_array(f'tx_{nome}_brasao', tex_brasao(P))
            mtab = lib.material(f'{nome}_tabardo', (1, 1, 1, 1), image=img, double=True, **anime)
            for sy in (-1, 1):
                tb = pilha(f'tabardo{sy}', [(m.shoulder - H * 0.01, m.sw * 0.55, 0.004, sy * H * 0.062), (m.waist, m.hw * 0.85, 0.004, sy * H * 0.07), (m.knee + H * 0.06, m.hw * 0.9, 0.004, sy * H * 0.075)], N=4, caps=(False, False))
                bm = bmesh.new(); bm.from_mesh(tb.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().y - sy * H * 0.07) * sy < 0], context='FACES')
                bm.to_mesh(tb.data); bm.free()
                lib.set_material(tb, mtab); partes.append((tb, 'saia'))
    # ---- braços com mangas e mãos
    for s in (1, -1):
        S_, E_, W_, Hd = side(m.S, s), side(m.E, s), side(m.W, s), side(m.Hd, s)
        rA = H * 0.034 * (1.15 if H < 1.45 else 1.0)
        larga = P.get('manga') == 'larga'
        braco = tubo(f'braco{s}', [S_ + Vector((-0.01 * s, 0, 0.01)), E_, W_ + (W_ - E_).normalized() * (-0.005)], [rA, rA * 0.88, rA * (1.9 if larga else 0.85)], N=10, caps=(False, False))
        mcor = mt('manga', P['manga_cor']) if P.get('manga_cor') else m_roupa
        lib.set_material(braco, mcor)
        partes.append((braco, [('Left' if s > 0 else 'Right') + b for b in ('Shoulder', 'Arm', 'ForeArm')]))
        ombro = esfera(f'ombro{s}', S_ + Vector((0, 0, -H * 0.005)), rA * 1.25, 10, 8); lib.set_material(ombro, mcor)
        partes.append((ombro, [('Left' if s > 0 else 'Right') + b for b in ('Shoulder', 'Arm')]))
        mao = esfera(f'mao{s}', W_ + (Hd - W_) * 0.45, H * 0.036, 8, 6, sc=(0.8, 1.0, 1.25)); lib.set_material(mao, m_pele)
        dedao = esfera(f'dedao{s}', W_ + (Hd - W_) * 0.4 + Vector((-0.012 * s, -0.026, 0.008)), H * 0.014, 6, 4); lib.set_material(dedao, m_pele)
        for o in (mao, dedao): partes.append((o, ('Left' if s > 0 else 'Right') + 'Hand'))
    # ---- cabeça
    partes += cabeca(nome, P, m, m_rosto, m_pele, m_cabelo, mt, m_metal)
    # ---- capa, capuz, mochila, objetos
    if P.get('capa'):
        mc = mt('capa', P['capa'], double=True)
        capa = pilha('capa', [(m.shoulder + H * 0.01, m.sw * 0.7, H * 0.05, H * 0.012), (m.shoulder - H * 0.05, m.sw * 1.1, H * 0.08, H * 0.03),
                              (m.waist, m.sw * 1.15, H * 0.1, H * 0.05), (H * 0.06, m.sw * 1.35, H * 0.13, H * 0.07)], N=16, caps=(False, False))
        bm = bmesh.new(); bm.from_mesh(capa.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < H * 0.0], context='FACES')
        bm.to_mesh(capa.data); bm.free()
        lib.set_material(capa, mc); partes.append((capa, 'capa'))
        fecho = esfera('fecho', (0, -H * 0.04, m.shoulder + H * 0.005), H * 0.014, 8, 6); lib.set_material(fecho, mt('ouro', '#d8b25a', spec=0.9)); partes.append((fecho, ['Spine2']))
    if P.get('capuz'):
        cz = anel('capuz', (0, H * 0.02, m.shoulder + H * 0.015), m.sw * 0.62, H * 0.03, seg=18, tseg=6)
        cz.scale = (1, 0.8, 1); lib.activate(cz); bpy.ops.object.transform_apply(scale=True)
        lib.set_material(cz, m_roupa); partes.append((cz, ['Spine2', 'Neck']))
    if P.get('mochila'):
        mo = caixa('mochila', (0, H * 0.105, m.chest - H * 0.02), (m.sw * 1.1, H * 0.07, H * 0.16)); lib.set_material(mo, m_couro)
        rolo = tubo('saco_dormir', [(-m.sw * 0.6, H * 0.11, m.chest + H * 0.08), (m.sw * 0.6, H * 0.11, m.chest + H * 0.08)], [H * 0.035, H * 0.035], N=8)
        lib.set_material(rolo, mt('rolo', '#8a7a5a'))
        partes += [(mo, ['Spine1', 'Spine2']), (rolo, ['Spine2'])]
    for pr in P.get('props', []):
        partes += objeto(pr, P, m, mt, m_madeira, m_metal)
    return m, partes, MAT

def lerp_(a, b, t): return a + (b - a) * t

def cabeca(nome, P, m, m_rosto, m_pele, m_cabelo, mt, m_metal):
    H = m.H; hr = m.hr; hc = m.hc
    out = []
    # cabeça: esfera com o rosto projetado de frente (a parte de trás recebe só cor de pele)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0)
    uvl = bm.loops.layers.uv.new('UVMap')
    rx, ry, rz = hr * 0.95, hr * 0.92, hr
    for v in bm.verts:
        q = v.co.copy()
        if q.z < -0.2: q.x *= 0.82; q.y *= 0.86   # queixo mais fino
        v.co = Vector((q.x * rx, q.y * ry, q.z * rz + hc))
    for f in bm.faces:
        c = f.calc_center_median()
        for l in f.loops:
            p = l.vert.co
            if c.y < -ry * 0.15: l[uvl].uv = (0.5 + p.x / (2 * rx) * 0.98, 0.5 + (p.z - hc) / (2 * rz) * 0.98)
            else: l[uvl].uv = (0.03, 0.03)
    me = bpy.data.meshes.new('cabeca'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    cab = lib.link(bpy.data.objects.new('cabeca', me)); lib.set_material(cab, m_rosto); out.append((cab, 'Head'))
    nz = esfera('nariz', (0, -ry * 0.98, hc - rz * 0.18), hr * 0.07 * P.get('nariz', 1.0), 6, 4, sc=(0.8, 0.9, 1.1)); lib.set_material(nz, m_pele); out.append((nz, 'Head'))
    for s in (1, -1):   # orelhas
        if P.get('orelhas'):
            o = tubo(f'orelha{s}', [(s * rx * 0.92, 0.0, hc - rz * 0.05), (s * rx * 1.45, ry * 0.25, hc + rz * 0.35)], [(hr * 0.16, hr * 0.06), (0.002, 0.002)], N=6)
        else:
            o = esfera(f'orelha{s}', (s * rx * 0.96, ry * 0.05, hc - rz * 0.05), hr * 0.16, 6, 4, sc=(0.5, 0.8, 1.2))
        lib.set_material(o, m_pele); out.append((o, 'Head'))
    # cabelo
    pen = P.get('penteado', 'curto')
    def casca(name, k=1.07, cond=None):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * rx * k, v.co.y * ry * k, v.co.z * rz * k + hc))
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not cond(f.calc_center_median())], context='FACES')
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        return lib.link(bpy.data.objects.new(name, me))
    rel = lambda c: ((c.x / rx), (c.y / ry), (c.z - hc) / rz)
    if pen == 'careca':
        o = casca('cabelo', 1.04, lambda c: (-0.45 < rel(c)[2] < 0.25) and rel(c)[1] > -0.1)
    elif pen in ('curto', 'coque', 'rabo', 'longo'):
        franja = 0.35 if pen == 'curto' else 0.42
        o = casca('cabelo', 1.07, lambda c: rel(c)[2] > -0.3 and not (rel(c)[1] < -0.35 and rel(c)[2] < franja) or (rel(c)[1] > 0.2 and rel(c)[2] > -0.6))
    lib.set_material(o, m_cabelo); out.append((o, 'Head'))
    if pen == 'coque':
        cq = esfera('coque', (0, ry * 0.75, hc + rz * 0.62), hr * 0.42, 10, 8); lib.set_material(cq, m_cabelo); out.append((cq, 'Head'))
        gr = anel('grampo', (0, ry * 0.82, hc + rz * 0.62), hr * 0.3, hr * 0.04, eixo='y', seg=12, tseg=4); lib.set_material(gr, mt('ouro', '#d8b25a', spec=0.9)); out.append((gr, 'Head'))
    if pen == 'rabo':
        rb = tubo('rabo', [(0, ry * 1.0, hc + rz * 0.3), (0, ry * 1.35, hc - rz * 0.1), (0, ry * 1.4, hc - rz * 0.9), (0, ry * 1.25, hc - rz * 1.6)], [hr * 0.2, hr * 0.24, hr * 0.18, hr * 0.04], N=8)
        lib.set_material(rb, m_cabelo); out.append((rb, ['Head', 'Neck', 'Spine2']))
    if pen == 'longo':
        lg = pilha('longo', [(hc - rz * 0.1, rx * 1.05, ry * 1.0, ry * 0.12), (hc - rz * 0.8, rx * 1.12, ry * 0.85, ry * 0.3), (m.chest, rx * 1.25, ry * 0.7, ry * 0.55), (m.waist + H * 0.03, rx * 1.1, ry * 0.45, ry * 0.65)], N=16, caps=(False, False))
        bm = bmesh.new(); bm.from_mesh(lg.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < ry * 0.05], context='FACES')
        bm.to_mesh(lg.data); bm.free()
        lib.set_material(lg, m_cabelo); out.append((lg, ['Head', 'Neck', 'Spine2', 'Spine1']))
    # barba e bigode
    mb = mt('barba', P['cabelo'], double=True)
    if P.get('barba') == 'longa':
        bb = pilha('barba', [(hc - rz * 0.25, rx * 0.85, ry * 0.75, -ry * 0.12), (hc - rz * 0.85, rx * 0.7, ry * 0.65, -ry * 0.35), (m.shoulder - H * 0.04, rx * 0.5, ry * 0.4, -ry * 0.75), (m.chest - H * 0.03, rx * 0.12, ry * 0.12, -ry * 0.85)], N=14, caps=(False, True))
        bm = bmesh.new(); bm.from_mesh(bb.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > -ry * 0.1], context='FACES'); bm.to_mesh(bb.data); bm.free()
        lib.set_material(bb, mb); out.append((bb, ['Head', 'Neck']))
    elif P.get('barba') in ('cheia', 'trancada'):
        bb = pilha('barba', [(hc - rz * 0.2, rx * 0.95, ry * 0.85, -ry * 0.1), (hc - rz * 0.75, rx * 0.8, ry * 0.72, -ry * 0.3), (hc - rz * 1.15, rx * 0.45, ry * 0.4, -ry * 0.55)], N=14, caps=(False, True))
        bm = bmesh.new(); bm.from_mesh(bb.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > -ry * 0.15], context='FACES'); bm.to_mesh(bb.data); bm.free()
        lib.set_material(bb, mb); out.append((bb, ['Head']))
        if P['barba'] == 'trancada':
            for s in (-1, 1):
                tr = tubo(f'tranca{s}', [(s * rx * 0.2, -ry * 0.7, hc - rz * 1.0), (s * rx * 0.22, -ry * 0.85, hc - rz * 1.5), (s * rx * 0.2, -ry * 0.85, hc - rz * 2.0)], [hr * 0.1, hr * 0.09, hr * 0.06], N=6)
                lib.set_material(tr, mb); out.append((tr, ['Head', 'Neck']))
                ar = anel(f'argola{s}', (s * rx * 0.2, -ry * 0.85, hc - rz * 1.75), hr * 0.08, hr * 0.025, seg=10, tseg=4); lib.set_material(ar, m_metal); out.append((ar, ['Head', 'Neck']))
    if P.get('bigode') or P.get('barba'):
        for s in (-1, 1):
            bg = tubo(f'bigode{s}', [(s * rx * 0.05, -ry * 1.0, hc - rz * 0.33), (s * rx * 0.35, -ry * 0.92, hc - rz * 0.4), (s * rx * 0.55, -ry * 0.75, hc - rz * 0.52)], [hr * 0.07, hr * 0.06, hr * 0.02], N=6)
            lib.set_material(bg, mb); out.append((bg, 'Head'))
    # óculos
    if P.get('oculos'):
        for s in (-1, 1):
            lens = anel(f'lente{s}', (s * rx * 0.36, -ry * 1.02, hc - rz * 0.06), hr * 0.2, hr * 0.025, eixo='y', seg=14, tseg=4); lib.set_material(lens, mt('ouro', '#d8b25a', spec=0.9)); out.append((lens, 'Head'))
            haste = tubo(f'haste{s}', [(s * rx * 0.56, -ry * 0.95, hc - rz * 0.02), (s * rx * 0.98, -ry * 0.1, hc)], [hr * 0.02, hr * 0.02], N=4); lib.set_material(haste, mt('ouro', '#d8b25a', spec=0.9)); out.append((haste, 'Head'))
    if P.get('oculos_testa'):
        for s in (-1, 1):
            g = tubo(f'goggle{s}', [(s * rx * 0.33, -ry * 0.92, hc + rz * 0.5), (s * rx * 0.36, -ry * 1.08, hc + rz * 0.55)], [hr * 0.2, hr * 0.2], N=10)
            lib.set_material(g, mt('cobre', '#b87a3a', spec=0.8)); out.append((g, 'Head'))
            vd = esfera(f'goggle_vidro{s}', (s * rx * 0.36, -ry * 1.09, hc + rz * 0.55), hr * 0.17, 8, 6, sc=(1, 0.3, 1)); lib.set_material(vd, mt('vidro', '#7ac0d8', spec=1.0)); out.append((vd, 'Head'))
        ti = anel('tira', (0, 0, hc + rz * 0.48), rx * 1.08, hr * 0.04, seg=20, tseg=4); ti.scale = (1, ry / rx, 1); lib.activate(ti); bpy.ops.object.transform_apply(scale=True)
        lib.set_material(ti, mt('tira', '#3a2a1a')); out.append((ti, 'Head'))
    # chapéus
    ch = P.get('chapeu')
    if ch:
        mc = mt('chapeu', P['chapeu_cor'], double=True)
        if ch == 'gorro_pontudo':
            g = pilha('gorro', [(hc + rz * 0.15, rx * 1.12, ry * 1.12, 0), (hc + rz * 0.7, rx * 0.85, ry * 0.85, ry * 0.05), (hc + rz * 1.3, rx * 0.45, ry * 0.45, ry * 0.2), (hc + rz * 1.75, rx * 0.12, ry * 0.12, ry * 0.5), (hc + rz * 1.85, 0.003, 0.003, ry * 0.9)], N=14, caps=(False, False))
            pom = esfera('pompom', (0, ry * 0.9, hc + rz * 1.85), hr * 0.13, 8, 6); lib.set_material(pom, mt('pompom', '#f0e8d8'))
            out.append((pom, 'Head'))
        elif ch == 'gorro':
            g = pilha('gorro', [(hc + rz * 0.12, rx * 1.12, ry * 1.12, 0), (hc + rz * 0.3, rx * 1.13, ry * 1.13, 0), (hc + rz * 0.75, rx * 0.95, ry * 0.95, ry * 0.05), (hc + rz * 1.08, rx * 0.4, ry * 0.4, ry * 0.08)], N=16, caps=(False, True))
            ab = anel('aba_gorro', (0, 0, hc + rz * 0.18), rx * 1.13, hr * 0.12, seg=20, tseg=5); ab.scale = (1, ry / rx, 1); lib.activate(ab); bpy.ops.object.transform_apply(scale=True)
            lib.set_material(ab, mc); out.append((ab, 'Head'))
        elif ch == 'elmo':
            g = pilha('elmo', [(hc + rz * 0.05, rx * 1.12, ry * 1.12, 0), (hc + rz * 0.5, rx * 1.05, ry * 1.05, 0), (hc + rz * 0.95, rx * 0.6, ry * 0.6, 0), (hc + rz * 1.1, 0.003, 0.003, 0)], N=16, caps=(False, False))
            ab = anel('aba_elmo', (0, 0, hc + rz * 0.05), rx * 1.45, hr * 0.06, seg=24, tseg=4); ab.scale = (1, ry / rx, 0.5); lib.activate(ab); bpy.ops.object.transform_apply(scale=True)
            lib.set_material(ab, m_metal); out.append((ab, 'Head')); mc = m_metal
        lib.set_material(g, mc); out.append((g, 'Head'))
    return out

def objeto(pr, P, m, mt, m_madeira, m_metal):
    """objetos presos às mãos (ou ao peito, no caso da pilha de livros do Pip)"""
    H = m.H; out = []
    L = side(m.Hd, 1); R_ = side(m.Hd, -1)
    if pr in ('livro', 'caderno'):
        k = 1.0 if pr == 'livro' else 0.7
        c = L + Vector((-0.03, -0.06, 0.02))
        capa = caixa('livro', c, (0.16 * k, 0.03, 0.22 * k)); lib.set_material(capa, mt('capa_livro', '#7a2222'))
        pag = caixa('paginas', c + Vector((0, -0.002, 0)), (0.15 * k, 0.034, 0.205 * k)); lib.set_material(pag, mt('pagina', '#efe4c4'))
        out += [(capa, 'LeftHand'), (pag, 'LeftHand')]
        if pr == 'caderno':
            pena = tubo('pena', [R_ + Vector((0, -0.02, 0.0)), R_ + Vector((0.02, -0.03, 0.16))], [0.004, 0.012], N=5); lib.set_material(pena, mt('pena', '#f0f0f0'))
            out.append((pena, 'RightHand'))
    if pr == 'pilha':
        # pilha de livros apoiada nos braços, à frente do peito
        cores = ['#7a2222', '#22447a', '#2f5a2a', '#8a6a2a', '#4a2a5a']
        for k in range(5):
            bx = caixa(f'pilha{k}', (0.0 + (k % 2) * 0.01, -H * 0.17, m.waist + H * 0.02 + k * 0.04), (0.2 - k * 0.01, 0.15, 0.038), rot=(0, 0, 0.15 * ((k % 3) - 1)))
            lib.set_material(bx, mt(f'livro{k}', cores[k])); out.append((bx, ['Spine1']))
    if pr == 'concha':
        cabo = tubo('concha_cabo', [R_ + Vector((0, -0.01, 0.06)), R_ + Vector((0, -0.04, -0.45))], [0.008, 0.008], N=5); lib.set_material(cabo, m_madeira)
        cu = esfera('concha', R_ + Vector((0, -0.05, -0.48)), 0.04, 8, 5, sc=(1, 1, 0.6)); lib.set_material(cu, m_metal)
        out += [(cabo, 'RightHand'), (cu, 'RightHand')]
    def endireita(objs, pivo):
        # na pose de segurar o antebraço dobra HOLD graus para a frente; o objeto nasce inclinado ao contrário
        Mx = Matrix.Translation(pivo) @ Matrix.Rotation(math.radians(HOLD_ARM + HOLD_FORE), 4, 'X') @ Matrix.Translation(-pivo)
        for o in objs: o.data.transform(Mx)
    if pr == 'cajado':
        cj = tubo('cajado', [L + Vector((0.0, -0.02, -L.z + 0.02)), L + Vector((0.0, -0.02, H * 0.6))], [0.018, 0.014], N=6); lib.set_material(cj, m_madeira)
        top = esfera('cajado_topo', L + Vector((0, -0.02, H * 0.62)), 0.04, 8, 6); lib.set_material(top, mt('cristal', (0.5, 0.85, 1.0, 1), emission=(0.5, 0.85, 1.0, 1), emission_strength=0.8))
        endireita([cj, top], L); out += [(cj, 'LeftHand'), (top, 'LeftHand')]
    if pr == 'lanca':
        ln = tubo('lanca', [R_ + Vector((0.0, -0.03, -R_.z + 0.03)), R_ + Vector((0.0, -0.03, H * 0.75))], [0.016, 0.016], N=6); lib.set_material(ln, m_madeira)
        pt = tubo('ponta', [R_ + Vector((0, -0.03, H * 0.75)), R_ + Vector((0, -0.03, H * 0.88))], [0.03, 0.002], N=6); lib.set_material(pt, m_metal)
        fl = caixa('flamula', R_ + Vector((0, 0.06, H * 0.68)), (0.01, 0.14, 0.1)); lib.set_material(fl, mt('flamula', '#22336e', double=True))
        endireita([ln, pt, fl], R_); out += [(ln, 'RightHand'), (pt, 'RightHand'), (fl, 'RightHand')]
    return out

# ================================================================ ESQUELETO, PESOS
BONES_MAIN = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [p + n for p in ('Left', 'Right') for n in ('Shoulder', 'Arm', 'ForeArm', 'Hand', 'UpLeg', 'Leg', 'Foot')]
def esqueleto(nome, m):
    H = m.H
    ad = bpy.data.armatures.new(nome + '_rig'); arm = lib.link(bpy.data.objects.new(nome + '_rig', ad))
    lib.activate(arm); bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
    def bone(n, h, t, par=None, con=False, deform=True):
        b = eb.new(n); b.head = Vector(h); b.tail = Vector(t)
        if par: b.parent = eb[par]; b.use_connect = con
        b.use_deform = deform
    bone('Hips', (0, 0, m.hip), (0, 0, m.hip + H * 0.05))
    bone('Spine', (0, 0, m.hip + H * 0.05), (0, 0, m.waist + H * 0.02), 'Hips', True)
    bone('Spine1', (0, 0, m.waist + H * 0.02), (0, 0, m.chest + H * 0.02), 'Spine', True)
    bone('Spine2', (0, 0, m.chest + H * 0.02), (0, 0, m.neck - H * 0.005), 'Spine1', True)
    bone('Neck', (0, 0, m.neck - H * 0.005), (0, 0, m.chin + m.hr * 0.2), 'Spine2', True)
    bone('Head', (0, 0, m.chin + m.hr * 0.2), (0, 0, m.H), 'Neck', True)
    for s, Pn in ((1, 'Left'), (-1, 'Right')):
        bone(Pn + 'Shoulder', (0.02 * s, 0, m.shoulder - H * 0.01), side(m.S, s), 'Spine2')
        bone(Pn + 'Arm', side(m.S, s), side(m.E, s), Pn + 'Shoulder', True)
        bone(Pn + 'ForeArm', side(m.E, s), side(m.W, s), Pn + 'Arm', True)
        bone(Pn + 'Hand', side(m.W, s), side(m.Hd, s), Pn + 'ForeArm', True)
        bone(Pn + 'UpLeg', (m.leg_x * s, 0, m.hip), (m.leg_x * s, -0.005, m.knee), 'Hips')
        bone(Pn + 'Leg', (m.leg_x * s, -0.005, m.knee), (m.leg_x * s, 0.005, m.ankle), Pn + 'UpLeg', True)
        bone(Pn + 'Foot', (m.leg_x * s, 0.005, m.ankle), (m.leg_x * s, -H * 0.09, H * 0.01), Pn + 'Leg', True)
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

def pesar(obj, arm, alvo, m):
    if isinstance(alvo, str) and alvo in ('saia', 'capa'):
        # saia/capa: em cima segue o quadril; para baixo, cada lado vai seguindo a coxa do seu lado
        gs = {n: obj.vertex_groups.new(name=n) for n in ('Hips', 'LeftUpLeg', 'RightUpLeg', 'Spine2', 'Spine1')}
        for v in obj.data.vertices:
            p = obj.matrix_world @ v.co
            t = max(0.0, min(1.0, (m.waist - p.z) / max(0.01, m.waist - m.knee * 0.5)))
            if alvo == 'capa':
                top = max(0.0, min(1.0, (p.z - m.waist) / (m.shoulder - m.waist)))
                gs['Spine2'].add([v.index], top, 'REPLACE'); gs['Hips'].add([v.index], 1 - top, 'REPLACE')
                continue
            k = 0.5 * t
            lado = max(0.0, min(1.0, 0.5 + p.x / (m.hw * 2.0)))
            gs['Hips'].add([v.index], 1 - k, 'REPLACE')
            if k > 0.01:
                gs['LeftUpLeg'].add([v.index], k * lado, 'REPLACE'); gs['RightUpLeg'].add([v.index], k * (1 - lado), 'REPLACE')
        lib.limit_and_normalize(obj, 4)
    elif isinstance(alvo, str):
        lib.weight_all(obj, alvo)
    else:
        lib.weight_by_bones(obj, arm, alvo, power=4, keep=3)
        lib.limit_and_normalize(obj, 4)
    lib.bind(obj, arm)

# ================================================================ ANIMAÇÕES
def mirror_rots(rots, s): return [(ax, deg * (s if ax != X else 1)) for ax, deg in rots]
class Pose:
    def __init__(self): self.r = {}; self.loc = {}
    def add(self, b, *rots): self.r.setdefault(b, []).extend(rots); return self
    def side(self, s, b, *rots): return self.add(('Left' if s > 0 else 'Right') + b, *mirror_rots(rots, s))
    def move(self, b, v): self.loc[b] = Vector(v); return self
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def respira(P, t, k=1.0, cab=True):
    br = math.sin(TAU * t); sw = math.sin(TAU * t + 0.6)
    P.add('Hips', (Y, 1.0 * sw * k)).move('Hips', (0.004 * sw * k, 0, 0.003 * br * k))
    P.add('Spine', (Y, -0.7 * sw * k)); P.add('Spine1', (X, -1.2 * br * k)); P.add('Spine2', (X, -0.8 * br * k))
    if cab: P.add('Head', (Z, 4 * math.sin(TAU * t * 0.5 + 1) * k), (X, -1.0))
    for s in (1, -1): P.side(s, 'UpLeg', (Y, -1.0 * sw * s * k))
    return P
def bracos_soltos(P, t, k=1.0, cot=-10):
    for s in (1, -1):
        P.side(s, 'Arm', (X, 2 * math.sin(TAU * t + s) * k)); P.side(s, 'ForeArm', (X, cot))
def pose_idle(t, corc=0):
    P = respira(Pose(), t); bracos_soltos(P, t)
    if corc: P.add('Spine1', (X, corc)); P.add('Neck', (X, -corc * 0.6))
    return P
def pose_walk(t, stride=24, robe=False, carry=False, corc=0, heavy=False):
    P = Pose()
    for s in (1, -1):
        ph = (t + (0.0 if s > 0 else 0.5)) % 1.0
        th = -stride * math.cos(TAU * ph)
        swing = max(0.0, math.sin(TAU * (ph - 0.5)))
        kn = 5 + (stride * 1.9) * swing ** 1.2
        ft = -6 * math.cos(TAU * ph) + 8 * swing
        P.side(s, 'UpLeg', (X, th)); P.side(s, 'Leg', (X, kn)); P.side(s, 'Foot', (X, ft))
    a = math.cos(TAU * t)
    if carry:
        for s in (1, -1): P.side(s, 'Arm', (X, -38), (Y, 12)); P.side(s, 'ForeArm', (X, -62))
    else:
        sw = 18 if not robe else 12
        P.side(1, 'Arm', (X, sw * a)); P.side(-1, 'Arm', (X, -sw * a))
        for s in (1, -1): P.side(s, 'ForeArm', (X, -14 - 6 * max(0, -a * s)))
    bob = 0.012 if not heavy else 0.018
    P.move('Hips', (0, 0, -bob * 0.5 - bob * 0.5 * math.cos(TAU * 2 * t)))
    P.add('Hips', (Z, 5 * a), (Y, (3 if heavy else 2) * math.sin(TAU * t)))
    P.add('Spine', (Z, -3 * a)); P.add('Spine1', (Z, -3 * a), (X, corc)); P.add('Neck', (X, -corc * 0.6))
    P.add('Head', (Z, 2 * a))
    return P
def pose_olhar(t, corc=0):
    """pensativo: mão direita no queixo, a outra cruzada na barriga, olha para cima e em volta"""
    P = respira(Pose(), t, 0.7, cab=False)
    P.side(-1, 'Arm', (X, -32), (Y, 18)); P.side(-1, 'ForeArm', (X, -118)); P.side(-1, 'Hand', (X, 10))
    P.side(1, 'Arm', (X, -18), (Y, 22)); P.side(1, 'ForeArm', (X, -80))
    P.add('Head', (X, -12 - 3 * math.sin(TAU * t)), (Z, 14 * math.sin(TAU * t * 0.5)))
    P.add('Spine1', (X, corc))
    return P
def pose_olhar_ceu(t):
    P = respira(Pose(), t, 0.7, cab=False)
    for s in (1, -1): P.side(s, 'Arm', (X, 18), (Y, 8)); P.side(s, 'ForeArm', (X, -35))
    P.add('Spine2', (X, -8)); P.add('Neck', (X, -12)); P.add('Head', (X, -22), (Z, 18 * math.sin(TAU * t * 0.5)))
    return P
def pose_ler(t, corc=0):
    P = respira(Pose(), t, 0.6, cab=False)
    P.side(1, 'Arm', (X, -35), (Y, 22)); P.side(1, 'ForeArm', (X, -78)); P.side(1, 'Hand', (X, -10))
    vira = ease((t * 4 % 1 - 0.75) * 6) * (1 - ease((t * 4 % 1 - 0.9) * 10)) if (t * 4) % 2 < 1 else 0   # vira a página de vez em quando
    P.side(-1, 'Arm', (X, -22 - 10 * vira), (Y, 18 + 10 * vira)); P.side(-1, 'ForeArm', (X, -70 - 15 * vira))
    P.add('Head', (X, 16 + 2 * math.sin(TAU * t * 2)), (Z, 4 * math.sin(TAU * t)))
    P.add('Spine1', (X, 4 + corc))
    return P
def pose_anotar(t):
    P = pose_ler(0.1); P.r.pop('RightArm', None); P.r.pop('RightForeArm', None)
    w = math.sin(TAU * t * 6) * 4
    P.side(-1, 'Arm', (X, -28), (Y, 24)); P.side(-1, 'ForeArm', (X, -80 + w)); P.side(-1, 'Hand', (Z, w * 2))
    return P
def pose_conversar(t):
    P = respira(Pose(), t, 0.8, cab=False)
    g1 = ease(math.sin(TAU * t) * 1.5 + 0.2) ; g2 = ease(math.sin(TAU * t + 2.2) * 1.5 - 0.2)
    P.side(-1, 'Arm', (X, -10 - 30 * g1), (Y, -8 * g1)); P.side(-1, 'ForeArm', (X, -30 - 50 * g1)); P.side(-1, 'Hand', (X, -20 * g1), (Z, 20 * g1))
    P.side(1, 'Arm', (X, -5 - 22 * g2), (Y, -10 * g2)); P.side(1, 'ForeArm', (X, -20 - 45 * g2))
    P.add('Head', (X, 4 * math.sin(TAU * t * 3)), (Z, 6 * math.sin(TAU * t)))
    P.add('Spine1', (Z, 4 * math.sin(TAU * t)))
    return P
def pose_mexer(t):
    P = respira(Pose(), t, 0.5, cab=False)
    c, s_ = math.cos(TAU * t), math.sin(TAU * t)
    P.side(-1, 'Arm', (X, -45 + 8 * c), (Y, 10 + 10 * s_)); P.side(-1, 'ForeArm', (X, -40 + 6 * s_))
    P.side(1, 'Arm', (X, -20), (Y, 10)); P.side(1, 'ForeArm', (X, -60))
    P.add('Spine1', (X, 8), (Z, 4 * s_)); P.add('Head', (X, 14))
    return P
def pose_trabalhar(t):
    P = respira(Pose(), t, 0.5, cab=False)
    a = math.sin(TAU * t * 2); b = math.sin(TAU * t * 2 + 1.7)
    P.side(1, 'Arm', (X, -30 + 6 * a), (Y, 12)); P.side(1, 'ForeArm', (X, -45 + 8 * b))
    P.side(-1, 'Arm', (X, -30 + 6 * b), (Y, 12)); P.side(-1, 'ForeArm', (X, -45 + 8 * a))
    P.add('Spine1', (X, 12)); P.add('Head', (X, 16), (Z, 5 * math.sin(TAU * t)))
    return P
def pose_idle_carregar(t):
    P = respira(Pose(), t, 0.8)
    for s in (1, -1): P.side(s, 'Arm', (X, -38), (Y, 12)); P.side(s, 'ForeArm', (X, -62))
    P.add('Spine', (X, -4))
    return P

HOLD_ARM, HOLD_FORE = 8, 34      # pose de segurar cajado/lança: braço um pouco à frente, cotovelo dobrado
def bake(arm, name, fn, frames, step=2, segura=None):
    act = lib.new_action(arm, name)
    keys = list(range(0, frames, step)) + [frames]
    for f in keys:
        P = fn((f / frames) % 1.0)
        if segura:   # o braço que segura o cajado/lança fica parado (só acompanha um pouco a passada)
            sw = P.r.get(segura + 'Arm', [])
            P.r[segura + 'Arm'] = [(X, -HOLD_ARM + 0.25 * sum(d for ax, d in sw if ax == X))]
            P.r[segura + 'ForeArm'] = [(X, -HOLD_FORE)]; P.r[segura + 'Hand'] = []
        for b in BONES_MAIN: P.r.setdefault(b, [])          # todos os ossos com chave (nada herdado de outro clipe)
        P.loc.setdefault('Hips', Vector((0, 0, 0)))
        lib.key_pose(arm, f + 1, P.r, P.loc)
    lib.push_nla(arm, act)
    return act

def animar(arm, P):
    bpy.context.scene.render.fps = 30
    robe = P['roupa'] == 'tunica'; corc = P.get('corcunda', 0); heavy = P['H'] < 1.45
    stride = 15 if robe else (20 if heavy else 24)
    fns = {
        'idle': (lambda t: pose_idle(t, corc), 90),
        'walk': (lambda t: pose_walk(t, stride, robe, corc=corc, heavy=heavy), 30 if not heavy else 24),
        'olhar': (lambda t: pose_olhar(t, corc), 120), 'olhar_ceu': (pose_olhar_ceu, 120),
        'ler': (lambda t: pose_ler(t, corc), 180), 'anotar': (pose_anotar, 60),
        'conversar': (pose_conversar, 120), 'mexer': (pose_mexer, 60), 'trabalhar': (pose_trabalhar, 60),
        'idle_carregar': (pose_idle_carregar, 90), 'walk_carregar': (lambda t: pose_walk(t, 20, False, carry=True, heavy=True), 22),
    }
    nomes = ['idle', 'walk'] + [c for c in P.get('clips', []) if c not in ('idle', 'walk')]
    for n in nomes:
        fn, fr = fns[n]; bake(arm, n, fn, fr, segura=P.get('segura'))
    return nomes

def main(ids):
    rel = {}
    for nome in ids:
        P = NPCS[nome]
        m, partes, MAT = construir(nome, P)
        arm = esqueleto(nome, m)
        objs = []
        for o, alvo in partes:
            pesar(o, arm, alvo, m); objs.append(o)
        # junta as peças por material (menos chamadas de desenho no jogo)
        por_mat = {}
        for o in objs: por_mat.setdefault(o.data.materials[0].name, []).append(o)
        finais = []
        for k, grp in por_mat.items():
            if len(grp) > 1:
                o = juntar(f'{nome}_{k}', grp)
            else: o = grp[0]
            o.modifiers.clear(); lib.bind(o, arm) if not any(md.type == 'ARMATURE' for md in o.modifiers) else None
            finais.append(o)
        nomes = animar(arm, P)
        tris = sum(lib.tri_count(o) for o in finais)
        path = os.path.join(OUT, f'npc_{nome}.glb')
        lib.export_glb(path, [arm] + finais)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BL, f'{nome}.blend'))
        rel[nome] = dict(tris=tris, kb=os.path.getsize(path) // 1024, clips=nomes, objetos=len(finais))
        print(nome, rel[nome], flush=True)
    return rel

if __name__ == '__main__':
    ids = [a for a in sys.argv[1:] if a in NPCS] or list(NPCS)
    print(main(ids))
