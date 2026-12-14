"""Galeão "Albatroz Rubro" (v45): o navio inteiro, UMA estrutura só, modelado do zero no Blender a partir da planta
(fontes/mapas/navio_planta.py). Os conveses ficam empilhados de verdade, com tetos, vaus e escadas fechadas.

Rodar aqui:            python3 fontes/blender/navio_cenario.py
No Blender do Caio:    abra este arquivo no editor de texto do Blender e rode (ele acha a pasta do projeto pelo caminho)

Skills (blender-skills): blender-director (plano), vehicle-artist (proporções do casco primeiro, simetria no eixo,
sistemas separados: casco/estrutura, mastreação, pêndulos), environment-artist (cômodos modulares, escala humana:
portas de 3 unidades = 2,25 m, pé-direito de 3,65 = 2,7 m) e prop-artist (móveis).

Altura dos pisos (y; o mar em 0):  porão -3,6 · bateria 0,4 · convés/cabines 4,4 · tombadilho e castelo 8,4
  topo: tombadilho (timão, bitácula, claraboia, mezena, caçadores de popa, lanternas), cintura (8 canhões, cabrestante,
        escotilha grande com a escada da bateria, escaler, mastro grande), castelo (sino, chaminé, molinete, traquete),
        gurupés com cevadeira e o albatroz na proa; mastros, vergas, velas, enxárcias, estais e bandeiras
  convés: cabines embaixo do tombadilho (corredor dos oficiais, 4 camarotes, a cabine do capitão com as janelas de popa)
        e o paiol do contramestre embaixo do castelo
  bateria: sala de armas, 8 canhões nas portinholas, mesas do rancho, redes, a escada do porão e a cozinha na proa
  porão: paiol de pólvora, prisão, despensa, carga, beliches, bomba e aguada
Objetos no GLB: ESTATICO (estrutura e móveis), TELHADO_mastreacao (mastros de cima, velas e cordame: somem na visão de
cima), PENDULO_* (redes e lustre, que balançam). Saídas: public/assets/maps/navio/navio.glb e fontes/blender/navio.blend
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix

if '__file__' in globals() and os.path.exists(__file__):
    ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
else:
    _t = getattr(bpy.context.space_data, 'text', None) if bpy.context.space_data else None
    ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.path.abspath(_t.filepath)), '..', '..')) if _t and _t.filepath else os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'fontes', 'mapas'))
import importlib, navio_planta as P
importlib.reload(P)
PASTA = os.path.join(ROOT, 'public', 'assets', 'maps', 'navio')
OUT = os.path.join(PASTA, 'navio.glb')
BLEND = os.path.join(ROOT, 'fontes', 'blender', 'navio.blend')
RND = random.Random(11)
XC, ZA = P.XC, P.ZA
YC, YB, DK, QD, FC, ESP = P.YC, P.YB, P.DK, P.QD, P.FC, P.ESP
SEA = YB   # (peças antigas que ainda falam em SEA)
borda, sup_v, perfil, quilha = P.borda, P.sup_v, P.perfil, P.quilha
# ---------------------------------------------------------------- materiais (os "extras" dizem ao jogo qual textura e efeito usar)
MATS = {}
def mat(name, color=(1, 1, 1), **ex):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.get('nav_' + name) or bpy.data.materials.new('nav_' + name)
    for k in list(m.keys()): del m[k]
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = 0.8
        if ex.get('spec'): b.inputs['Metallic'].default_value = 0.7; b.inputs['Roughness'].default_value = 0.35
        if ex.get('glow'):
            b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = ex.get('brilho', 2)
    for k, v in ex.items(): m[k] = v
    MATS[name] = m; return m
def T(tex, normal=None, **kw):
    d = dict(tex=tex, **kw)
    if normal: d['normal'] = normal
    return d
M = dict(
    conves=mat('conves', **T('conves', 'conves_n')), tabuas=mat('tabuas', **T('tabuas', 'tabuas_n')),
    casco=mat('casco', **T('casco', 'casco_n')), forro=mat('forro', **T('forro', 'forro_n')),
    vermelho=mat('vermelho', **T('casco_vermelho')), ocre=mat('ocre', **T('casco_ocre')), preto=mat('preto', **T('casco_preto')),
    madeira=mat('madeira', **T('madeira', 'madeira_n')), clara=mat('clara', **T('madeira_clara', 'madeira_clara_n')),
    moveis=mat('moveis', **T('moveis', 'moveis_n', spec=0.15)),
    ferro=mat('ferro', (0.2, 0.2, 0.22), **T('ferro', spec=0.35)), latao=mat('latao', (0.8, 0.62, 0.3), **T('latao', spec=0.9, rim=0.35)),
    ouro=mat('ouro', (0.95, 0.75, 0.3), **T('latao', spec=1.0, rim=0.5, cor=[1.15, 1.0, 0.7])),
    cobre=mat('cobre', **T('cobre_panela', spec=0.6)),
    vela=mat('vela', **T('vela', onda=0.06, dupla=1)), corda=mat('corda', **T('corda')),
    bandeira=mat('bandeira', **T('bandeira', onda=0.22, onda_eixo='u', dupla=1)),
    flamula=mat('flamula', (0.62, 0.1, 0.12), onda=0.3, onda_eixo='u', dupla=1),
    grade=mat('grade', **T('grade')), escuro=mat('escuro', (0.03, 0.025, 0.02)),
    janela=mat('janela', (1, 0.8, 0.5), glow=1, brilho=2.2, tex='janela', tex_noite='janela_noite'),
    mar_janela=mat('mar_janela', glow=1, brilho=1.2, tex='mar_janela', tex_noite='mar_janela_noite'),
    vidro=mat('vidro', (0.62, 0.8, 0.86), glass=1, opacity=0.25),
    lanterna=mat('lanterna', (1.0, 0.78, 0.42), glow=1, brilho=2.6),
    couro=mat('couro', **T('couro')), saco=mat('saco', **T('saco')), lona=mat('lona', **T('lona_rede', dupla=1)),
    t_vermelho=mat('t_vermelho', **T('tapete_vermelho')), tecido_vermelho=mat('tecido_vermelho', **T('tecido_vermelho')),
    tecido_azul=mat('tecido_azul', **T('tecido_azul')), tecido_creme=mat('tecido_creme', **T('tecido_creme')),
    cortina=mat('cortina', **T('tecido_vermelho', dupla=1, onda=0.02)),
    lombadas=mat('lombadas', **T('lombadas')), globo=mat('globo', **T('globo', spec=0.4)),
    mapa=mat('mapa', **T('mapa_mesa')), pergaminho=mat('pergaminho', **T('pergaminho')),
    quadro_navio=mat('quadro_navio', **T('quadro_navio')),
    tijolo=mat('tijolo', **T('tijolo_forno')), palha=mat('palha', **T('palha')), polvora=mat('polvora', **T('polvora')),
    brasa=mat('brasa', (1.0, 0.45, 0.15), glow=1, brilho=2.2), fuligem=mat('fuligem', (0.08, 0.07, 0.07)),
    vela_cera=mat('vela_cera', (0.95, 0.9, 0.78)), chama=mat('chama', (1.0, 0.75, 0.35), glow=1, brilho=2.5),
    vinho=mat('vinho', (0.35, 0.05, 0.1), spec=0.5), garrafa=mat('garrafa', (0.12, 0.3, 0.16), spec=0.6),
    porcelana=mat('porcelana', (0.95, 0.95, 0.98), spec=0.4), presunto=mat('presunto', (0.62, 0.32, 0.2)),
    alho=mat('alho', (0.92, 0.88, 0.8)), erva=mat('erva', (0.42, 0.55, 0.25)), peixe=mat('peixe', (0.55, 0.6, 0.62), spec=0.5),
    agua_balde=mat('agua_balde', (0.3, 0.5, 0.6), spec=0.6),
    pocao_v=mat('pocao_v', (0.3, 0.9, 0.42), glow=1, brilho=1.3), pocao_r=mat('pocao_r', (0.95, 0.28, 0.34), glow=1, brilho=1.2),
    pocao_a=mat('pocao_a', (0.36, 0.52, 1.0), glow=1, brilho=1.3),
    branco=mat('branco', (0.94, 0.93, 0.9)), dourado_moeda=mat('moedas', (1.0, 0.8, 0.3), spec=1.0, rim=0.6),
    joia=mat('joia', (0.3, 0.9, 0.6), glow=1, brilho=1.5),
)

# ---------------------------------------------------------------- construtor: geometria em coordenadas do jogo (y para cima)
CONV = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # jogo (x, y, z) -> Blender (x, -z, y)
def rot(rx=0, ry=0, rz=0): return Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(rz, 4, 'Z')
class B:
    def __init__(self, name):
        self.name = name; self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.mats = []; self.tris = 0
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def fin(self, verts, m, uvs=2.0):
        faces = list({f for v in verts for f in v.link_faces})
        idx = self.mi(m)
        for f in faces:
            f.material_index = idx
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                c = l.vert.co
                u, v = ((c.z, -c.y) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, -c.y))
                l[self.uv].uv = (u / uvs, v / uvs)
        return faces
    def xform(self, verts, Mx): bmesh.ops.transform(self.bm, matrix=Mx, verts=verts)
    def box(self, size, loc, m, ry=0, rx=0, rz=0, uvs=2.0):
        r = bmesh.ops.create_cube(self.bm, size=1.0); vs = r['verts']
        self.xform(vs, Matrix.Translation(loc) @ rot(rx, ry, rz) @ Matrix.Diagonal((*size, 1)))
        bmesh.ops.recalc_face_normals(self.bm, faces=list({f for v in vs for f in v.link_faces}))
        return self.fin(vs, m, uvs)
    def cyl(self, r1, r2, h, loc, m, seg=12, ry=0, rx=0, rz=0, uvs=2.0, caps=True):
        r = bmesh.ops.create_cone(self.bm, cap_ends=caps, segments=seg, radius1=r1, radius2=r2, depth=h); vs = r['verts']
        self.xform(vs, Matrix.Translation(loc) @ rot(rx, ry, rz) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        return self.fin(vs, m, uvs)
    def sphere(self, r, loc, m, seg=14, rings=8, sc=(1, 1, 1), uvs=2.0, uvsph=False, rx=0, ry=0, rz=0):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r); vs = res['verts']
        if uvsph:
            idx = self.mi(m)
            for f in {f for v in vs for f in v.link_faces}:
                f.material_index = idx
                us = [((math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1) for l in f.loops]
                if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]
                for l, u in zip(f.loops, us): l[self.uv].uv = (u, 0.5 - math.asin(max(-1, min(1, l.vert.co.z / r))) / math.pi)
            self.xform(vs, Matrix.Translation(loc) @ rot(rx, ry, rz) @ Matrix.Diagonal((*sc, 1)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
            return
        self.xform(vs, Matrix.Translation(loc) @ rot(rx, ry, rz) @ Matrix.Diagonal((*sc, 1)))
        return self.fin(vs, m, uvs)
    def torus(self, R, r, loc, m, rx=0, ry=0, rz=0, seg=32, tseg=6, a0=0.0, a1=2 * math.pi):
        vs = []; full = abs(a1 - a0 - 2 * math.pi) < 1e-6
        ns = seg if full else seg + 1
        for i in range(ns):
            a = a0 + (a1 - a0) * i / seg
            for j in range(tseg):
                b = 2 * math.pi * j / tseg
                vs.append(self.bm.verts.new(((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a))))
        for i in range(seg):
            i2 = (i + 1) % ns if full else i + 1
            for j in range(tseg):
                a, b2, c, d = i * tseg + j, i * tseg + (j + 1) % tseg, i2 * tseg + (j + 1) % tseg, i2 * tseg + j
                self.bm.faces.new((vs[a], vs[b2], vs[c], vs[d]))
        self.xform(vs, Matrix.Translation(loc) @ rot(rx, ry, rz))
        return self.fin(vs, m, 1.0)
    def poly(self, pts, m, uv=None, hint=None, uvs=2.0):
        """face; hint: direção para onde a frente deve olhar (desvira se precisar)"""
        if hint is not None and len(pts) >= 3:
            a, b, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2])
            n = (b - a).cross(c - a)
            if n.length > 1e-9 and n.dot(Vector(hint)) < 0:
                pts = pts[::-1]
                if uv: uv = uv[::-1]
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs); f.material_index = self.mi(m)
        if uv:
            for l, q in zip(f.loops, uv): l[self.uv].uv = q
        else: self.fin(vs, m, uvs)
        return f
    def grade(self, pts, m, uv=(0, 0, 1, 1)):
        """placa subdividida a partir de uma grade de pontos pts[j][i] (j = linhas de cima para baixo)"""
        nv = len(pts) - 1; nu = len(pts[0]) - 1
        vs = [[self.bm.verts.new(p) for p in row] for row in pts]
        idx = self.mi(m); u0, v0, u1, v1 = uv
        for j in range(nv):
            for i in range(nu):
                f = self.bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1])); f.material_index = idx
                for l, (a, b) in zip(f.loops, [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]):
                    l[self.uv].uv = (u0 + (u1 - u0) * a / nu, v0 + (v1 - v0) * b / nv)   # v = 0 é o alto da imagem
    def corda(self, p1, p2, r=0.03, m=None, seg=4):
        p1, p2 = Vector(p1), Vector(p2); d = p2 - p1; L = d.length
        if L < 1e-4: return
        r_ = bmesh.ops.create_cone(self.bm, cap_ends=False, segments=seg, radius1=r, radius2=r, depth=L); vs = r_['verts']
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        self.xform(vs, Matrix.Translation((p1 + p2) / 2) @ q.to_matrix().to_4x4())
        idx = self.mi(m or M['corda'])
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = idx
            for k, l in enumerate(f.loops): l[self.uv].uv = (k % 2 * 0.25, (l.vert.co - p1).length / 0.6)
    def done(self, col, extras=None, loc=None, ry=0):
        if loc is not None: bmesh.ops.translate(self.bm, verts=self.bm.verts[:], vec=(-loc[0], -loc[1], -loc[2]))
        bmesh.ops.transform(self.bm, matrix=CONV, verts=self.bm.verts[:])
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(self.name, me); col.objects.link(o)
        if loc is not None: o.location = (loc[0], -loc[2], loc[1])
        o.rotation_euler = (0, 0, ry)
        for k, v in (extras or {}).items(): o[k] = v
        self.tris = sum(len(p.vertices) - 2 for p in me.polygons)
        return o

def collection():
    c = bpy.data.collections.get('COL_Navio')
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    c = bpy.data.collections.new('COL_Navio'); bpy.context.scene.collection.children.link(c); return c

def mastro(S, Tm, d):
    x, z, b, r = XC + d['u'], ZA, d['base'], d['r']
    yc = b + d['cesto']
    # mastro real: parte de baixo no estático (aparece de cima), o resto some na visão tática
    S.cyl(r, r * 0.98, 2.9, (x, b + 1.45, z), M['madeira'], seg=12)
    S.cyl(r * 1.18, r * 1.25, 0.35, (x, b + 0.17, z), M['madeira'], seg=12)       # colar (enora)
    Tm.cyl(r * 0.98, r * 0.82, d['cesto'] - 2.9 + 1.4, (x, b + 2.9 + (d['cesto'] - 2.9 + 1.4) / 2, z), M['madeira'], seg=12)
    yy = b + 3.6
    while yy < yc - 0.8:   # abraçadeiras de ferro (cunhos)
        rr = lerp(r, r * 0.82, (yy - b) / d['cesto']) + 0.03
        Tm.cyl(rr, rr, 0.16, (x, yy, z), M['ferro'], seg=12); yy += 2.2
    # cesto da gávea: vaus, plataforma redonda com borda e a pega (pau de cesto)
    Tm.box((0.5, 0.3, 2 * d['rc'] + 0.4), (x - 0.4, yc - 0.25, z), M['madeira']); Tm.box((0.5, 0.3, 2 * d['rc'] + 0.4), (x + 0.4, yc - 0.25, z), M['madeira'])
    Tm.cyl(d['rc'], d['rc'], 0.16, (x, yc, z), M['tabuas'], seg=18)
    Tm.torus(d['rc'], 0.09, (x, yc + 0.35, z), M['madeira'], seg=20, tseg=4)
    for k in range(10):
        a = k * math.pi / 5; Tm.box((0.08, 0.45, 0.08), (x + math.cos(a) * d['rc'], yc + 0.15, z + math.sin(a) * d['rc']), M['madeira'])
    # mastaréu (de cima), com o tamborete e o calcês
    Tm.box((1.0, 0.45, 0.8), (x + 0.25, yc + 1.4, z), M['madeira'])
    hm = d['alt'] - d['cesto'] + 1.0
    Tm.cyl(r * 0.55, r * 0.32, hm, (x + 0.5, yc - 1.0 + hm / 2, z), M['madeira'], seg=10)
    top = b + d['alt']
    Tm.sphere(r * 0.45, (x + 0.5, top + 0.15, z), M['madeira'], seg=8, rings=5)                     # galope (bola)
    Tm.cyl(0.05, 0.05, 2.6, (x + 0.5, top + 1.3, z), M['madeira'], seg=4)                           # pau da flâmula
    flamula(Tm, (x + 0.5, top + 2.3, z), 6.5 if d['nome'] != 'mezena' else 4.0)
    for (h, hl, rv) in d['vergas']:
        verga(Tm, x + r + 0.15, b + h, z, hl, rv)
    for (yt, yb, wt, wb, bel) in d['velas']:
        vela_redonda(Tm, x + r + 0.35, b + yt, b + yb, z, wt, wb, bel)
    enxarcias(Tm, d)
    if d.get('latina'):
        latina(Tm, d)

def verga(Tm, x, y, z, hl, rv):
    Tm.cyl(rv * 0.55, rv, hl, (x, y, z - hl / 2), M['madeira'], seg=8, rx=math.pi / 2)
    Tm.cyl(rv, rv * 0.55, hl, (x, y, z + hl / 2), M['madeira'], seg=8, rx=math.pi / 2)
    Tm.box((0.5, 0.35, 0.5), (x - 0.1, y, z), M['madeira'])                         # racamento
    for s in (1, -1):                                                              # estribos (cabo dos pés)
        pts = [(x + 0.25, y - 0.1, z + s * 0.4)] + [(x + 0.3, y - 0.75 + 0.35 * (k / 3) ** 2, z + s * (0.4 + (hl - 0.6) * k / 3)) for k in (1, 2, 3)]
        for a, b in zip(pts, pts[1:]): Tm.corda(a, b, 0.022)

def vela_redonda(Tm, x0, yt, yb, z, wt, wb, belly, nu=12, nv=8, mat_=None):
    pts = []
    for j in range(nv + 1):
        s = j / nv; row = []
        for i in range(nu + 1):
            t = i / nu; w = lerp(wt, wb, s); v = lerp(-w, w, t)
            c = 1 - (2 * t - 1) ** 2
            off = belly * (math.sin(math.pi * min(1, s * 1.05)) ** 0.8) * (0.25 + 0.75 * c) + 0.08 * s
            off -= 0.35 * s * s * (1 - c)                     # punhos de baixo puxados para trás
            row.append((x0 + off, lerp(yt, yb, s) - 0.15 * c * s * s, z + v))
        pts.append(row)
    Tm.grade(pts, mat_ or M['vela'])

def latina(Tm, d):
    """mezena: verga inclinada (antena) e a vela latina triangular"""
    x, z, b = XC + d['u'], ZA, d['base']
    A = Vector((XC - 13.8, b + 5.2, z - 0.7)); Bt = Vector((XC - 28.3, b + 17.4, z - 0.7))
    Tm.corda(A, Bt, 0.19, M['madeira'], seg=8)
    C = Vector((XC - 27.0, b + 3.7, z - 0.7))
    nu, nv = 10, 7
    pts = []
    for j in range(nv + 1):
        rj = j / nv; row = []
        for i in range(nu + 1):
            s = i / nu
            top = A.lerp(Bt, s); bot = A.lerp(C, s)
            p = top.lerp(bot, rj)
            p.z -= 1.0 * math.sin(math.pi * rj) * math.sin(math.pi * s) + 0.05
            p.x += 0.25 * math.sin(math.pi * rj) * math.sin(math.pi * s)
            row.append(tuple(p))
        pts.append(row)
    Tm.grade(pts, M['vela'])
    Tm.corda(C, (XC - 26.6, QD + 1.35, ZA - 2.0), 0.03)          # escota

def flamula(Tm, p, L, nu=10):
    x, y, z = p
    pts = [[(x + L * i / nu, y + 0.0, z + 0.02 * math.sin(i)) for i in range(nu + 1)],
           [(x + L * i / nu, y - 0.45 * (1 - i / nu) - 0.02, z + 0.02 * math.sin(i)) for i in range(nu + 1)]]
    Tm.grade(pts, M['flamula'])

def bandeira(Tm, p, w, h, nu=10, nv=6, sentido=1):
    """pano preso no mastro (u = 0 do lado do pau) e solto para a proa (o vento vem de popa)"""
    x, y, z = p
    pts = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            t = i / nu
            row.append((x + sentido * w * t, y - h * j / nv - 0.25 * t * t, z + 0.25 * math.sin(t * 3.2) * t))
        pts.append(row)
    Tm.grade(pts, M['bandeira'])

def enxarcias(Tm, d):
    x, z, b = XC + d['u'], ZA, d['base']
    yc = b + d['cesto']
    n = 4 if d['nome'] == 'grande' else 3
    yb = {'grande': DK - 0.35, 'traquete': FC - 0.45, 'mezena': QD - 0.5}[d['nome']]
    for s in (1, -1):
        # enxárcias reais: das mesas de enxárcia até o cesto
        baixos = []
        for k in range(n):
            u = d['u'] - 0.4 + k * 1.05 if d['nome'] != 'mezena' else d['u'] - 0.6 + k * 1.0
            v = sup_v(u, yb) + 0.62
            p0 = Vector((XC + u, yb + 0.55, z + s * v)); p1 = Vector((x + 0.0, yc - 0.15, z + s * (d['rc'] * 0.55)))
            baixos.append((p0, p1))
            Tm.corda(p0, p1, 0.04)
            Tm.cyl(0.16, 0.16, 0.12, (p0.x, p0.y - 0.1, p0.z), M['madeira'], seg=8, rx=math.pi / 2)            # bigotas
            Tm.cyl(0.16, 0.16, 0.12, (p0.x, p0.y - 0.62, p0.z), M['madeira'], seg=8, rx=math.pi / 2)
            Tm.corda((p0.x, p0.y - 0.6, p0.z), (p0.x, yb + 0.05, p0.z), 0.05, M['ferro'])                  # cadeia
        # enfrechates (degraus de corda) entre as enxárcias
        y = yb + 1.4
        while y < yc - 1.0:
            for (a0, a1), (b0, b1) in zip(baixos, baixos[1:]):
                ta = (y - a0.y) / (a1.y - a0.y); tb = (y - b0.y) / (b1.y - b0.y)
                Tm.corda(a0.lerp(a1, ta), b0.lerp(b1, tb), 0.022)
            y += 0.62
        # enxárcias do mastaréu: da borda do cesto ao alto
        top = b + d['alt'] - 2.2
        cima = []
        for k in range(3):
            p0 = Vector((x - 0.6 + k * 0.6, yc + 0.3, z + s * (d['rc'] - 0.1))); p1 = Vector((x + 0.5, top, z + s * 0.25))
            cima.append((p0, p1)); Tm.corda(p0, p1, 0.03)
        y = yc + 1.1
        while y < top - 1.2:
            for (a0, a1), (b0, b1) in zip(cima, cima[1:]):
                ta = (y - a0.y) / (a1.y - a0.y); tb = (y - b0.y) / (b1.y - b0.y)
                Tm.corda(a0.lerp(a1, ta), b0.lerp(b1, tb), 0.018)
            y += 0.58
        # brandais (do alto do mastaréu às mesas, por trás)
        u = d['u'] - 2.0; v = sup_v(u, yb) + 0.62
        Tm.corda((x + 0.5, top + 1.0, z + s * 0.25), (XC + u, yb + 0.5, z + s * v), 0.035)

def estais(Tm):
    gr, tr, mz = MASTROS
    c = lambda a, b, r=0.05: Tm.corda(a, b, r)
    c((XC + 2.3, DK + 19.2, ZA), (XC + 16.6, FC + 0.6, ZA), 0.07)                 # estai grande
    c((XC + 2.6, DK + 32.5, ZA), (XC + 18.0, FC + 16.2, ZA))                       # estai do mastaréu grande
    c((XC + 17.9, FC + 15.8, ZA), (XC + 30.5, FC + 4.9, ZA), 0.065)               # estai do traquete (ao gurupés)
    c((XC + 18.1, FC + 27.6, ZA), (XC + 37.2, FC + 8.0, ZA))                       # estai do velacho
    c((XC - 20.7, QD + 12.8, ZA), (XC + 1.6, DK + 12.5, ZA), 0.045)               # estai da mezena
    # braços das vergas grandes e escotas das velas grandes
    for s in (1, -1):
        for (d, h, hl, alvo) in ((gr, 15.0, 8.4, (XC - 9.0, QD + 1.4, ZA + s * 5.9)), (gr, 27.2, 6.2, (XC - 18.0, QD + 13.0, ZA + s * 0.8)),
                                 (tr, 12.0, 7.2, (XC + 2.6, DK + 9.0, ZA + s * 0.6)), (tr, 23.4, 5.2, (XC + 2.6, DK + 22.0, ZA + s * 0.6))):
            c((XC + d['u'] + d['r'] + 0.15, d['base'] + h, ZA + s * hl), alvo, 0.03)
        c((XC + 3.2, DK + 7.6, ZA + s * 8.9), (XC - 6.5, DK + 1.3, ZA + s * (P.hw(-6.5) - 0.2)), 0.04)          # escotas da vela grande
        c((XC + 18.6, FC + 5.3, ZA + s * 7.7), (XC + 9.5, DK + 1.3, ZA + s * (P.hw(9.5) - 0.2)), 0.04)          # escotas do traquete
        c((XC + 3.2, DK + 7.6, ZA + s * 8.9), (XC + 2.6, DK + 15.0, ZA + s * 6.0), 0.025)                       # amantilho

def lanterna_grande(S, p, k=1.0):
    x, y, z = p
    S.cyl(0.08 * k, 0.1 * k, 0.7 * k, (x, y + 0.35 * k, z), M['ferro'], seg=6)
    S.cyl(0.42 * k, 0.32 * k, 0.12 * k, (x, y + 0.75 * k, z), M['ouro'], seg=8)
    S.cyl(0.36 * k, 0.42 * k, 0.95 * k, (x, y + 1.3 * k, z), M['lanterna'], seg=8)
    for a in range(8):
        aa = a * math.pi / 4; S.box((0.05 * k, 0.95 * k, 0.05 * k), (x + math.cos(aa) * 0.4 * k, y + 1.3 * k, z + math.sin(aa) * 0.4 * k), M['ouro'])
    S.cyl(0.46 * k, 0.05 * k, 0.6 * k, (x, y + 2.05 * k, z), M['ouro'], seg=8)
    S.sphere(0.09 * k, (x, y + 2.4 * k, z), M['ouro'], seg=6, rings=4)

def ancoras(S):
    for s in (1, -1):
        u = 21.0; v = P.hw(u) + 0.55; x, z = XC + u, ZA + s * v
        S.box((1.6, 0.35, 0.35), (x, FC + 0.2, ZA + s * (P.hw(u) + 0.3)), M['madeira'], ry=s * 0.0)          # turco (serviola)
        y = FC - 0.4
        S.cyl(0.09, 0.09, 3.2, (x + 0.6, y - 1.6, z), M['ferro'], seg=6)                                  # haste
        S.box((0.14, 0.14, 2.2), (x + 0.6, y - 0.15, z), M['madeira'])                                      # cepo
        for d_ in (-1, 1):
            S.corda((x + 0.6, y - 3.1, z), (x + 0.6 + d_ * 0.9, y - 2.3, z), 0.09, M['ferro'])
            S.cyl(0.18, 0.02, 0.4, (x + 0.6 + d_ * 1.0, y - 2.1, z), M['ferro'], seg=4)
        S.torus(0.22, 0.04, (x + 0.6, y + 0.1, z), M['ferro'], rx=math.pi / 2, seg=10, tseg=4)
        S.corda((x + 0.6, y + 0.3, z), (x, FC + 0.3, z - s * 0.2), 0.05)

# ================================================================ PEÇAS (cada uma no referencial L: frente = +z local, chão em y = 0)
def canhao(S, L):
    """reparo de madeira com 4 rodas (rodízios), cano de ferro com reforços, cascavel, cunha e as talhas"""
    m, f = M['clara'], M['ferro']
    for sx in (-1, 1):
        # gualdras (laterais) em degraus
        S.box((0.14, 0.42, 1.55), L(sx * 0.36, 0.48, -0.15), m, ry=L.a)
        S.box((0.14, 0.32, 0.9), L(sx * 0.36, 0.84, -0.5), m, ry=L.a)
        S.box((0.14, 0.22, 0.5), L(sx * 0.36, 1.06, -0.75), m, ry=L.a)
        for zz in (-0.7, 0.4):   # rodízios
            S.cyl(0.24, 0.24, 0.12, L(sx * 0.47, 0.24, zz), m, seg=12, ry=L.a, rz=math.pi / 2)
            S.cyl(0.06, 0.06, 0.16, L(sx * 0.47, 0.24, zz), f, seg=6, ry=L.a, rz=math.pi / 2)
        S.corda(L(sx * 0.36, 0.62, -0.95), L(sx * 0.5, DK * 0 + 0.75, -1.9), 0.03)          # talha de recuo
    for zz in (-0.7, 0.4): S.box((0.86, 0.12, 0.14), L(0, 0.24, zz), f, ry=L.a)            # eixos
    S.box((0.6, 0.1, 1.4), L(0, 0.32, -0.15), m, ry=L.a)                                     # leito
    S.box((0.4, 0.12, 0.5), L(0, 0.56, -0.75), m, ry=L.a, rx=-0.15)                          # cunha (de pontaria)
    # cano: da culatra para a boca (frente), com reforços e o bocal
    yb = 0.86
    segs = [(-0.95, 0.24), (-0.25, 0.23), (0.35, 0.2), (1.3, 0.17), (2.35, 0.155)]
    for (z1, r1), (z2, r2) in zip(segs, segs[1:]):
        S.cyl(r1, r2, z2 - z1, L(0, yb, (z1 + z2) / 2), f, seg=12, ry=L.a, rx=math.pi / 2)
    for zz, rr in ((-0.85, 0.27), (-0.25, 0.25), (0.35, 0.225), (2.3, 0.2)): S.cyl(rr, rr, 0.1, L(0, yb, zz), f, seg=12, ry=L.a, rx=math.pi / 2)
    S.cyl(0.21, 0.19, 0.2, L(0, yb, 2.45), f, seg=12, ry=L.a, rx=math.pi / 2)
    S.cyl(0.09, 0.09, 0.02, L(0, yb, 2.56), M['escuro'], seg=10, ry=L.a, rx=math.pi / 2)
    S.sphere(0.12, L(0, yb, -1.08), f, seg=8, rings=5)                                       # cascavel
    S.cyl(0.07, 0.07, 0.95, L(0, yb, 0.0), f, seg=6, ry=L.a, rz=math.pi / 2)                # munhões
    S.corda(L(-0.55, 0.6, 0.6), L(0, yb, -1.08), 0.035); S.corda(L(0.55, 0.6, 0.6), L(0, yb, -1.08), 0.035)   # retranca
    # soquete e lanada encostados
    S.corda(L(0.75, 0.05, -1.4), L(0.62, 0.15, 1.2), 0.035, M['madeira']); S.cyl(0.11, 0.11, 0.3, L(0.62, 0.17, 1.3), M['saco'], seg=6, ry=L.a, rx=math.pi / 2)

def barril(S, p, r=0.48, h=1.15, m=None, tampa=True):
    m = m or M['madeira']
    S.cyl(r * 0.86, r, h / 2, (p[0], p[1] + h / 4, p[2]), m, seg=12, uvs=1.0)
    S.cyl(r, r * 0.86, h / 2, (p[0], p[1] + h * 3 / 4, p[2]), m, seg=12, uvs=1.0)
    for yy in (0.1, 0.32, 0.68, 0.9): S.cyl(r * (0.93 if yy in (0.1, 0.9) else 0.995) + 0.015, r * (0.93 if yy in (0.1, 0.9) else 0.995) + 0.015, 0.06, (p[0], p[1] + h * yy, p[2]), M['ferro'], seg=12)
    if tampa: S.cyl(r * 0.84, r * 0.84, 0.02, (p[0], p[1] + h + 0.005, p[2]), M['tabuas'], seg=12)
def barril_polvora(S, p, empilhado=False):
    y = p[1] + (0.82 if empilhado else 0)
    S.cyl(0.36, 0.4, 0.4, (p[0], y + 0.2, p[2]), M['polvora'], seg=10, uvs=1.0); S.cyl(0.4, 0.36, 0.4, (p[0], y + 0.6, p[2]), M['polvora'], seg=10, uvs=1.0)
    S.cyl(0.33, 0.33, 0.02, (p[0], y + 0.81, p[2]), M['tabuas'], seg=10)
def caixote(S, p, s=1.0, ry=0, empilhado=False):
    y = p[1] + (0.85 if empilhado else 0)
    S.box((s, s * 0.85, s), (p[0], y + s * 0.425, p[2]), M['clara'], ry=ry, uvs=s * 1.2)
    for dy in (0.06, s * 0.79): S.box((s + 0.04, 0.09, s + 0.04), (p[0], y + dy, p[2]), M['madeira'], ry=ry)
    for k in (-1, 1):
        S.box((0.09, s * 0.85, s + 0.04), (p[0] + math.cos(ry) * k * s * 0.46, y + s * 0.425, p[2] - math.sin(ry) * k * s * 0.46), M['madeira'], ry=ry)
def saco(S, p, ry=0):
    S.sphere(0.42, (p[0], p[1] + 0.42, p[2]), M['saco'], seg=8, rings=6, sc=(1, 1.15, 0.85), ry=ry)
    S.cyl(0.14, 0.2, 0.25, (p[0], p[1] + 0.98, p[2]), M['saco'], seg=6); S.cyl(0.16, 0.16, 0.05, (p[0], p[1] + 0.92, p[2]), M['corda'], seg=6)
def bau(S, L, rico=False, tesouro=False):
    m = M['moveis'] if rico else M['madeira']
    S.box((1.4, 0.72, 0.8), L(0, 0.36, 0), m, ry=L.a, uvs=1.5)
    if tesouro:   # tampa aberta e moedas
        S.box((1.36, 0.06, 0.76), L(0, 0.68, 0), M['dourado_moeda'], ry=L.a)
        for k in range(14):
            S.cyl(0.06, 0.06, 0.02, L(RND.uniform(-0.6, 0.6), 0.72 + RND.uniform(0, 0.08), RND.uniform(-0.3, 0.3)), M['dourado_moeda'], seg=8, rx=RND.uniform(-0.4, 0.4))
        S.sphere(0.07, L(0.3, 0.78, 0.1), M['joia'], seg=6, rings=4); S.sphere(0.06, L(-0.35, 0.77, -0.05), M['pocao_r'], seg=6, rings=4)
        S.box((1.4, 0.08, 0.8), L(0, 1.05, -0.45), m, ry=L.a, rx=-1.35)
    else:
        S.cyl(0.4, 0.4, 1.4, L(0, 0.72, 0), m, seg=10, ry=L.a, rz=math.pi / 2)
    for dx in (-0.48, 0.48):
        S.box((0.09, 0.76, 0.84), L(dx, 0.38, 0), M['latao'] if rico else M['ferro'], ry=L.a)
    S.box((0.22, 0.24, 0.06), L(0, 0.6, 0.42), M['latao'], ry=L.a)
    for sx in (-1, 1): S.torus(0.1, 0.02, L(sx * 0.72, 0.5, 0), M['ferro'], ry=L.a, seg=8, tseg=4)
def rolo_corda(S, p, s=1.0):
    for k in range(4): S.torus(0.42 * s - k * 0.07 * s, 0.07 * s, (p[0], p[1] + 0.07 * s + k * 0.1 * s, p[2]), M['corda'], seg=16, tseg=5)
    S.cyl(0.18 * s, 0.18 * s, 0.02, (p[0], p[1] + 0.02, p[2]), M['escuro'], seg=8)
def balas(S, p):
    r = 0.13; pts = []
    for lay, n in ((0, 3), (1, 2), (2, 1)):
        off = (3 - n) * r
        for i in range(n):
            for j in range(n): pts.append((p[0] - 0.26 + off + i * 2 * r, p[1] + r + lay * r * 1.42, p[2] - 0.26 + off + j * 2 * r))
    S.box((0.85, 0.1, 0.85), (p[0], p[1] + 0.05, p[2]), M['madeira'])
    for q in pts: S.sphere(r, (q[0], q[1] + 0.08, q[2]), M['ferro'], seg=8, rings=5)
def escotilha(S, L, w, d, escada=False, grade=False):
    m = M['madeira']
    for sx in (-1, 1):
        S.box((0.2, 0.45, d + 0.4), L(sx * (w / 2 + 0.1), 0.22, 0), m, ry=L.a)
        S.box((w + 0.4, 0.45, 0.2), L(0, 0.22, sx * (d / 2 + 0.1)), m, ry=L.a)
    if grade:
        S.box((w, 0.06, d), L(0, 0.4, 0), M['grade'], ry=L.a, uvs=1.0)
        S.box((w, 0.4, d), L(0, 0.18, 0), M['escuro'], ry=L.a)
        return
    S.poly([L(-w / 2, -0.3, -d / 2), L(w / 2, -0.3, -d / 2), L(w / 2, -0.3, d / 2), L(-w / 2, -0.3, d / 2)], M['escuro'], hint=(0, 1, 0))
    if escada:   # escada descendo (ao longo do comprimento): degraus visíveis dentro do vão
        for k in range(6):
            zz = -d / 2 + 0.35 + k * (d - 0.6) / 6
            S.box((w * 0.62, 0.08, 0.36), L(0, -0.15 - k * 0.42, zz), M['clara'], ry=L.a)
        for sx in (-1, 1): S.box((0.1, 0.1, d - 0.2), L(sx * w * 0.32, -1.2, 0), M['madeira'], ry=L.a, rx=-0.55)
        for sx in (-1, 1): S.corda(L(sx * w * 0.36, 0.45, -d / 2 + 0.1), L(sx * w * 0.36, 1.25, -d / 2 + 0.1), 0.05, M['madeira'])
        S.corda(L(-w * 0.36, 1.25, -d / 2 + 0.1), L(w * 0.36, 1.25, -d / 2 + 0.1), 0.05, M['madeira'])
def cabrestante(S, L):
    S.cyl(0.85, 0.9, 0.25, L(0, 0.12, 0), M['madeira'], seg=14)
    S.cyl(0.5, 0.62, 1.0, L(0, 0.75, 0), M['madeira'], seg=10)
    for k in range(8):
        a = k * math.pi / 4; S.box((0.12, 0.9, 0.12), L(math.cos(a) * 0.62, 0.72, math.sin(a) * 0.62), M['clara'], ry=-a)
    S.cyl(0.7, 0.7, 0.3, L(0, 1.35, 0), M['madeira'], seg=12)
    for k in range(4):
        a = k * math.pi / 4; S.box((3.0, 0.11, 0.13), L(0, 1.42, 0), M['clara'], ry=L.a + a)
    for k in range(6):
        a = k * math.pi / 3; S.box((0.3, 0.12, 0.12), L(math.cos(a) * 1.0, 0.16, math.sin(a) * 1.0), M['ferro'], ry=-a)
def escaler(S, L):
    """bote de serviço emborcado não: de quilha para baixo nos picadeiros, com bancos e remos"""
    Lb = 5.6; Wb = 1.9
    def hw_(t): return Wb / 2 * max(0.0, 1 - abs(2 * t - 1) ** 2.4) ** 0.6
    n = 14; pts = []
    for i in range(n + 1):
        t = i / n; z = -Lb / 2 + Lb * t; w = hw_(t) if 0 < i < n else 0.05
        pts.append((z, w))
    yk = 0.75
    for s in (1, -1):
        for (z1, w1), (z2, w2) in zip(pts, pts[1:]):
            for (ya, ka), (yb_, kb) in (((0.0, 0.35), (0.55, 0.9)), ((0.55, 0.9), (0.85, 1.0))):
                q = [L(s * w1 * ka, yk + ya, z1), L(s * w2 * ka, yk + ya, z2), L(s * w2 * kb, yk + yb_, z2), L(s * w1 * kb, yk + yb_, z1)]
                S.poly(q, M['clara'] if ya > 0.3 else M['vermelho'], hint=L.v(s, 0))
    for (z1, w1), (z2, w2) in zip(pts, pts[1:]):
        S.poly([L(-w1 * 0.35, yk, z1), L(w1 * 0.35, yk, z1), L(w2 * 0.35, yk, z2), L(-w2 * 0.35, yk, z2)], M['vermelho'], hint=(0, -1, 0))
        S.poly([L(-w1 * 0.8, yk + 0.25, z1), L(w1 * 0.8, yk + 0.25, z1), L(w2 * 0.8, yk + 0.25, z2), L(-w2 * 0.8, yk + 0.25, z2)], M['tabuas'], hint=(0, 1, 0))
    for zz in (-1.4, 0.0, 1.3): S.box((Wb * 0.85 * (1 if abs(zz) < 1 else 0.85), 0.08, 0.32), L(0, yk + 0.6, zz), M['clara'], ry=L.a)
    for zz in (-1.6, 1.6):   # picadeiros
        S.box((1.8, 0.55, 0.3), L(0, 0.27, zz), M['madeira'], ry=L.a)
    for sx in (-0.35, 0.35): S.corda(L(sx, yk + 0.72, -2.2), L(sx + 0.1, yk + 0.68, 2.3), 0.045, M['clara'])     # remos deitados
    S.corda(L(0, yk + 0.9, Lb / 2 - 0.1), L(0.4, 0.05, Lb / 2 + 0.8), 0.03)
def timao(S, L):
    """roda do leme de frente para a popa (o timoneiro fica atrás dela), no pedestal com o eixo"""
    S.box((0.5, 0.85, 0.4), L(0, 0.42, 0.1), M['madeira'], ry=L.a)            # pedestal
    for sx in (-1, 1): S.box((0.12, 1.3, 0.4), L(sx * 0.32, 0.65, 0.1), M['madeira'], ry=L.a)
    y, zc = 1.55, -0.42
    S.cyl(0.08, 0.08, 0.7, L(0, y, -0.05), M['latao'], seg=8, ry=L.a, rx=math.pi / 2)
    S.torus(0.72, 0.06, L(0, y, zc), M['moveis'], ry=L.a, rx=math.pi / 2, seg=24, tseg=5)
    S.torus(0.3, 0.05, L(0, y, zc), M['moveis'], ry=L.a, rx=math.pi / 2, seg=12, tseg=4)
    S.cyl(0.14, 0.14, 0.2, L(0, y, zc), M['latao'], seg=10, ry=L.a, rx=math.pi / 2)
    for k in range(8):
        a = k * math.pi / 4
        p1 = L(math.cos(a) * 0.12, y + math.sin(a) * 0.12, zc); p2 = L(math.cos(a) * 1.0, y + math.sin(a) * 1.0, zc)
        S.corda(p1, p2, 0.035, M['moveis'], seg=5)
        S.sphere(0.06, L(math.cos(a) * 1.02, y + math.sin(a) * 1.02, zc), M['moveis'], seg=6, rings=4)
def bitacula(S, L):
    S.box((0.6, 0.95, 0.6), L(0, 0.48, 0), M['moveis'], ry=L.a)
    S.box((0.7, 0.08, 0.7), L(0, 0.98, 0), M['latao'], ry=L.a)
    S.sphere(0.27, L(0, 1.02, 0), M['vidro'], seg=10, rings=6, sc=(1, 0.6, 1))
    S.cyl(0.24, 0.24, 0.03, L(0, 1.03, 0), M['branco'], seg=12)
    S.box((0.32, 0.02, 0.03), L(0, 1.05, 0), M['vermelho'], ry=L.a)
    for sx in (-1, 1): S.sphere(0.13, L(sx * 0.42, 1.08, 0), M['vermelho'], seg=8, rings=5)
def claraboia(S, L):
    S.box((1.6, 0.4, 1.4), L(0, 0.2, 0), M['madeira'], ry=L.a)
    for sx in (-1, 1):
        q = [L(sx * 0.8, 0.4, -0.7), L(sx * 0.8, 0.4, 0.7), L(0, 0.8, 0.7), L(0, 0.8, -0.7)]
        S.poly(q, M['janela'], uv=[(0, 1), (1, 1), (1, 0), (0, 0)], hint=(sx, 1, 0) if True else None)
        S.corda(L(sx * 0.8, 0.42, -0.7), L(sx * 0.8, 0.42, 0.7), 0.04, M['latao'])
    S.corda(L(0, 0.8, -0.72), L(0, 0.8, 0.72), 0.05, M['latao'])
    for sz in (-0.7, 0.7): S.poly([L(-0.8, 0.4, sz), L(0.8, 0.4, sz), L(0, 0.8, sz)], M['madeira'], hint=L.v(0, sz))
def sino(S, L):
    for sx in (-1, 1): S.box((0.14, 1.9, 0.14), L(sx * 0.4, 0.95, 0), M['madeira'], ry=L.a)
    S.box((1.1, 0.14, 0.2), L(0, 1.95, 0), M['madeira'], ry=L.a)
    S.box((1.2, 0.1, 0.5), L(0, 2.1, 0), M['vermelho'], ry=L.a, rz=0.0)
    S.cyl(0.3, 0.12, 0.45, L(0, 1.62, 0), M['latao'], seg=12)
    S.torus(0.3, 0.035, L(0, 1.4, 0), M['latao'], seg=12, tseg=4)
    S.corda(L(0, 1.35, 0), L(0.1, 0.8, 0.2), 0.02)
def chamine(S, L):
    S.box((0.8, 0.3, 0.8), L(0, 0.15, 0), M['tijolo'], ry=L.a)
    S.cyl(0.24, 0.24, 2.0, L(0, 1.2, 0), M['ferro'], seg=10)
    S.cyl(0.3, 0.3, 0.12, L(0, 2.2, 0), M['ferro'], seg=10)
    S.cyl(0.42, 0.05, 0.3, L(0, 2.45, 0), M['ferro'], seg=10)
    S.cyl(0.18, 0.18, 0.02, L(0, 2.27, 0), M['fuligem'], seg=8)
def molinete(S, L):
    for sx in (-1, 1): S.box((0.35, 1.1, 0.45), L(sx * 1.5, 0.55, 0), M['madeira'], ry=L.a)
    S.cyl(0.32, 0.32, 2.7, L(0, 0.65, 0), M['madeira'], seg=8, ry=L.a, rz=math.pi / 2)
    for sx in (-0.7, 0.0, 0.7): S.cyl(0.36, 0.36, 0.12, L(sx, 0.65, 0), M['ferro'], seg=8, ry=L.a, rz=math.pi / 2)
    for k in range(3): S.torus(0.38, 0.07, L(-0.35 + k * 0.12, 0.65, 0), M['corda'], ry=L.a, rz=math.pi / 2, seg=10, tseg=4)
    S.corda(L(0.0, 0.35, 0.35), L(0.0, 0.05, 3.0), 0.09, M['ferro'])
def banco_amurada(S, L):
    S.box((3.2, 0.12, 0.7), L(0, 0.6, 0), M['clara'], ry=L.a)
    for sx in (-1.4, 0, 1.4): S.box((0.12, 0.58, 0.6), L(sx, 0.29, 0), M['madeira'], ry=L.a)
    for k in range(2): S.box((0.9, 0.12, 0.55), L(-0.8 + k * 1.6, 0.72, 0), M['tecido_vermelho'], ry=L.a)

def malagueta(S, x, z, y, R):
    """grade das cavilhas em volta do pé do mastro, com cavilhas e voltas de cabo"""
    for sx in (-1, 1):
        S.box((0.16, 0.16, 2 * R + 0.16), (x + sx * R, y + 0.95, z), M['clara'])
        S.box((2 * R + 0.16, 0.16, 0.16), (x, y + 0.95, z + sx * R), M['clara'])
        for k in (-1, 1):
            S.box((0.16, 0.95, 0.16), (x + sx * R, y + 0.47, z + k * R), M['madeira'])
    for k in range(5):
        t = -R * 0.8 + k * R * 0.4
        for sx in (-1, 1):
            for (px, pz) in ((x + sx * R, z + t), (x + t, z + sx * R)):
                S.cyl(0.035, 0.05, 0.55, (px, y + 1.0, pz), M['madeira'], seg=5)
                if (k + sx) % 2 == 0: S.torus(0.17, 0.04, (px, y + 0.72, pz), M['corda'], seg=8, tseg=4, rx=math.pi / 2 if pz != z else 0)

def cordas_amurada(S):
    """cavilhas e voltas de cabo nas amuradas, perto das enxárcias"""
    for (u0, u1) in ((-1.0, 5.5), (15.0, 20.0)):
        for s in (1, -1):
            u = u0
            while u < u1:
                y = (P.piso_A(u, s * (P.hw(u) - 0.6)) or DK) + 1.0; v = P.hw(u) - 0.45
                S.cyl(0.035, 0.05, 0.5, (XC + u, y, ZA + s * v), M['madeira'], seg=5)
                S.torus(0.16, 0.04, (XC + u, y - 0.3, ZA + s * v), M['corda'], seg=8, tseg=4, rx=math.pi / 2)
                u += 0.5

def lanterna_parede(S, L):
    S.box((0.7, 0.9, 0.06), L(0, 1.6, 0.0), M['vidro'], ry=L.a)
    S.box((0.85, 1.05, 0.1), L(0, 1.6, -0.05), M['madeira'], ry=L.a)
    S.cyl(0.14, 0.17, 0.4, L(0, 1.45, -0.25), M['lanterna'], seg=8)

# ================================================================ MÓVEIS DE B E C
def tapete(S, L, w, d, tex='t_vermelho'):
    S.poly([L(-w / 2, 0.025, -d / 2), L(w / 2, 0.025, -d / 2), L(w / 2, 0.025, d / 2), L(-w / 2, 0.025, d / 2)], M[tex], uv=[(0, 1), (1, 1), (1, 0), (0, 0)], hint=(0, 1, 0))
def vela_mesa(S, p, h=0.25, r=0.05):
    S.cyl(r, r, h, (p[0], p[1] + h / 2, p[2]), M['vela_cera'], seg=6)
    S.cyl(r * 1.9, r * 1.4, 0.05, (p[0], p[1] + 0.02, p[2]), M['latao'], seg=8)
    S.sphere(r * 0.6, (p[0], p[1] + h + 0.05, p[2]), M['chama'], seg=5, rings=4, sc=(1, 1.8, 1))
def livro_deitado(S, L, dx, dz, w=0.5, d=0.36, h=0.08, ry=0.0):
    c = RND.randrange(48); ci, cj = divmod(c, 16)
    S.box((w, h, d), L(dx, h / 2, dz), M['lombadas'], ry=L.a + ry)
def escrivaninha(S, L):
    m = M['moveis']
    S.box((3.0, 0.12, 1.4), L(0, 1.05, 0), m, ry=L.a)
    S.box((2.9, 0.04, 1.3), L(0, 1.12, 0), M['couro'], ry=L.a)
    for sx in (-1, 1):
        S.box((0.85, 0.95, 1.3), L(sx * 1.0, 0.48, 0), m, ry=L.a)
        for k in range(3):
            S.box((0.72, 0.24, 0.03), L(sx * 1.0, 0.2 + k * 0.3, -0.66), m, ry=L.a)
            S.sphere(0.035, L(sx * 1.0, 0.2 + k * 0.3, -0.69), M['latao'], seg=6, rings=4)
    S.box((1.2, 0.08, 1.3), L(0, 0.95, 0), m, ry=L.a)
    # em cima: livro aberto, tinteiro e pena, ampulheta, rolos de mapa, sextante
    S.box((0.75, 0.04, 0.5), L(-0.3, 1.18, -0.1), M['pergaminho'], ry=L.a + 0.1)
    S.box((0.04, 0.02, 0.5), L(-0.3, 1.21, -0.1), M['moveis'], ry=L.a + 0.1)
    S.cyl(0.07, 0.09, 0.12, L(0.45, 1.2, -0.25), M['escuro'], seg=8)
    S.corda(L(0.45, 1.25, -0.25), L(0.55, 1.6, -0.15), 0.012, M['branco'])
    S.cyl(0.11, 0.11, 0.04, L(0.9, 1.15, 0.1), M['latao'], seg=8); S.cyl(0.11, 0.11, 0.04, L(0.9, 1.53, 0.1), M['latao'], seg=8)
    S.sphere(0.09, L(0.9, 1.25, 0.1), M['vidro'], seg=6, rings=4, sc=(1, 1.1, 1)); S.sphere(0.09, L(0.9, 1.43, 0.1), M['vidro'], seg=6, rings=4, sc=(1, 1.1, 1))
    for k in range(3): S.cyl(0.05, 0.05, 0.7, L(-1.05, 1.2 + k * 0.1, 0.25 - k * 0.12), M['pergaminho'], seg=6, ry=L.a + 0.3, rz=math.pi / 2)
    S.torus(0.18, 0.02, L(0.1, 1.17, 0.35), M['latao'], seg=12, tseg=4, a0=0, a1=math.pi * 0.6)
def cadeira_capitao(S, L):
    S.box((1.0, 0.12, 0.9), L(0, 0.85, 0), M['moveis'], ry=L.a); S.box((0.9, 0.12, 0.8), L(0, 0.94, 0), M['couro'], ry=L.a)
    S.box((1.0, 1.6, 0.12), L(0, 1.7, -0.42), M['moveis'], ry=L.a); S.box((0.78, 1.25, 0.06), L(0, 1.65, -0.35), M['couro'], ry=L.a)
    S.sphere(0.12, L(-0.45, 2.55, -0.42), M['ouro'], seg=6, rings=4); S.sphere(0.12, L(0.45, 2.55, -0.42), M['ouro'], seg=6, rings=4)
    for sx in (-1, 1):
        S.box((0.12, 0.1, 0.85), L(sx * 0.5, 1.3, 0), M['moveis'], ry=L.a)
        S.box((0.1, 0.4, 0.1), L(sx * 0.5, 1.1, 0.35), M['moveis'], ry=L.a)
        for sz in (-1, 1): S.cyl(0.05, 0.07, 0.85, L(sx * 0.42, 0.42, sz * 0.36), M['moveis'], seg=6)
def cadeira(S, L):
    S.box((0.8, 0.1, 0.75), L(0, 0.8, 0), M['moveis'], ry=L.a); S.box((0.7, 0.07, 0.65), L(0, 0.87, 0), M['tecido_vermelho'], ry=L.a)
    S.box((0.8, 1.0, 0.08), L(0, 1.35, -0.35), M['moveis'], ry=L.a)
    for sx in (-1, 1):
        for sz in (-1, 1): S.cyl(0.045, 0.055, 0.8, L(sx * 0.33, 0.4, sz * 0.31), M['moveis'], seg=6)
def mesa_cartas(S, L):
    m = M['moveis']
    S.box((1.85, 0.12, 2.65), L(0, 1.05, 0), m, ry=L.a)
    S.box((1.6, 0.2, 2.4), L(0, 0.9, 0), m, ry=L.a)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.cyl(0.07, 0.09, 0.95, L(sx * 0.75, 0.48, sz * 1.1), m, seg=6); S.sphere(0.12, L(sx * 0.75, 0.45, sz * 1.1), m, seg=6, rings=4)
    S.box((0.9, 0.12, 1.9), L(0, 0.25, 0), m, ry=L.a)
    S.poly([L(-0.85, 1.115, -1.2), L(0.85, 1.115, -1.2), L(0.85, 1.115, 1.2), L(-0.85, 1.115, 1.2)], M['mapa'], uv=[(0, 0), (0, 1), (1, 1), (1, 0)], hint=(0, 1, 0))
    for (dx, dz) in ((-0.7, -1.1), (0.7, 1.1), (0.65, -1.05)):
        S.cyl(0.07, 0.07, 0.08, L(dx, 1.15, dz), M['latao'], seg=8)                     # pesos
    S.corda(L(0.1, 1.13, 0.2), L(0.35, 1.13, 0.75), 0.015, M['latao']); S.corda(L(0.1, 1.13, 0.2), L(-0.05, 1.13, 0.8), 0.015, M['latao'])   # compasso
    S.box((0.08, 0.02, 1.2), L(-0.4, 1.13, 0.0), M['moveis'], ry=L.a + 0.3)                                                              # régua
    vela_mesa(S, L(0.7, 1.11, 0.4)); vela_mesa(S, L(-0.7, 1.11, -0.4))
    S.cyl(0.05, 0.05, 0.28, L(-0.55, 1.25, 0.9), M['latao'], seg=8, rz=math.pi / 2, ry=L.a)                                              # luneta
def banco_janelas(S, L, larg):
    S.box((larg, 0.65, 0.9), L(0, 0.32, 0), M['moveis'], ry=L.a)
    for k in range(4):
        S.box((larg / 4 - 0.1, 0.18, 0.8), L(-larg / 2 + larg / 8 + k * larg / 4, 0.74, 0.02), M['tecido_vermelho'], ry=L.a)
    for x in (-larg * 0.35, larg * 0.1, larg * 0.38):
        S.sphere(0.25, L(x, 1.0, -0.2), M['tecido_azul' if x < 0 else 'tecido_creme'], seg=8, rings=5, sc=(1.2, 0.8, 0.5))
def cama_capitao(S, L):
    m = M['moveis']
    S.box((2.1, 0.6, 3.2), L(0, 0.3, 0), m, ry=L.a)
    S.box((1.95, 0.22, 3.05), L(0, 0.71, 0), M['tecido_creme'], ry=L.a)
    S.box((2.0, 0.12, 2.0), L(0, 0.86, 0.45), M['tecido_vermelho'], ry=L.a)
    S.sphere(0.35, L(0.0, 0.95, -1.15), M['tecido_creme'], seg=8, rings=5, sc=(2.2, 0.5, 1.0))
    for sx in (-1, 1):
        for sz in (-1, 1): S.box((0.14, 2.7, 0.14), L(sx * 1.02, 1.35, sz * 1.55), m, ry=L.a)
    S.box((2.2, 0.16, 3.3), L(0, 2.72, 0), m, ry=L.a)
    S.box((2.1, 1.0, 0.08), L(0, 1.25, -1.58), m, ry=L.a)                          # cabeceira
    S.box((0.06, 1.0, 3.1), L(1.04, 1.4, 0), m, ry=L.a)                           # lado da parede
    # cortinas do lado aberto (meio fechadas) e a sanefa
    for z0, z1 in ((-1.55, -0.75), (0.85, 1.55)):
        pts = [[L(-1.06, 2.62 - j * 0.55, lerp(z0, z1, i / 5) + 0.06 * math.sin(i * 2.2 + j)) for i in range(6)] for j in range(5)]
        S.grade([[(p[0], p[1], p[2]) for p in row] for row in pts], M['cortina'])
    S.box((0.1, 0.35, 3.3), L(-1.06, 2.5, 0), M['tecido_vermelho'], ry=L.a)
def estante(S, L, w=3.2, h=2.7, d=0.6, prat=5):
    m = M['moveis']
    S.box((w, h, 0.06), L(0, h / 2, -d / 2 + 0.03), m, ry=L.a)
    for sx in (-1, 1): S.box((0.1, h, d), L(sx * (w / 2 - 0.05), h / 2, 0), m, ry=L.a)
    S.box((w + 0.2, 0.16, d + 0.1), L(0, h + 0.08, 0.02), m, ry=L.a)
    gap = (h - 0.2) / prat
    for k in range(prat + 1):
        yy = 0.12 + k * gap
        S.box((w - 0.1, 0.05, d - 0.04), L(0, yy, 0), m, ry=L.a)
        S.box((w - 0.1, 0.04, 0.03), L(0, yy + 0.18, d / 2 - 0.03), m, ry=L.a)    # ripa que segura os livros no balanço
        if k < prat:
            x = -w / 2 + 0.15
            while x < w / 2 - 0.2:
                bw = RND.uniform(0.06, 0.12); bh = gap * RND.uniform(0.6, 0.9)
                if RND.random() < 0.08: x += 0.2; continue
                c = RND.randrange(48); ci, cj = divmod(c, 16)
                u0, u1 = cj / 16 + 0.004, (cj + 1) / 16 - 0.004; v0, v1 = ci * 0.25 + 0.005, (ci + 1) * 0.25 - 0.005
                zf = d / 2 - 0.05
                S.poly([L(x, yy + 0.03, zf), L(x + bw, yy + 0.03, zf), L(x + bw, yy + 0.03 + bh, zf), L(x, yy + 0.03 + bh, zf)], M['lombadas'], uv=[(u0, v1), (u1, v1), (u1, v0), (u0, v0)], hint=L.v(0, 1))
                S.box((bw, bh, d - 0.15), L(x + bw / 2, yy + 0.03 + bh / 2, -0.04), M['pergaminho'], ry=L.a)
                x += bw + 0.005
def armario(S, L):
    m = M['moveis']
    S.box((1.8, 2.6, 0.95), L(0, 1.3, 0), m, ry=L.a)
    S.box((1.95, 0.18, 1.05), L(0, 2.65, 0), m, ry=L.a); S.box((1.9, 0.15, 1.0), L(0, 0.08, 0), m, ry=L.a)
    for sx in (-1, 1):
        for dy in (0.8, 1.85): S.box((0.7, 0.85, 0.04), L(sx * 0.43, dy, 0.49), m, ry=L.a)
        S.sphere(0.04, L(sx * 0.08, 1.35, 0.52), M['latao'], seg=6, rings=4)
def globo(S, L):
    for k in range(3):
        a = k * 2 * math.pi / 3; S.corda(L(math.cos(a) * 0.45, 0.0, math.sin(a) * 0.45), L(0, 0.75, 0), 0.04, M['moveis'])
    S.torus(0.48, 0.04, L(0, 0.95, 0), M['moveis'], seg=16, tseg=4)
    S.sphere(0.42, L(0, 1.0, 0), M['globo'], seg=16, rings=10, uvsph=True, rx=0.4)
    S.torus(0.46, 0.025, L(0, 1.0, 0), M['latao'], rx=math.pi / 2 + 0.4, seg=16, tseg=4)
def armas(S, L):
    S.box((1.8, 1.3, 0.06), L(0, 1.75, 0), M['moveis'], ry=L.a)
    for sx in (-1, 1):   # sabres cruzados
        a = sx * 0.7
        p1 = L(-sx * 0.55, 1.25, 0.06); p2 = L(sx * 0.55, 2.25, 0.06)
        S.corda(p1, p2, 0.025, M['ferro'], seg=4)
        S.sphere(0.07, p1, M['latao'], seg=6, rings=4)
    S.corda(L(-0.8, 1.35, 0.07), L(0.8, 1.35, 0.07), 0.045, M['moveis'])          # mosquete
    S.corda(L(-0.1, 1.35, 0.07), L(0.75, 1.35, 0.07), 0.03, M['ferro'])
    for sx in (-0.55, 0.55):    # pistolas
        S.box((0.42, 0.08, 0.06), L(sx, 2.15, 0.08), M['ferro'], ry=L.a); S.box((0.1, 0.2, 0.06), L(sx - 0.2, 2.07, 0.08), M['moveis'], ry=L.a)
def garrafeira(S, L):
    S.box((1.2, 2.2, 0.5), L(0, 1.1, 0), M['moveis'], ry=L.a)
    for i in range(4):
        for j in range(6):
            S.cyl(0.07, 0.07, 0.04, L(-0.42 + i * 0.28, 0.3 + j * 0.3, 0.26), M['garrafa'] if (i + j) % 3 else M['vinho'], seg=8, ry=L.a, rx=math.pi / 2)
    S.cyl(0.07, 0.08, 0.3, L(0.25, 2.35, 0.0), M['garrafa'], seg=8); S.cyl(0.03, 0.03, 0.12, L(0.25, 2.55, 0.0), M['garrafa'], seg=6)
    S.cyl(0.06, 0.04, 0.12, L(-0.2, 2.27, 0.05), M['vidro'], seg=8)
def lavatorio(S, L):
    S.box((0.9, 0.9, 0.6), L(0, 0.45, 0), M['moveis'], ry=L.a)
    S.cyl(0.3, 0.2, 0.14, L(0, 0.97, 0.0), M['porcelana'], seg=12)
    S.cyl(0.1, 0.12, 0.3, L(0.3, 1.05, -0.15), M['porcelana'], seg=8)
    S.box((0.75, 0.9, 0.05), L(0, 1.75, -0.27), M['moveis'], ry=L.a); S.box((0.6, 0.72, 0.02), L(0, 1.75, -0.24), M['vidro'], ry=L.a)
def quadro(S, L, tex, w=1.6, h=1.15, y=1.85):
    S.box((w + 0.22, h + 0.22, 0.08), L(0, y, 0.0), M['ouro'], ry=L.a)
    S.poly([L(-w / 2, y - h / 2, 0.05), L(w / 2, y - h / 2, 0.05), L(w / 2, y + h / 2, 0.05), L(-w / 2, y + h / 2, 0.05)], M[tex], uv=[(0, 1), (1, 1), (1, 0), (0, 0)], hint=L.v(0, 1))
def lustre_obj(col, x, y_teto, z, nome):
    """lustre de ferro com velas, pendurado (balança com o navio): objeto próprio com a origem no gancho"""
    S = B(nome); y = y_teto - 1.0
    S.corda((x, y_teto, z), (x, y + 0.15, z), 0.025, M['ferro'])
    S.torus(0.65, 0.05, (x, y, z), M['ferro'], seg=18, tseg=4)
    for k in range(3):
        a = k * 2 * math.pi / 3; S.corda((x, y + 0.5, z), (x + math.cos(a) * 0.65, y, z + math.sin(a) * 0.65), 0.018, M['ferro'])
    for k in range(6):
        a = k * math.pi / 3; vela_mesa(S, (x + math.cos(a) * 0.65, y + 0.03, z + math.sin(a) * 0.65), h=0.22, r=0.045)
    return S.done(col, {'pendulo': 0.05, 'nivel': 'B', 'navio_balanca': 1}, loc=(x, y_teto, z))
def beliche_oficial(S, L, cor='imediato'):
    tec = {'imediato': 'tecido_azul', 'navegador': 'tecido_vermelho', 'medico': 'tecido_creme', 'intendente': 'tecido_azul'}[cor]
    m = M['moveis']
    S.box((2.1, 0.75, 1.0), L(0, 0.37, 0), m, ry=L.a)
    for k in (-0.5, 0.5): S.box((0.85, 0.5, 0.03), L(k, 0.38, 0.5), m, ry=L.a); S.sphere(0.035, L(k, 0.4, 0.53), M['latao'], seg=6, rings=4)
    S.box((2.0, 0.18, 0.9), L(0, 0.84, 0), M['tecido_creme'], ry=L.a)
    S.box((1.4, 0.1, 0.92), L(0.25, 0.97, 0.0), M[tec], ry=L.a)
    S.sphere(0.25, L(-0.75, 1.0, 0), M['tecido_creme'], seg=8, rings=5, sc=(1.0, 0.5, 1.4))
    S.box((2.1, 0.35, 0.08), L(0, 1.05, 0.48), m, ry=L.a)                      # tábua de proteção (para não cair no balanço)
    S.box((2.1, 0.08, 0.35), L(0, 2.1, -0.35), m, ry=L.a)                      # prateleira
    for k in range(5): S.box((0.08, 0.28, 0.22), L(-0.8 + k * 0.12, 2.28, -0.35), M['lombadas'], ry=L.a)
def mesinha(S, L, cor=''):
    S.box((1.0, 0.08, 0.7), L(0, 0.95, 0), M['moveis'], ry=L.a)
    S.box((0.9, 0.85, 0.6), L(0, 0.45, -0.02), M['moveis'], ry=L.a)
    S.box((0.5, 0.03, 0.35), L(-0.1, 1.0, 0.05), M['pergaminho'], ry=L.a + 0.2)
    vela_mesa(S, L(0.35, 0.99, -0.1), h=0.2)
    S.cyl(0.2, 0.2, 0.06, L(0, 0.6, 0.65), M['moveis'], seg=10)              # banquinho
    S.cyl(0.04, 0.05, 0.58, L(0, 0.3, 0.65), M['moveis'], seg=6)
def prateleira_frascos(S, L):
    for k in range(3):
        yy = 1.0 + k * 0.45
        S.box((1.6, 0.05, 0.3), L(0, yy, 0.15), M['moveis'], ry=L.a)
        for i in range(6):
            x = -0.65 + i * 0.26; r = RND.uniform(0.05, 0.08)
            mm = M[RND.choice(['pocao_v', 'pocao_r', 'pocao_a', 'vidro', 'porcelana'])]
            S.cyl(r, r, RND.uniform(0.18, 0.3), L(x, yy + 0.14, 0.15), mm, seg=6)
def rolos_mapas(S, L):
    S.cyl(0.32, 0.28, 0.7, L(0, 0.35, 0), M['moveis'], seg=10)
    for k in range(7):
        a = k * 2 * math.pi / 7; S.cyl(0.05, 0.05, 1.0, L(math.cos(a) * 0.16, 0.85, math.sin(a) * 0.16), M['pergaminho'], seg=6, rx=0.15 * math.cos(a), rz=0.15 * math.sin(a))
def mesa_rancho(S, L, teto):
    S.box((2.4, 0.1, 0.9), L(0, 1.0, 0), M['clara'], ry=L.a)
    for sx in (-1, 1): S.box((0.1, 0.95, 0.7), L(sx * 1.05, 0.48, 0), M['madeira'], ry=L.a)
    for sz in (-1, 1):
        S.box((2.3, 0.08, 0.32), L(0, 0.62, sz * 0.78), M['clara'], ry=L.a)
        for sx in (-1, 1): S.box((0.08, 0.6, 0.28), L(sx * 0.95, 0.3, sz * 0.78), M['madeira'], ry=L.a)
    for sx in (-1, 1): S.corda(L(sx * 1.1, 1.05, 0), L(sx * 1.1, teto, 0), 0.03)
    for k in range(4):   # canecas, pratos, pão
        x = -0.85 + k * 0.55
        S.cyl(0.07, 0.07, 0.18, L(x, 1.14, 0.25), M['madeira'], seg=8); S.cyl(0.16, 0.14, 0.03, L(x + 0.15, 1.07, -0.2), M['porcelana'], seg=10)
    S.sphere(0.13, L(0.6, 1.12, 0.05), M['saco'], seg=8, rings=5, sc=(1.4, 0.7, 1))
    S.cyl(0.2, 0.17, 0.22, L(-0.2, 1.16, 0.0), M['cobre'], seg=10)
def rede_obj(col, x, z, y_teto, nome, deitado=False):
    """rede de dormir de lona entre dois ganchos (balança com o navio)"""
    S = B(nome); L = 2.2; sag = 0.7
    pts = []
    for j in range(3):
        w = (j - 1) * 0.42; row = []
        for i in range(9):
            t = i / 8; xx = x - L / 2 + L * t
            yy = y_teto - 0.3 - sag * math.sin(math.pi * t) ** 0.9 * (1 - 0.25 * abs(w) / 0.42)
            row.append((xx, yy, z + w * math.sin(math.pi * t) ** 0.5))
        pts.append(row)
    S.grade(pts, M['lona'])
    for s in (-1, 1):
        S.corda((x + s * L / 2, y_teto - 0.3, z), (x + s * (L / 2 + 0.3), y_teto - 0.05, z), 0.025)
        S.torus(0.06, 0.015, (x + s * (L / 2 + 0.3), y_teto - 0.06, z), M['ferro'], seg=8, tseg=4)
    if deitado:
        S.sphere(0.34, (x + 0.1, y_teto - 0.88, z), M['tecido_azul'], seg=8, rings=5, sc=(2.0, 0.5, 0.75))
        S.sphere(0.17, (x - 0.7, y_teto - 0.78, z), M['tecido_creme'], seg=6, rings=4)
    return S.done(col, {'pendulo': 0.08, 'nivel': 'B', 'navio_balanca': 1}, loc=(x, y_teto, z))
def baldes(S, p):
    for k, (dx, dz) in enumerate(((0, 0), (0.45, 0.1), (0.2, 0.42))):
        q = (p[0] + dx, p[1], p[2] + dz)
        S.cyl(0.19, 0.16, 0.4, (q[0], q[1] + 0.2, q[2]), M['couro'], seg=10)
        S.torus(0.17, 0.015, (q[0], q[1] + 0.45, q[2]), M['corda'], rx=math.pi / 2, seg=8, tseg=3, a0=0, a1=math.pi)
    S.cyl(0.15, 0.15, 0.02, (p[0], p[1] + 0.33, p[2]), M['agua_balde'], seg=10)
def fogao(S, L, teto):
    S.box((2.3, 1.1, 2.4), L(0, 0.55, 0), M['tijolo'], ry=L.a, uvs=1.5)
    S.box((2.4, 0.12, 2.5), L(0, 1.15, 0), M['ferro'], ry=L.a)
    S.poly([L(-0.55, 0.15, -1.21), L(0.55, 0.15, -1.21), L(0.55, 0.8, -1.21), L(-0.55, 0.8, -1.21)], M['brasa'], hint=L.v(0, -1))   # boca do fogo
    S.box((1.3, 0.12, 0.08), L(0, 0.85, -1.23), M['ferro'], ry=L.a)
    for k in range(4): S.cyl(0.03, 0.03, 1.1, L(-0.45 + k * 0.3, 0.45, -1.25), M['ferro'], seg=4, rz=math.pi / 2, ry=L.a)
    S.cyl(0.55, 0.45, 0.7, L(0.4, 1.55, 0.3), M['ferro'], seg=12)          # caldeirão
    S.cyl(0.5, 0.5, 0.02, L(0.4, 1.86, 0.3), M['saco'], seg=12)
    S.cyl(0.32, 0.3, 0.4, L(-0.55, 1.4, -0.4), M['cobre'], seg=10)
    S.cyl(0.25, 0.25, teto - 1.2, L(-0.5, 1.2 + (teto - 1.2) / 2, 0.75), M['ferro'], seg=10)
    for k in range(4): S.corda(L(-0.9 + k * 0.6, teto - 0.1, -1.3), L(-0.9 + k * 0.6, teto - 0.7, -1.3), 0.015, M['ferro'])
    S.cyl(0.18, 0.16, 0.2, L(-0.9, teto - 0.8, -1.3), M['cobre'], seg=8); S.cyl(0.14, 0.12, 0.25, L(-0.3, teto - 0.85, -1.3), M['cobre'], seg=8)
    S.cyl(0.2, 0.2, 0.05, L(0.3, teto - 0.72, -1.3), M['ferro'], seg=10)
def mesa_cozinha(S, L):
    S.box((1.1, 0.12, 2.5), L(0, 1.0, 0), M['clara'], ry=L.a)
    for sx in (-1, 1):
        for sz in (-1, 1): S.box((0.12, 0.95, 0.12), L(sx * 0.45, 0.48, sz * 1.1), M['madeira'], ry=L.a)
    S.box((0.9, 0.08, 2.2), L(0, 0.3, 0), M['clara'], ry=L.a)
    S.box((0.55, 0.06, 0.4), L(0, 1.09, -0.5), M['madeira'], ry=L.a)
    S.box((0.04, 0.02, 0.3), L(0.12, 1.13, -0.5), M['ferro'], ry=L.a + 0.4)
    for k in range(4): S.sphere(0.08, L(-0.25 + (k % 2) * 0.15, 1.12, 0.3 + k * 0.12), M['alho'] if k % 2 else M['erva'], seg=6, rings=4)
    S.sphere(0.12, L(0.15, 1.12, 0.9), M['peixe'], seg=8, rings=5, sc=(0.6, 0.35, 2.2))
    S.cyl(0.2, 0.15, 0.12, L(-0.15, 1.12, 0.9), M['porcelana'], seg=10)
    for k in range(2): S.sphere(0.14, L(0.2, 1.15, -1.0 + k * 0.25), M['saco'], seg=6, rings=4, sc=(1.3, 0.8, 1))
    for k in range(3): S.cyl(0.1, 0.09, 0.2, L(-0.42, 0.42, -0.6 + k * 0.4), M['cobre'], seg=8)
def prateleira_pratos(S, L):
    for k in range(2):
        yy = 1.6 + k * 0.55
        S.box((2.0, 0.05, 0.32), L(0, yy, 0.16), M['clara'], ry=L.a)
        S.box((2.0, 0.04, 0.02), L(0, yy + 0.12, 0.31), M['clara'], ry=L.a)
        for i in range(7):
            x = -0.85 + i * 0.28
            if k == 0: S.cyl(0.14, 0.14, 0.03, L(x, yy + 0.16, 0.18), M['porcelana'], seg=10, rx=math.pi / 2 - 0.25, ry=L.a)
            else: S.cyl(0.07, 0.06, 0.16, L(x, yy + 0.1, 0.16), M['cobre'] if i % 2 else M['porcelana'], seg=8)
def pendurados(S, L, teto):
    S.cyl(0.04, 0.04, 2.2, L(0, teto - 0.25, 0), M['ferro'], seg=4, rx=math.pi / 2, ry=L.a)
    for k in range(6):
        z = -0.9 + k * 0.36
        S.corda(L(0, teto - 0.25, z), L(0, teto - 0.6, z), 0.012)
        if k % 3 == 0: S.sphere(0.16, L(0, teto - 0.8, z), M['presunto'], seg=8, rings=5, sc=(0.8, 1.4, 0.8))
        elif k % 3 == 1:
            for j in range(4): S.sphere(0.06, L(0, teto - 0.62 - j * 0.1, z), M['alho'], seg=5, rings=4)
        else: S.sphere(0.12, L(0, teto - 0.78, z), M['erva'], seg=6, rings=4, sc=(0.8, 1.6, 0.8))
def prateleira_cartuchos(S, L):
    S.box((3.2, 2.3, 0.06), L(0, 1.15, -0.27), M['madeira'], ry=L.a)
    for k in range(4):
        yy = 0.35 + k * 0.55
        S.box((3.2, 0.05, 0.55), L(0, yy, 0), M['madeira'], ry=L.a)
        for i in range(10): S.cyl(0.09, 0.09, 0.3, L(-1.4 + i * 0.31, yy + 0.18, 0.05), M['saco'], seg=6)
    for sx in (-1, 1): S.box((0.08, 2.3, 0.55), L(sx * 1.6, 1.15, 0), M['madeira'], ry=L.a)
def grades(S, L, comp, teto):
    n = int(comp / 0.22)
    for k in range(n + 1): S.cyl(0.03, 0.03, teto - 0.05, L(-comp / 2 + k * comp / n, teto / 2, 0), M['ferro'], seg=5)
    for yy in (0.08, 1.2, teto - 0.12): S.box((comp, 0.1, 0.08), L(0, yy, 0), M['ferro'], ry=L.a)
    S.box((0.15, 0.25, 0.12), L(comp * 0.25, 1.15, 0.05), M['ferro'], ry=L.a)       # fechadura da porta
def palha(S, L):
    S.sphere(0.9, L(0, 0.0, 0), M['palha'], seg=10, rings=5, sc=(1.4, 0.25, 0.9))
    S.box((0.5, 0.04, 0.9), L(0.6, 0.18, 0.2), M['tecido_creme'], ry=L.a + 0.3)
def algemas(S, L):
    for k in (-0.35, 0.35):
        S.torus(0.06, 0.015, L(k, 1.5, 0.05), M['ferro'], rx=math.pi / 2, seg=8, tseg=3)
        for j in range(5): S.torus(0.04, 0.012, L(k, 1.42 - j * 0.09, 0.07), M['ferro'], rx=(j % 2) * math.pi / 2, seg=6, tseg=3)
        S.torus(0.09, 0.02, L(k, 0.95, 0.09), M['ferro'], seg=8, tseg=3)
def balde(S, p):
    S.cyl(0.2, 0.17, 0.4, (p[0], p[1] + 0.2, p[2]), M['madeira'], seg=10)
    S.cyl(0.21, 0.21, 0.04, (p[0], p[1] + 0.3, p[2]), M['ferro'], seg=10)
def presuntos(S, L, teto):
    S.box((2.5, 0.12, 0.12), L(0, teto - 0.3, 0), M['madeira'], ry=L.a)
    for k in range(5):
        x = -1.0 + k * 0.5
        S.corda(L(x, teto - 0.3, 0), L(x, teto - 0.65, 0), 0.012)
        if k % 2 == 0: S.sphere(0.2, L(x, teto - 0.9, 0), M['presunto'], seg=8, rings=5, sc=(0.85, 1.4, 0.85))
        else:
            for j in range(4): S.sphere(0.07, L(x, teto - 0.72 - j * 0.13, 0), M['presunto'], seg=6, rings=4, sc=(1, 1.3, 1))
def rede_pesca(S, L):
    S.sphere(0.75, L(0, 0.1, 0), M['corda'], seg=10, rings=6, sc=(1.1, 0.45, 0.9))
    for k in range(5):
        a = k * 1.3; S.sphere(0.1, L(math.cos(a) * 0.6, 0.35, math.sin(a) * 0.5), M['clara'], seg=6, rings=4)
def velas_dobradas(S, L):
    for k in range(3): S.box((1.7 - k * 0.1, 0.25, 1.3 - k * 0.08), L(0, 0.13 + k * 0.25, 0), M['vela'], ry=L.a + k * 0.05)
    rolo_corda(S, L(0.2, 0.75, 0), 0.6)
def bomba(S, L, teto):
    S.cyl(0.18, 0.18, teto - 0.1, L(0, (teto - 0.1) / 2, 0), M['madeira'], seg=8)
    for yy in (0.5, 1.4, 2.3): S.cyl(0.2, 0.2, 0.08, L(0, yy, 0), M['ferro'], seg=8)
    S.box((0.08, 0.08, 1.4), L(0, 1.6, 0.55), M['madeira'], ry=L.a, rx=0.3)
    S.box((0.15, 0.15, 0.5), L(0, 1.0, 0.3), M['madeira'], ry=L.a)
    S.box((0.5, 0.3, 0.5), L(0, 0.15, 0.4), M['madeira'], ry=L.a)
def beliche(S, L, teto):
    m = M['madeira']
    for sx in (-1, 1):
        for sz in (-1, 1): S.box((0.12, teto - 0.1, 0.12), L(sx * 1.1, (teto - 0.1) / 2, sz * 0.5), m, ry=L.a)
    for yy in (0.35, 1.55):
        S.box((2.3, 0.1, 1.05), L(0, yy, 0), m, ry=L.a)
        S.box((2.2, 0.16, 0.95), L(0, yy + 0.13, 0), M['palha'], ry=L.a)
        S.box((1.2, 0.07, 0.97), L(RND.uniform(-0.4, 0.4), yy + 0.24, 0), M[RND.choice(['tecido_azul', 'tecido_vermelho', 'saco'])], ry=L.a + RND.uniform(-0.1, 0.1))
        S.box((2.3, 0.22, 0.06), L(0, yy + 0.18, 0.52), m, ry=L.a)
    S.sphere(0.2, L(-0.8, 0.6, 0), M['tecido_creme'], seg=6, rings=4, sc=(1, 0.5, 1.3))
def mastro_baixo(S, L, teto, r):
    S.cyl(r, r, teto, L(0, teto / 2, 0), M['madeira'], seg=14)
    for yy in (0.4, teto * 0.5, teto - 0.4): S.cyl(r + 0.03, r + 0.03, 0.14, L(0, yy, 0), M['ferro'], seg=14)
    for k in range(6):
        a = k * math.pi / 3; S.box((0.16, 0.5, 0.25), L(math.cos(a) * (r + 0.08), teto - 0.25, math.sin(a) * (r + 0.08)), M['clara'], ry=-a)
def escada_int(S, L, teto, larg, comp, mao=False):
    """escada do chão até o teto, subindo para +z local"""
    n = max(5, int(teto / (0.32 if not mao else 0.34)))
    for k in range(n):
        t = (k + 0.5) / n
        S.box((larg - 0.12, 0.08, 0.32 if not mao else 0.12), L(0, t * teto, -comp / 2 + t * comp), M['clara'], ry=L.a)
    for sx in (-1, 1):
        S.corda(L(sx * larg / 2, 0.0, -comp / 2), L(sx * larg / 2, teto, comp / 2), 0.07, M['madeira'], seg=4)
        S.corda(L(sx * (larg / 2 + 0.05), 1.1, -comp / 2 - 0.1), L(sx * (larg / 2 + 0.05), teto + 0.9, comp / 2), 0.035, M['corda' if mao else 'madeira'])
    # alçapão de luz no teto (para onde a escada sobe)
    S.poly([L(-larg / 2, teto - 0.01, comp / 2 - 0.9), L(larg / 2, teto - 0.01, comp / 2 - 0.9), L(larg / 2, teto - 0.01, comp / 2 + 0.2), L(-larg / 2, teto - 0.01, comp / 2 + 0.2)], M['mar_janela'], hint=(0, -1, 0))
def escotilha_baixo(S, L, w, d):
    for sx in (-1, 1):
        S.box((0.16, 0.4, d + 0.32), L(sx * (w / 2 + 0.08), 0.2, 0), M['madeira'], ry=L.a)
        S.box((w + 0.32, 0.4, 0.16), L(0, 0.2, sx * (d / 2 + 0.08)), M['madeira'], ry=L.a)
    S.poly([L(-w / 2, 0.01, -d / 2), L(w / 2, 0.01, -d / 2), L(w / 2, 0.01, d / 2), L(-w / 2, 0.01, d / 2)], M['escuro'], hint=(0, 1, 0))
    for sx in (-0.35, 0.35): S.box((0.08, 0.6, 0.08), L(sx, 0.55, -d / 2 + 0.15), M['madeira'], ry=L.a)
    S.box((0.8, 0.08, 0.08), L(0, 0.85, -d / 2 + 0.15), M['madeira'], ry=L.a)

# ================================================================ ESTRUTURA DOS CONVESES DE BAIXO (B e C)

# ================================================================ referenciais
def lerp(a, b, t): return a + (b - a) * t
def sstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
class Loc:
    """referencial de um móvel: L(dx, dy, dz) vira coordenada do mundo (frente = +z local)"""
    def __init__(self, x, z, ry, y=0.0): self.x, self.z, self.a, self.y = x, z, math.radians(ry), y
    def __call__(self, dx, dy, dz): return (self.x + math.cos(self.a) * dx + math.sin(self.a) * dz, self.y + dy, self.z - math.sin(self.a) * dx + math.cos(self.a) * dz)
    def v(self, dx, dz): return (math.cos(self.a) * dx + math.sin(self.a) * dz, 0, -math.sin(self.a) * dx + math.cos(self.a) * dz)
def sub(L, dx, dz, dy=0.0, dry=0.0):
    p = L(dx, 0, dz); return Loc(p[0], p[2], math.degrees(L.a) + dry, y=L.y + dy)
def LF(f):
    """referencial de um item da planta (a = 0: frente para a proa)"""
    return Loc(XC + f['u'], ZA + f['v'], f['a'] + 90, y=P.y_de(f['n'], f['u'], f['v']))
def W3(u, y, v): return (XC + u, y, ZA + v)

def us_de(u0, u1, passo=1.0, extra=()):
    us = [u0]
    while us[-1] < u1 - 1e-6: us.append(min(u1, us[-1] + passo))
    us = sorted(set([round(u, 4) for u in us] + [e for e in extra if u0 < e < u1]))
    return us

# ================================================================ CASCO
def mat_casco(y, u):
    if y < -0.25: return M['preto']
    if y < DK - 1.55: return M['casco']
    if y < DK - 1.0: return M['preto']
    if y < DK + 0.55: return M['vermelho']
    return M['ocre']
US = [P.U_POPA + (P.U_PROA - P.U_POPA) * (i / 120) for i in range(121)]
def casco(S):
    """costado (os dois bordos), painel de popa, cintas, mesas de enxárcia, portinholas"""
    secs = [(u, perfil(u)) for u in US]
    for s in (1, -1):
        for (u1, p1), (u2, p2) in zip(secs, secs[1:]):
            for j in range(len(p1) - 1):
                a1, a2, b1, b2 = p1[j], p1[j + 1], p2[j], p2[j + 1]
                yc = (a1[1] + a2[1] + b1[1] + b2[1]) / 4
                q = [(XC + u1, a1[1], ZA + s * a1[0]), (XC + u2, b1[1], ZA + s * b1[0]), (XC + u2, b2[1], ZA + s * b2[0]), (XC + u1, a2[1], ZA + s * a2[0])]
                if (Vector(q[1]) - Vector(q[0])).length < 1e-5 and (Vector(q[2]) - Vector(q[3])).length < 1e-5: continue
                uv = [(u1 / 3, a1[1] / 3), (u2 / 3, b1[1] / 3), (u2 / 3, b2[1] / 3), (u1 / 3, a2[1] / 3)]
                S.poly(q, mat_casco(yc, u1), uv=uv, hint=(0, 0, s))
    # fundo (a quilha une os dois bordos) e painel de popa
    for (u1, p1), (u2, p2) in zip(secs, secs[1:]):
        k1, k2 = p1[0], p2[0]
        S.poly([(XC + u1, k1[1], ZA - k1[0]), (XC + u2, k2[1], ZA - k2[0]), (XC + u2, k2[1], ZA + k2[0]), (XC + u1, k1[1], ZA + k1[0])], M['preto'], hint=(0, -1, 0))
    u0 = P.U_POPA; p0 = perfil(u0)
    for j in range(len(p0) - 1):
        (va, ya), (vb, yb) = p0[j], p0[j + 1]
        q = [(XC + u0, ya, ZA - va), (XC + u0, ya, ZA + va), (XC + u0, yb, ZA + vb), (XC + u0, yb, ZA - vb)]
        S.poly(q, mat_casco((ya + yb) / 2, u0), uv=[(-va / 3, ya / 3), (va / 3, ya / 3), (vb / 3, yb / 3), (-vb / 3, yb / 3)], hint=(-1, 0, 0))
    up = P.U_PROA; pp = perfil(up - 0.01)
    # cintas (verdugos)
    for yw, hh, m in ((DK - 1.27, 0.34, M['preto']), (YB + 1.85, 0.26, M['preto']), (-0.2, 0.22, M['preto']), (DK + 0.55, 0.16, M['ouro'])):
        for s in (1, -1):
            prev = None
            for u in US[1:-2]:
                v = sup_v(u, yw) + 0.09
                if v < 0.5: prev = None; continue
                cur = (XC + u, ZA + s * v)
                if prev:
                    (x1, z1), (x2, z2) = prev, cur
                    S.poly([(x1, yw - hh / 2, z1), (x2, yw - hh / 2, z2), (x2, yw + hh / 2, z2), (x1, yw + hh / 2, z1)], m, hint=(0, 0, s), uv=[(x1 / 3, 0), (x2 / 3, 0), (x2 / 3, hh / 3), (x1 / 3, hh / 3)])
                    S.poly([(x1, yw + hh / 2, z1), (x2, yw + hh / 2, z2), (x2, yw + hh / 2, z2 - s * 0.12), (x1, yw + hh / 2, z1 - s * 0.12)], m, hint=(0, 1, 0))
                prev = cur
    # mesas de enxárcia
    for (um, y) in ((2.5, DK - 0.35), (24.5, FC - 0.45), (-28.6, QD - 0.5)):
        for s in (1, -1):
            v = sup_v(um, y)
            S.box((5.2 if um < 20 else 4.2, 0.14, 0.8), (XC + um, y, ZA + s * (v + 0.37)), M['madeira'])
    # portinholas: bateria (com a tampa aberta) e cintura
    for c in P.CANHOES:
        u = c['u']; s = 1 if c['v'] > 0 else -1
        if c['nivel'] == 'B': y = YB + 1.05; portinhola(S, u, y, s, sup_v(u, y), tampa=True)
        elif c['nivel'] == 'A': y = DK + 0.78; portinhola(S, u, y, s, sup_v(u, y), tampa=False)
    for u in (-26.0, 18.0, -31.0):
        for s in (1, -1): portinhola(S, u, YB + 1.05, s, sup_v(u, YB + 1.05), tampa=True, fechada=True)
def portinhola(S, u, y, s, v, tampa=True, fechada=False, w=0.95, h=0.85):
    x = XC + u; z = ZA + s * (v + 0.015)
    S.poly([(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)], M['escuro'] if not fechada else M['vermelho'], hint=(0, 0, s))
    for dy in (-h / 2 - 0.06, h / 2 + 0.06): S.box((w + 0.24, 0.1, 0.1), (x, y + dy, z + s * 0.04), M['madeira'])
    for dx in (-w / 2 - 0.06, w / 2 + 0.06): S.box((0.1, h + 0.2, 0.1), (x + dx, y, z + s * 0.04), M['madeira'])
    if tampa and not fechada:
        a = math.radians(70)
        cy, cz = y + h / 2 + math.sin(a) * h / 2, z + s * (math.cos(a) * h / 2 + 0.06)
        S.box((w, h, 0.09), (x, cy, cz), M['vermelho'], rx=-s * (math.pi / 2 - a))
        S.corda((x - w * 0.35, y + h / 2 + 0.1, z + s * 0.02), (x - w * 0.35, cy + 0.2, cz + s * 0.25), 0.02)
        S.corda((x + w * 0.35, y + h / 2 + 0.1, z + s * 0.02), (x + w * 0.35, cy + 0.2, cz + s * 0.25), 0.02)

# ================================================================ CONVESES (lajes com piso em cima e forro embaixo)
def laje(S, y, u0, u1, meia, meia_baixo=None, buracos=(), mtop=None, mbot=None, vaus=True, topo=True, passo=1.0):
    """um convés: tábuas em cima (y), forro embaixo (y - ESP) e os vaus; buracos: (u0, u1, v0, v1)"""
    mtop = mtop or M['tabuas']; mbot = mbot or M['forro']; meia_baixo = meia_baixo or meia
    ex = [b[0] for b in buracos] + [b[1] for b in buracos]
    us = us_de(u0, u1, passo, ex)
    def faixas(a, b, wa, wb):
        out = [(-1.0, 1.0)]
        for (h0, h1, v0, v1) in buracos:
            if h0 - 1e-6 <= a and b <= h1 + 1e-6:
                w = min(wa, wb); out = [(-1.0, v0 / w), (v1 / w, 1.0)]
        return out
    for a, b in zip(us, us[1:]):
        for (yy, f, mm, hint, on) in ((y + 0.02, meia, mtop, (0, 1, 0), topo), (y - ESP, meia_baixo, mbot, (0, -1, 0), True)):
            if not on: continue
            wa, wb = f(a), f(b)
            if wa < 0.05 and wb < 0.05: continue
            for (t0, t1) in faixas(a, b, wa, wb):
                q = [(XC + a, yy, ZA + t0 * wa), (XC + a, yy, ZA + t1 * wa), (XC + b, yy, ZA + t1 * wb), (XC + b, yy, ZA + t0 * wb)]
                S.poly(q, mm, hint=hint, uvs=3.0)
    for (h0, h1, v0, v1) in buracos:       # bordas do vão (braçola)
        for vv in (v0, v1): S.box((h1 - h0, ESP + 0.02, 0.12), (XC + (h0 + h1) / 2, y - ESP / 2, ZA + vv), M['madeira'])
        for uu in (h0, h1): S.box((0.12, ESP + 0.02, v1 - v0), (XC + uu, y - ESP / 2, ZA + (v0 + v1) / 2), M['madeira'])
    if vaus:
        k = u0 + 0.8
        while k < u1 - 0.4:
            w = meia_baixo(k)
            skip = [b for b in buracos if b[0] - 0.2 < k < b[1] + 0.2]
            if w > 0.6:
                if skip:
                    v0, v1 = skip[0][2], skip[0][3]
                    S.box((0.3, 0.3, w + v0), (XC + k, y - ESP - 0.15, ZA + (v0 - w) / 2), M['madeira'])
                    S.box((0.3, 0.3, w - v1), (XC + k, y - ESP - 0.15, ZA + (v1 + w) / 2), M['madeira'])
                else:
                    S.box((0.3, 0.3, 2 * w), (XC + k, y - ESP - 0.15, ZA), M['madeira'])
            k += 1.7

def forro_lado(S, y0, y1, u0, u1, passo=1.0, cavernas=True, m=None):
    """o costado por dentro (forro de tábuas) entre y0 e y1, com as cavernas"""
    m = m or M['forro']; ys = [y0, lerp(y0, y1, 0.33), lerp(y0, y1, 0.66), y1]
    us = us_de(u0, u1, passo)
    for s in (1, -1):
        for a, b in zip(us, us[1:]):
            for ya, yb in zip(ys, ys[1:]):
                q = [(XC + a, ya, ZA + s * P.dentro(a, ya)), (XC + b, ya, ZA + s * P.dentro(b, ya)), (XC + b, yb, ZA + s * P.dentro(b, yb)), (XC + a, yb, ZA + s * P.dentro(a, yb))]
                S.poly(q, m, hint=(0, 0, -s), uv=[(a / 3, ya / 3), (b / 3, ya / 3), (b / 3, yb / 3), (a / 3, yb / 3)])
        if cavernas:
            k = u0 + 0.6
            while k < u1 - 0.3:
                pts = [(XC + k, yy, ZA + s * (P.dentro(k, yy) - 0.07)) for yy in ys]
                for p1, p2 in zip(pts, pts[1:]): S.corda(p1, p2, 0.1, M['madeira'], seg=4)
                S.box((0.22, 0.45, 0.45), (XC + k, y1 - 0.35, ZA + s * (P.dentro(k, y1) - 0.25)), M['madeira'], rx=s * 0.6)
                k += 1.7

def amurada(S, u0, u1, y0f, m_in=None):
    """face de dentro da amurada (de y0f(u) até a borda), corrimão por cima e balaústres"""
    m_in = m_in or M['vermelho']
    us = us_de(u0, u1, 0.6)
    for s in (1, -1):
        for a, b in zip(us, us[1:]):
            via, vib = P.meiaA(a), P.meiaA(b); voa, vob = P.hw(a), P.hw(b)
            ya, yb = y0f(a), y0f(b); ta, tb = borda(a), borda(b)
            S.poly([(XC + a, ya - 0.02, ZA + s * via), (XC + b, yb - 0.02, ZA + s * vib), (XC + b, tb - 0.12, ZA + s * vib), (XC + a, ta - 0.12, ZA + s * via)], m_in, hint=(0, 0, -s),
                   uv=[(a / 3, ya / 3), (b / 3, yb / 3), (b / 3, tb / 3), (a / 3, ta / 3)])
            S.poly([(XC + a, ta, ZA + s * (via - 0.08)), (XC + b, tb, ZA + s * (vib - 0.08)), (XC + b, tb, ZA + s * (vob + 0.06)), (XC + a, ta, ZA + s * (voa + 0.06))], M['madeira'], hint=(0, 1, 0))
            S.poly([(XC + a, ta - 0.12, ZA + s * (via - 0.08)), (XC + b, tb - 0.12, ZA + s * (vib - 0.08)), (XC + b, tb, ZA + s * (vib - 0.08)), (XC + a, ta, ZA + s * (via - 0.08))], M['madeira'], hint=(0, 0, -s))
        u = u0 + 0.6
        while u < u1 - 0.3:
            vi = P.meiaA(u); y0 = y0f(u); top = borda(u)
            if abs(u - P.UQ) > 0.5 and abs(u - P.UF) > 0.5:
                S.box((0.16, top - y0 - 0.1, 0.12), (XC + u, (y0 + top - 0.1) / 2, ZA + s * (vi - 0.06)), M['madeira'])
            u += 1.4

def balaustrada(S, pts, y_de, alt=1.15, passo=0.55, m=None):
    """corrimão com balaústres torneados; pts: lista de (u, v); y_de(u, v) = altura do piso ali"""
    m = m or M['madeira']
    for (u1, v1), (u2, v2) in zip(pts, pts[1:]):
        L = math.hypot(u2 - u1, v2 - v1); n = max(1, int(L / passo))
        for k in range(n + 1):
            t = k / n; u, v = lerp(u1, u2, t), lerp(v1, v2, t); y = y_de(u, v)
            S.cyl(0.06, 0.05, alt - 0.1, (XC + u, y + (alt - 0.1) / 2, ZA + v), m, seg=6)
            S.sphere(0.075, (XC + u, y + alt * 0.4, ZA + v), m, seg=6, rings=4)
        ya, yb = y_de(u1, v1), y_de(u2, v2)
        S.corda((XC + u1, ya + alt, ZA + v1), (XC + u2, yb + alt, ZA + v2), 0.085, m, seg=6)
        S.corda((XC + u1, ya + 0.12, ZA + v1), (XC + u2, yb + 0.12, ZA + v2), 0.06, m, seg=4)

def estrutura_conveses(S):
    meiaA, meiaB, meiaC = P.meiaA, P.meiaB, P.meiaC
    # porão
    laje(S, YC, P.C_U0, P.C_U1, meiaC, vaus=False)
    forro_lado(S, YC, YB - ESP, P.C_U0, P.C_U1)
    # bateria (piso) = teto do porão
    laje(S, YB, P.B_U0, P.B_U1, meiaB, meia_baixo=lambda u: P.dentro(u, YB - ESP) if P.C_U0 - 3 < u < P.C_U1 + 3 else meiaB(u) * 0.8,
         buracos=P.BURACOS['B'])
    forro_lado(S, YB, DK - ESP, P.B_U0, P.B_U1)
    # convés: cabines (popa), cintura (com a escotilha grande) e paiol do contramestre (proa) = teto da bateria
    laje(S, DK, P.A_U0, P.UQ, meiaA, meia_baixo=lambda u: P.dentro(u, DK - ESP), mtop=M['tabuas'])
    laje(S, DK, P.UQ, P.UF, meiaA, meia_baixo=lambda u: P.dentro(u, DK - ESP), buracos=P.BURACOS['A'], mtop=M['conves'])
    laje(S, DK, P.UF, P.A_U1, meiaA, meia_baixo=lambda u: P.dentro(u, DK - ESP), mtop=M['tabuas'])
    # tombadilho e castelo = tetos das cabines
    laje(S, QD, P.A_U0, P.UQ, meiaA, mtop=M['conves'])
    laje(S, FC, P.UF, P.A_U1, meiaA, mtop=M['conves'])
    # costado por dentro das cabines e do paiol de proa; amuradas da cintura, do tombadilho e do castelo
    forro_lado(S, DK, QD - ESP, P.A_U0, P.UQ, m=M['moveis'])
    forro_lado(S, DK, FC - ESP, P.UF, P.PROA_U1)
    amurada(S, P.UQ, P.UF, lambda u: DK)
    amurada(S, P.A_U0 + 0.2, P.UQ, lambda u: QD)
    amurada(S, P.UF, P.A_U1 - 0.4, lambda u: FC)
    # popa por dentro (cabine do capitão e sala de armas) e grade da popa no tombadilho
    u0 = P.A_U0
    for (y0, y1, w, m) in ((DK, QD - ESP, P.meiaA(u0), M['moveis']), (YB, DK - ESP, P.meiaB(P.B_U0), M['forro'])):
        uu = P.B_U0 if y0 == YB else u0
        S.poly([(XC + uu, y0, ZA - w), (XC + uu, y0, ZA + w), (XC + uu, y1, ZA + w), (XC + uu, y1, ZA - w)], m, hint=(1, 0, 0), uv=[(-w / 3, 0), (w / 3, 0), (w / 3, y1 / 3), (-w / 3, y1 / 3)])
    vi = P.meiaA(u0 + 0.2)
    S.poly([(XC + u0 + 0.2, QD, ZA - vi), (XC + u0 + 0.2, QD, ZA + vi), (XC + u0 + 0.2, borda(u0) - 0.1, ZA + vi), (XC + u0 + 0.2, borda(u0) - 0.1, ZA - vi)], M['vermelho'], hint=(1, 0, 0))
    S.box((0.5, 0.14, 2 * vi + 0.3), (XC + u0 + 0.1, borda(u0) + 0.02, ZA), M['madeira'])
    # proa por dentro: anteparas de proa da bateria, do porão e do paiol do contramestre
    for (uu, y0, y1, f) in ((P.B_U1, YB, DK - ESP, meiaB), (P.C_U1, YC, YB - ESP, meiaC), (P.PROA_U1, DK, FC - ESP, meiaA), (P.C_U0, YC, YB - ESP, meiaC)):
        w = f(uu); sg = -1 if uu > 0 else 1
        S.poly([(XC + uu, y0, ZA - w), (XC + uu, y0, ZA + w), (XC + uu, y1, ZA + w), (XC + uu, y1, ZA - w)], M['forro'], hint=(sg, 0, 0), uv=[(-w / 3, 0), (w / 3, 0), (w / 3, y1 / 3), (-w / 3, y1 / 3)])
        for vv in (-w * 0.5, 0, w * 0.5): S.box((0.16, y1 - y0, 0.2), (XC + uu + sg * 0.08, (y0 + y1) / 2, ZA + vv), M['madeira'])

# ================================================================ PAREDES, PORTAS E ESCADAS
def parede(S, u1, v1, u2, v2, y0, h, m=None, th=0.16, montantes=1.2):
    m = m or M['clara']
    x1, z1, x2, z2 = XC + u1, ZA + v1, XC + u2, ZA + v2
    L = math.hypot(x2 - x1, z2 - z1)
    if L < 0.05: return
    a = math.atan2(z2 - z1, x2 - x1)
    S.box((L, h, th), ((x1 + x2) / 2, y0 + h / 2, (z1 + z2) / 2), m, ry=-a, uvs=2.0)
    S.box((L, 0.18, th + 0.08), ((x1 + x2) / 2, y0 + 0.09, (z1 + z2) / 2), M['madeira'], ry=-a)
    S.box((L, 0.16, th + 0.08), ((x1 + x2) / 2, y0 + h - 0.08, (z1 + z2) / 2), M['madeira'], ry=-a)
    if montantes:
        k = 0.0
        while k <= L + 1e-6:
            t = k / L if L else 0
            S.box((0.12, h, th + 0.06), (lerp(x1, x2, t), y0 + h / 2, lerp(z1, z2, t)), M['madeira'], ry=-a)
            k += montantes
def antepara(S, u, w, porta, y0, h, m=None, larg=None):
    """parede de lado a lado em u (meia largura w), com uma porta |v| < porta"""
    if porta <= 0: parede(S, u, -w, u, w, y0, h, m); return
    parede(S, u, -w, u, -porta, y0, h, m); parede(S, u, porta, u, w, y0, h, m)
    alt = min(3.0, h - 0.3)
    parede(S, u, -porta, u, porta, y0 + alt + 0.12, h - alt - 0.12, m, montantes=0)    # verga por cima da porta
def porta(S, u, v, horiz, larg, y0, h, sentido=1, rico=False, folha=True, abre=95, dupla=False):
    """batentes, verga e a folha aberta encostada (horiz: a parede corre ao longo de u)"""
    x, z = XC + u, ZA + v; alt = min(3.0, h - 0.3)
    mm = M['moveis'] if rico else M['madeira']
    for g in (-1, 1):
        px, pz = (x + g * (larg / 2 + 0.08), z) if horiz else (x, z + g * (larg / 2 + 0.08))
        S.box((0.16, alt, 0.3) if horiz else (0.3, alt, 0.16), (px, y0 + alt / 2, pz), mm)
    S.box((larg + 0.34, 0.18, 0.3) if horiz else (0.3, 0.18, larg + 0.34), (x, y0 + alt + 0.09, z), M['ouro'] if rico else mm)
    if not folha: return
    folhas = [(-1, larg / 2), (1, larg / 2)] if dupla else [(-1, larg)]
    for g, w in folhas:
        w -= 0.06
        hx, hz = (x + g * larg / 2, z) if horiz else (x, z + g * larg / 2)
        base = (0.0 if g < 0 else math.pi) if horiz else (-math.pi / 2 if g < 0 else math.pi / 2)
        ang = base + math.radians(abre) * sentido * (-g)
        cx, cz = hx + math.cos(ang) * w / 2, hz - math.sin(ang) * w / 2
        S.box((w, alt - 0.05, 0.08), (cx, y0 + (alt - 0.05) / 2, cz), M['moveis'] if rico else M['clara'], ry=ang, uvs=1.5)
        S.box((w * 0.85, 0.1, 0.11), (cx, y0 + 0.5, cz), M['ferro'], ry=ang); S.box((w * 0.85, 0.1, 0.11), (cx, y0 + alt - 0.5, cz), M['ferro'], ry=ang)

def escada(S, e, corrimao=()):
    """escada maciça (cada degrau é um bloco até o piso de baixo: não se vê o mar por entre os degraus) e corrimãos"""
    rise = e['y1'] - e['y0']; n = max(4, int(round(rise / 0.42)))
    du = (e['u1'] - e['u0']) / n; w = e['v1'] - e['v0']; vm = (e['v0'] + e['v1']) / 2
    for k in range(n):
        ua = e['u0'] + du * k; ub = ua + du
        yt = e['y0'] + rise * (k + 1) / n
        h = yt - e['y0']
        S.box((abs(du) + 0.02, h, w), (XC + (ua + ub) / 2, e['y0'] + h / 2, ZA + vm), M['madeira'], uvs=1.5)          # bloco
        S.box((abs(du) + 0.1, 0.09, w - 0.04), (XC + (ua + ub) / 2 + du * 0.04, yt + 0.02, ZA + vm), M['clara'], uvs=1.5)   # pisada com bocel
    for v in corrimao:
        y_ = lambda u, v_, e=e: P.rampa(e, u)
        balaustrada(S, [(e['u0'], v), (e['u1'], v)], y_, alt=1.1, passo=0.6)

def escadas_e_vaos(S):
    E = {e['id']: e for e in P.ESCADAS}
    # tombadilho e castelo: degraus junto da amurada, corrimão do lado de dentro
    for s in (1, -1):
        e = E[f'tomb{s:+d}']; escada(S, e, corrimao=[e['v0'] if s > 0 else e['v1']])
        e = E[f'cast{s:+d}']; escada(S, e, corrimao=[e['v0'], e['v1']])
        # o vão entre a escada do castelo e a amurada: painel fechado
        vo = e['v1'] if s > 0 else e['v0']
        parede(S, e['u0'], vo, e['u0'], s * P.meiaA(e['u0']), DK, 1.35, M['vermelho'], montantes=0)
    # escada grande (cintura -> bateria) e escada do porão (bateria -> porão), dentro dos vãos
    escada(S, E['grande'], corrimao=[])
    escada(S, E['porao'], corrimao=[])
    # grades em volta dos vãos, no convés de cima
    balaustrada(S, [(-1.5, -1.8), (-8.0, -1.8), (-8.0, 1.8), (-1.5, 1.8)], lambda u, v: DK)
    balaustrada(S, [(6.0, -1.8), (12.5, -1.8), (12.5, 1.8), (6.0, 1.8)], lambda u, v: YB)
    # embaixo da escada grande (na bateria) o vão é fechado por tábuas; idem a do porão
    for (u0, u1, y0, y1) in ((-8.0, -1.5, YB, DK - ESP), (6.0, 12.5, YC, YB - ESP)):
        for vv in (-1.86, 1.86): parede(S, u0, vv, u1, vv, y0, y1 - y0, M['clara'], th=0.1, montantes=1.6)
    parede(S, -1.5, -1.86, -1.5, 1.86, YB, DK - ESP - YB, M['clara'], th=0.1)
    parede(S, 6.0, -1.86, 6.0, 1.86, YC, YB - ESP - YC, M['clara'], th=0.1)

def frentes(S):
    """frentes das cabines (tombadilho) e do castelo, vistas da cintura: painel vermelho, pilastras douradas,
    porta dupla larga, janelas; balaustrada na borda de cima"""
    for (uf, yt) in ((P.UQ, QD), (P.UF, FC)):
        sg = 1 if uf < 0 else -1
        x = XC + uf; w = P.meiaA(uf)
        h = yt - DK
        for (va, vb) in ((-w, -1.75), (1.75, w)):
            S.box((0.24, h, vb - va), (x, DK + h / 2, ZA + (va + vb) / 2), M['vermelho'], uvs=2.5)
        S.box((0.24, h - 3.1, 3.5), (x, DK + 3.1 + (h - 3.1) / 2, ZA), M['vermelho'])
        S.box((0.34, 0.22, 2 * w), (x + sg * 0.02, yt - 0.05, ZA), M['madeira'])
        S.box((0.3, 0.18, 2 * w), (x + sg * 0.02, DK + 0.09, ZA), M['madeira'])
        for v in (-w + 0.4, -4.2, -1.9, 1.9, 4.2, w - 0.4): S.box((0.3, h, 0.22), (x + sg * 0.04, DK + h / 2, ZA + v), M['ouro'])
        porta(S, uf, 0.0, False, 3.2, DK, h, sentido=1, rico=True, dupla=True, abre=100)
        for dz in (-3.05, 3.05):
            yw = DK + 1.7; xs = x + sg * 0.13
            S.poly([(xs, yw - 0.6, ZA + dz - 0.55), (xs, yw - 0.6, ZA + dz + 0.55), (xs, yw + 0.6, ZA + dz + 0.55), (xs, yw + 0.6, ZA + dz - 0.55)], M['janela'],
                   uv=[(0, 1), (1, 1), (1, 0), (0, 0)] if sg > 0 else [(1, 1), (0, 1), (0, 0), (1, 0)], hint=(sg, 0, 0))
            S.box((0.1, 0.12, 1.35), (xs + sg * 0.04, yw - 0.65, ZA + dz), M['ouro']); S.box((0.1, 0.12, 1.35), (xs + sg * 0.04, yw + 0.65, ZA + dz), M['ouro'])
        if uf < 0: balaustrada(S, [(uf - 0.12, -6.8), (uf - 0.12, 6.8)], lambda u, v: QD)
        else:
            balaustrada(S, [(uf + 0.12, -5.0), (uf + 0.12, 5.0)], lambda u, v: FC)
            for s in (1, -1): balaustrada(S, [(uf + 0.12, s * 7.6), (uf + 0.12, s * (P.meiaA(uf) - 0.1))], lambda u, v: FC)

def cabines(S):
    """embaixo do tombadilho: corredor dos oficiais (4 camarotes) e a cabine do capitão; embaixo do castelo: o paiol"""
    h = QD - ESP - DK
    antepara(S, P.U_CAP, P.meiaA(P.U_CAP), 1.6, DK, h, M['moveis'])
    porta(S, P.U_CAP, 0.0, False, 3.2, DK, h, sentido=-1, rico=True, dupla=True, abre=100)
    for s in (1, -1):
        (a0, a1), (b0, b1) = P.PORTA_CAB
        for (u1, u2) in ((P.U_CAP, a0), (a1, b0), (b1, P.UQ)): parede(S, u1, s * P.V_COR, u2, s * P.V_COR, DK, h)
        for (u1, u2) in ((a0, a1), (b0, b1)):
            parede(S, u1, s * P.V_COR, u2, s * P.V_COR, DK + 3.12, h - 3.12, montantes=0)
            porta(S, (u1 + u2) / 2, s * P.V_COR, True, u2 - u1, DK, h, sentido=-s, abre=95)
            S.box((0.5, 0.2, 0.03), (XC + u2 + 0.4, DK + 2.2, ZA + s * (P.V_COR - 0.1)), M['latao'])    # plaquinha
        parede(S, P.U_DIV, s * P.V_COR, P.U_DIV, s * P.meiaA(P.U_DIV), DK, h)
    # janelas de popa por dentro (o mar lá fora) e cortinas
    u0 = P.A_U0; x = XC + u0 + 0.03
    for v in (-4.8, -2.4, 0.0, 2.4, 4.8):
        y0, y1 = DK + 0.95, DK + 2.75; w = 1.6
        S.poly([(x, y0, ZA + v - w / 2), (x, y0, ZA + v + w / 2), (x, y1, ZA + v + w / 2), (x, y1, ZA + v - w / 2)], M['mar_janela'],
               uv=[((v + 7) / 14 - 0.06, 1), ((v + 7) / 14 + 0.06, 1), ((v + 7) / 14 + 0.06, 0.3), ((v + 7) / 14 - 0.06, 0.3)], hint=(1, 0, 0))
        S.poly([(x + 0.04, y0, ZA + v - w / 2), (x + 0.04, y0, ZA + v + w / 2), (x + 0.04, y1, ZA + v + w / 2), (x + 0.04, y1, ZA + v - w / 2)], M['vidro'], hint=(1, 0, 0))
        for k in range(1, 3): S.box((0.06, 0.05, w), (x + 0.06, lerp(y0, y1, k / 3), ZA + v), M['moveis'])
        S.box((0.06, y1 - y0, 0.05), (x + 0.06, (y0 + y1) / 2, ZA + v), M['moveis'])
        for g in (-1, 1): S.box((0.14, y1 - y0 + 0.3, 0.14), (x + 0.07, (y0 + y1) / 2, ZA + v + g * (w / 2 + 0.07)), M['ouro'])
    for v in (-6.0, 6.0):
        pts = [[(x + 0.15 + 0.05 * math.sin(i * 2 + j), DK + 3.0 - j * 0.48, ZA + v - 0.35 + i * 0.14) for i in range(6)] for j in range(6)]
        S.grade(pts, M['cortina'])
    # bateria: anteparas da sala de armas e da cozinha (vão largo, sem porta)
    hB = DK - ESP - YB
    antepara(S, -26.0, P.meiaB(-26.0), 1.7, YB, hB, M['clara'])
    porta(S, -26.0, 0.0, False, 3.4, YB, hB, sentido=1, abre=100)
    antepara(S, 16.0, P.meiaB(16.0), 2.3, YB, hB, M['clara'])
    porta(S, 16.0, 0.0, False, 4.6, YB, hB, folha=False)
    # porão: antepara do paiol de pólvora (porta de chapa aberta) e a "sala da luz"
    hC = YB - ESP - YC
    antepara(S, -24.0, P.meiaC(-24.0), 1.45, YC, hC, M['madeira'])
    porta(S, -24.0, 0.0, False, 2.9, YC, hC, sentido=1, abre=172)
    S.box((0.1, 0.7, 0.8), (XC - 24.0, YC + 1.6, ZA + 2.0), M['vidro'])
    S.box((0.04, 0.5, 0.5), (XC - 23.92, YC + 2.1, ZA - 2.0), M['polvora'])

def portinholas_int(S):
    """portinholas por dentro, na bateria: a luz do mar entra"""
    for c in P.CANHOES:
        if c['nivel'] != 'B': continue
        s = 1 if c['v'] > 0 else -1; u = c['u']; yc = YB + 1.05; v = P.dentro(u, yc) - 0.02
        x, z = XC + u, ZA + s * v; w, h = 0.95, 0.8
        S.poly([(x - w / 2, yc - h / 2, z), (x + w / 2, yc - h / 2, z), (x + w / 2, yc + h / 2, z), (x - w / 2, yc + h / 2, z)], M['mar_janela'],
               uv=[(0.3, 0.9), (0.5, 0.9), (0.5, 0.35), (0.3, 0.35)], hint=(0, 0, -s))
        for dy in (-h / 2 - 0.07, h / 2 + 0.07): S.box((w + 0.3, 0.12, 0.16), (x, yc + dy, z - s * 0.05), M['madeira'])
        for dx in (-w / 2 - 0.07, w / 2 + 0.07): S.box((0.12, h + 0.2, 0.16), (x + dx, yc, z - s * 0.05), M['madeira'])
        for k in (-0.5, 0.5): S.torus(0.1, 0.025, (x + k * 0.9, yc + 0.6, z - s * 0.08), M['ferro'], seg=8, tseg=3)

# ================================================================ MASTREAÇÃO (posições novas, navio maior)
MASTROS = [
    dict(nome='grande', u=2.0, base=DK, r=0.72, alt=38.0, cesto=21.5, rc=2.1,
         vergas=[(16.8, 10.9, 0.3), (30.5, 8.0, 0.22)], velas=[(16.55, 8.6, 10.3, 11.6, 1.8), (30.25, 22.3, 7.7, 9.7, 1.4)]),
    dict(nome='traquete', u=24.0, base=FC, r=0.62, alt=32.0, cesto=17.6, rc=1.8,
         vergas=[(13.2, 9.0, 0.26), (25.7, 6.5, 0.19)], velas=[(12.95, 5.8, 8.6, 9.6, 1.5), (25.45, 18.0, 6.2, 7.9, 1.2)]),
    dict(nome='mezena', u=-29.0, base=QD, r=0.5, alt=25.0, cesto=14.5, rc=1.45, latina=True, vergas=[], velas=[]),
]
def latina(Tm, d):
    """mezena: verga inclinada (antena) e a vela latina triangular"""
    u, b = d['u'], d['base']; z = ZA
    A = Vector((XC + u + 7.6, b + 5.6, z - 0.8)); Bt = Vector((XC + u - 8.6, b + 19.6, z - 0.8))
    Tm.corda(A, Bt, 0.21, M['madeira'], seg=8)
    C = Vector((XC + u - 7.2, b + 4.0, z - 0.8))
    nu, nv = 10, 7
    pts = []
    for j in range(nv + 1):
        rj = j / nv; row = []
        for i in range(nu + 1):
            s = i / nu
            top = A.lerp(Bt, s); bot = A.lerp(C, s)
            p = top.lerp(bot, rj)
            p.z -= 1.2 * math.sin(math.pi * rj) * math.sin(math.pi * s) + 0.05
            p.x += 0.3 * math.sin(math.pi * rj) * math.sin(math.pi * s)
            row.append(tuple(p))
        pts.append(row)
    Tm.grade(pts, M['vela'])
    Tm.corda(C, (XC + P.U_POPA + 1.2, QD + 1.35, ZA - 2.4), 0.03)
def estais(Tm):
    gr, tr, mz = MASTROS
    c = lambda a, b, r=0.05: Tm.corda(a, b, r)
    xg, xt, xm = XC + gr['u'], XC + tr['u'], XC + mz['u']
    c((xg + 0.3, DK + gr['cesto'] - 0.3, ZA), (xt - 1.6, FC + 0.6, ZA), 0.08)
    c((xg + 0.6, DK + gr['alt'] - 1.5, ZA), (xt + 0.4, FC + tr['alt'] - 12.0, ZA))
    c((xt + 0.4, FC + tr['cesto'] - 0.3, ZA), (XC + P.U_PROA + 6.0, FC + 3.6, ZA), 0.07)
    c((xt + 0.6, FC + tr['alt'] - 1.5, ZA), (XC + P.U_GURUPES - 1.0, FC + 9.4, ZA))
    c((xm + 0.3, QD + mz['cesto'] - 0.6, ZA), (xg - 0.4, DK + 14.0, ZA), 0.05)
    for s in (1, -1):
        for (d, h, hl, alvo) in ((gr, 16.8, 10.9, (XC - 12.0, QD + 1.4, ZA + s * 7.6)), (gr, 30.5, 8.0, (xm + 2.0, QD + 14.0, ZA + s * 0.8)),
                                 (tr, 13.2, 9.0, (xg + 1.0, DK + 11.0, ZA + s * 0.7)), (tr, 25.7, 6.5, (xg + 1.0, DK + 25.0, ZA + s * 0.7))):
            c((XC + d['u'] + d['r'] + 0.15, d['base'] + h, ZA + s * hl), alvo, 0.03)
        c((xg + 1.2, DK + 8.6, ZA + s * 11.6), (XC - 8.0, DK + 1.3, ZA + s * (P.meiaA(-8.0) + 0.2)), 0.04)
        c((xt + 1.2, FC + 5.8, ZA + s * 9.6), (XC + 12.0, DK + 1.3, ZA + s * (P.meiaA(12.0) + 0.2)), 0.04)
        c((xg + 1.2, DK + 8.6, ZA + s * 11.6), (xg + 0.6, DK + 16.8, ZA + s * 7.8), 0.025)
def gurupes(S, Tm):
    d = 8.0     # a proa nova fica 8 unidades mais à frente que a antiga
    a = Vector((XC + 21.5 + d, FC + 0.1, ZA)); b = Vector((XC + P.U_GURUPES, FC + 10.2, ZA))
    S.corda(a, a.lerp(b, 0.25), 0.5, M['madeira'], seg=10)
    Tm.corda(a.lerp(b, 0.25), b, 0.36, M['madeira'], seg=10)
    for t in (0.18, 0.27):
        p = a.lerp(b, t); S.torus(0.54, 0.06, tuple(p), M['corda'], rz=math.atan2(b.y - a.y, b.x - a.x) + math.pi / 2, seg=12, tseg=4)
    p = a.lerp(b, 0.72); yv = p.y - 1.2
    verga(Tm, p.x, yv, ZA, 4.4, 0.16)
    Tm.corda(p, (p.x, yv, ZA), 0.04)
    vela_redonda(Tm, p.x + 0.25, yv - 0.2, yv - 3.8, ZA, 4.2, 4.6, 0.9, nu=8, nv=5)
    bk = [(24.0 + d, DK + 0.2), (27.0 + d, DK + 0.6), (29.5 + d, DK + 1.3)]
    for (u1, y1), (u2, y2) in zip(bk, bk[1:]): S.corda((XC + u1, y1, ZA), (XC + u2, y2, ZA), 0.38, M['vermelho'], seg=8)
    S.box((3.2, 0.12, 2.0), (XC + 25.6 + d, DK + 0.45, ZA), M['grade'], rz=0.12)
    for s in (1, -1):
        pts = [(XC + 24.6 + d, FC + 0.6, ZA + s * 1.8), (XC + 27.0 + d, DK + 2.2, ZA + s * 1.0), (XC + 29.2 + d, DK + 1.7, ZA + s * 0.25)]
        for q1, q2 in zip(pts, pts[1:]): S.corda(q1, q2, 0.1, M['ouro'], seg=6)
    fx, fy = XC + 30.2 + d, DK + 1.6
    S.sphere(0.62, (fx, fy, ZA), M['branco'], seg=10, rings=7, sc=(1.7, 0.8, 0.85))
    S.sphere(0.34, (fx + 1.1, fy + 0.5, ZA), M['branco'], seg=8, rings=6)
    S.cyl(0.13, 0.02, 0.8, (fx + 1.7, fy + 0.45, ZA), M['ouro'], seg=6, rz=-math.pi / 2)
    for s in (1, -1):
        S.sphere(0.065, (fx + 1.3, fy + 0.6, ZA + s * 0.22), M['escuro'], seg=6, rings=4)
        asa = [(fx + 0.2, fy + 0.2, ZA + s * 0.4), (fx - 0.7, fy + 1.0, ZA + s * 1.8), (fx - 1.8, fy + 1.1, ZA + s * 2.6), (fx - 1.3, fy + 0.3, ZA + s * 1.3)]
        S.poly(asa, M['branco'], hint=(0, 1, 0)); S.poly(asa, M['branco'], hint=(0, -1, 0))
def popa(S, Tm):
    """painel de popa: janelas da cabine do capitão (DK) e da sala de armas (bateria), varanda, galerias, lanternas"""
    u0 = P.U_POPA; x = XC + u0 - 0.02
    def janela(y, v, w=1.2, h=1.4):
        S.poly([(x, y - h / 2, ZA + v + w / 2), (x, y - h / 2, ZA + v - w / 2), (x, y + h / 2, ZA + v - w / 2), (x, y + h / 2, ZA + v + w / 2)], M['janela'], uv=[(0, 1), (1, 1), (1, 0), (0, 0)], hint=(-1, 0, 0))
        S.box((0.12, h + 0.22, 0.12), (x - 0.05, y, ZA + v - w / 2 - 0.06), M['ouro']); S.box((0.12, h + 0.22, 0.12), (x - 0.05, y, ZA + v + w / 2 + 0.06), M['ouro'])
        S.box((0.14, 0.14, w + 0.3), (x - 0.06, y - h / 2 - 0.07, ZA + v), M['ouro']); S.box((0.18, 0.2, w + 0.4), (x - 0.07, y + h / 2 + 0.1, ZA + v), M['ouro'])
    for v in (-3.6, -1.8, 0.0, 1.8, 3.6): janela(YB + 1.8, v, w=1.0, h=1.1)
    for v in (-4.8, -2.4, 0.0, 2.4, 4.8): janela(DK + 1.85, v, w=1.6, h=1.8)
    yv = DK + 0.35; Wv = 10.6
    S.box((1.1, 0.14, Wv), (x - 0.55, yv, ZA), M['madeira'])
    S.box((0.25, 0.4, Wv + 0.2), (x - 0.15, yv - 0.25, ZA), M['vermelho'])
    for k in range(23):
        v = -Wv / 2 + 0.1 + k * (Wv - 0.2) / 22
        S.cyl(0.05, 0.05, 0.9, (x - 1.05, yv + 0.5, ZA + v), M['ouro'], seg=6); S.sphere(0.07, (x - 1.05, yv + 0.45, ZA + v), M['ouro'], seg=6, rings=4)
    S.box((0.14, 0.12, Wv), (x - 1.05, yv + 1.0, ZA), M['madeira'])
    for v in (-Wv / 2, Wv / 2): S.box((1.05, 1.0, 0.12), (x - 0.5, yv + 0.55, ZA + v), M['madeira'])
    S.box((0.16, 0.6, 9.0), (x - 0.06, QD + 0.4, ZA), M['vermelho'])
    S.sphere(0.75, (x - 0.12, QD + 0.45, ZA), M['ouro'], seg=12, rings=8, sc=(0.25, 0.8, 1.2))
    for s in (1, -1):
        u = -33.0; v = P.hw(u)
        cx, cz = XC + u, ZA + s * (v + 0.45)
        S.box((3.4, 2.6, 0.9), (cx, DK + 1.7, cz), M['ocre'])
        for du in (-0.9, 0.9):
            S.poly([(cx + du - 0.4, DK + 1.0, cz + s * 0.46), (cx + du + 0.4, DK + 1.0, cz + s * 0.46), (cx + du + 0.4, DK + 2.3, cz + s * 0.46), (cx + du - 0.4, DK + 2.3, cz + s * 0.46)],
                   M['janela'], uv=[(0, 1), (1, 1), (1, 0), (0, 0)], hint=(0, 0, s))
        S.box((3.6, 0.2, 1.05), (cx, DK + 0.35, cz), M['ouro']); S.box((3.6, 0.2, 1.05), (cx, DK + 3.05, cz), M['ouro'])
        S.sphere(1.3, (cx, DK + 3.1, cz - s * 0.1), M['vermelho'], seg=12, rings=6, sc=(1.25, 0.6, 0.7))
        S.cyl(0.4, 0.05, 1.2, (cx, DK - 0.2, cz), M['ouro'], seg=8, rx=math.pi)
    for v, k in ((-3.2, 0.85), (0.0, 1.05), (3.2, 0.85)): lanterna_grande(S, (XC + u0 + 0.05, borda(u0) + 0.05, ZA + v), k)
    S.cyl(0.09, 0.07, 5.6, (XC + u0 - 0.45, QD + 3.4, ZA), M['madeira'], seg=8)
    S.sphere(0.13, (XC + u0 - 0.45, QD + 6.25, ZA), M['ouro'], seg=8, rings=5)
    bandeira(Tm, (XC + u0 - 0.38, QD + 6.0, ZA), 3.8, 2.5, sentido=1)
def ancoras(S):
    for s in (1, -1):
        u = 29.0; x = XC + u; v = P.hw(u) + 0.55; z = ZA + s * v
        S.box((1.6, 0.35, 0.35), (x, FC + 0.2, ZA + s * (P.hw(u) + 0.3)), M['madeira'])
        y = FC - 0.4
        S.cyl(0.1, 0.1, 3.6, (x + 0.6, y - 1.8, z), M['ferro'], seg=6)
        S.box((0.15, 0.15, 2.4), (x + 0.6, y - 0.15, z), M['madeira'])
        for d_ in (-1, 1):
            S.corda((x + 0.6, y - 3.5, z), (x + 0.6 + d_ * 1.0, y - 2.6, z), 0.1, M['ferro'])
            S.cyl(0.2, 0.02, 0.45, (x + 0.6 + d_ * 1.1, y - 2.4, z), M['ferro'], seg=4)
        S.torus(0.24, 0.045, (x + 0.6, y + 0.1, z), M['ferro'], rx=math.pi / 2, seg=10, tseg=4)
        S.corda((x + 0.6, y + 0.3, z), (x, FC + 0.3, z - s * 0.2), 0.05)
def cordas_amurada(S):
    """cavilhas e voltas de cabo nas amuradas, perto das enxárcias"""
    for (u0, u1, y) in ((-1.5, 6.5, DK), (21.0, 27.0, FC), (-31.0, -26.5, QD)):
        for s in (1, -1):
            u = u0
            while u < u1:
                v = P.meiaA(u) - 0.05
                S.cyl(0.035, 0.05, 0.5, (XC + u, y + 1.0, ZA + s * v), M['madeira'], seg=5)
                S.torus(0.16, 0.04, (XC + u, y + 0.7, ZA + s * v), M['corda'], seg=8, tseg=4, rx=math.pi / 2)
                u += 0.55

# ================================================================ MÓVEIS
def mobiliar(S, col):
    pend = []; nred = 0
    for f in P.moveis():
        t, n = f['t'], f['n']; L = LF(f); p = L(0, 0, 0)
        teto = P.teto_de(n, f['u'])
        if t == 'canhao': canhao(S, L)
        elif t == 'mastro': malagueta(S, p[0], p[2], p[1], f['malagueta'])
        elif t == 'mastro_baixo': mastro_baixo(S, L, teto, f['r'])
        elif t == 'escotilha': escotilha(S, L, f['w'], f['d'], escada=False, grade=f.get('grade', False))
        elif t == 'cabrestante': cabrestante(S, L)
        elif t == 'escaler': escaler(S, L)
        elif t == 'timao': timao(S, L)
        elif t == 'bitacula': bitacula(S, L)
        elif t == 'claraboia': claraboia(S, L)
        elif t == 'sino': sino(S, L)
        elif t == 'chamine': chamine(S, L)
        elif t == 'molinete': molinete(S, L)
        elif t == 'barril': barril(S, p, f.get('r', 0.48), f.get('h', 1.15))
        elif t == 'barril_polvora': barril_polvora(S, p, f.get('empilhado', False))
        elif t == 'caixote': caixote(S, p, f.get('s', 1.0), math.radians(f['a']), f.get('empilhado', False))
        elif t == 'saco': saco(S, p, math.radians(f['a']))
        elif t == 'bau': bau(S, L, f.get('rico', False), f.get('tesouro', False))
        elif t == 'rolo_corda': rolo_corda(S, p, f.get('s', 1.0))
        elif t == 'balas': balas(S, p)
        elif t == 'banco_amurada': banco_amurada(S, L)
        elif t == 'tapete': tapete(S, L, f['w'], f['d'], f.get('tex', 't_vermelho'))
        elif t == 'escrivaninha': escrivaninha(S, L)
        elif t == 'cadeira_capitao': cadeira_capitao(S, L)
        elif t == 'cadeira': cadeira(S, L)
        elif t == 'mesa_cartas': mesa_cartas(S, L)
        elif t == 'banco_janelas': banco_janelas(S, L, f['larg'])
        elif t == 'cama_capitao': cama_capitao(S, L)
        elif t == 'estante': estante(S, L, f.get('w', 3.2))
        elif t == 'armario': armario(S, L)
        elif t == 'globo': globo(S, L)
        elif t == 'armas': armas(S, L)
        elif t == 'garrafeira': garrafeira(S, L)
        elif t == 'lavatorio': lavatorio(S, L)
        elif t == 'quadro': quadro(S, L, f['tex'], f['w'], f['hq'], f['y'])
        elif t == 'lustre': pend.append(lustre_obj(col, p[0], p[1] + teto, p[2], 'PENDULO_lustre'))
        elif t == 'beliche_oficial': beliche_oficial(S, L, f.get('cor', 'imediato'))
        elif t == 'mesinha': mesinha(S, L)
        elif t == 'prateleira_frascos': prateleira_frascos(S, L)
        elif t == 'rolos_mapas': rolos_mapas(S, L)
        elif t == 'mesa_rancho': mesa_rancho(S, L, teto)
        elif t == 'rede':
            nred += 1; pend.append(rede_obj(col, p[0], p[2], p[1] + teto, f'PENDULO_rede{nred}', deitado=(nred % 3 == 1)))
        elif t == 'baldes': baldes(S, p)
        elif t == 'fogao': fogao(S, L, teto)
        elif t == 'mesa_cozinha': mesa_cozinha(S, L)
        elif t == 'prateleira_pratos': prateleira_pratos(S, L)
        elif t == 'pendurados': pendurados(S, L, teto)
        elif t == 'prateleira_cartuchos': prateleira_cartuchos(S, L)
        elif t == 'grades': grades(S, L, f['comp'], teto)
        elif t == 'palha': palha(S, L)
        elif t == 'algemas': algemas(S, L)
        elif t == 'balde': balde(S, p)
        elif t == 'presuntos': presuntos(S, L, teto)
        elif t == 'rede_pesca': rede_pesca(S, L)
        elif t == 'velas_dobradas': velas_dobradas(S, L)
        elif t == 'bomba': bomba(S, L, teto)
        elif t == 'beliche': beliche(S, L, teto)
        elif t == 'lanterna_parede': lanterna_parede(S, L)
        else: print('tipo sem modelo:', t)
    return pend

# ================================================================ MONTAGEM
def main():
    global COL
    for o in list(bpy.data.objects):
        if o.name.startswith(('A_', 'B_', 'C_', 'ESTATICO', 'TELHADO_', 'PENDULO_')): bpy.data.objects.remove(o, do_unlink=True)
    COL = collection()
    for me in list(bpy.data.meshes):
        if me.users == 0: bpy.data.meshes.remove(me)
    S, TA = B('ESTATICO'), B('TELHADO_mastreacao')
    casco(S); estrutura_conveses(S); escadas_e_vaos(S); frentes(S); cabines(S); portinholas_int(S)
    for d in MASTROS:
        mastro(S, TA, d)
        if d['nome'] != 'grande': pass
    estais(TA); gurupes(S, TA); popa(S, TA); ancoras(S); cordas_amurada(S)
    pend = mobiliar(S, COL)
    info = {}
    for b_, ex in [(S, {'nivel': 'A'}), (TA, {'telhado': 1, 'nivel': 'A'})]:
        o = b_.done(COL, ex); info[o.name] = b_.tris
    for o in COL.objects:
        if o.name.startswith('PENDULO_'): o['nivel'] = 'A'
    info['pendulos'] = len(pend)
    print('triângulos:', info, 'total ~', sum(v for k, v in info.items() if k != 'pendulos'))
    os.makedirs(PASTA, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in COL.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_materials='EXPORT',
                              export_image_format='NONE', export_apply=True, export_yup=True)
    print('GLB: %.1f MB' % (os.path.getsize(OUT) / 1e6))
    try: bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    except Exception as e: print('blend não salvo:', e)
    return dict(tris=info, glb=OUT)

if __name__ == '__main__':
    print(main())
