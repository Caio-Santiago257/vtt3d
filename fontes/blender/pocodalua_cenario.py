"""Poço da Lua: modela o santuário, a Árvore-Mãe e a floresta no Blender a partir da planta (fontes/mapas/pocodalua_plano.json).

Rodar aqui:            python3 fontes/blender/pocodalua_cenario.py
No Blender do Caio:    abra este arquivo no editor de texto do Blender e rode; ou defina POCO_PLANO e POCO_SAIDA
                       (variáveis de ambiente) com a planta e a pasta onde salvar poco.glb, vida e poco.blend.

Unidades do jogo: 1 unidade = 0,75 m; a praça do santuário fica em y = 0.
Objetos no GLB (poucos objetos, um material por textura: poucas chamadas de desenho):
  poco_estatico        pedra, madeira, troncos, raízes, mato, cogumelos, ruínas
  TELHADO_copas        copas, galhos altos, cipós e o raio de luar (o jogo esconde na visão de cima)
  GIRA_circulo         círculo de runas no chão (gira devagar)
  GIRA_circulo_tab     anel de runas no tablado (gira ao contrário)
  GIRA_agua            a água do poço (espiral que gira) e GIRA_brilho (brilho por cima, ao contrário)
  BALANCA_cristal_*    cristais flutuando sobre os altares (sobem e descem e giram)
Materiais: os "extras" dizem ao jogo qual textura e efeito usar (tex, normal, glow/brilho, recorte/vento, aditivo, cor...)
"""
import array, base64, json, math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix

if '__file__' in globals() and os.path.exists(__file__):
    ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
else:
    _t = getattr(bpy.context.space_data, 'text', None) if bpy.context.space_data else None
    ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.path.abspath(_t.filepath)), '..', '..')) if _t and _t.filepath else os.getcwd()
PLANO = os.environ.get('POCO_PLANO') or os.path.join(ROOT, 'fontes', 'mapas', 'pocodalua_plano.json')
PASTA = os.environ.get('POCO_SAIDA') or os.path.join(ROOT, 'public', 'assets', 'maps', 'poco')
BLEND = os.path.join(os.environ['POCO_SAIDA'], 'poco.blend') if os.environ.get('POCO_SAIDA') else os.path.join(ROOT, 'fontes', 'blender', 'poco.blend')
OUT = os.path.join(PASTA, 'poco.glb')
PL = json.load(open(PLANO, encoding='utf-8'))
C = PL['c']; RND = random.Random(11)

# ---------------------------------------------------------------- relevo (para assentar as peças no chão)
_H = array.array('h'); _H.frombytes(base64.b64decode(PL['relevo'])); _n = PL['n']; _x0 = PL['x0']; _res = PL['res']
def ground(x, z):
    fx = min(_n - 1.001, max(0, (x - _x0) / _res)); fz = min(_n - 1.001, max(0, (z - _x0) / _res))
    i, j = int(fx), int(fz); tx, tz = fx - i, fz - j; k = j * _n + i
    h = lambda q: _H[q] / 100
    return (h(k) * (1 - tx) + h(k + 1) * tx) * (1 - tz) + (h(k + _n) * (1 - tx) + h(k + _n + 1) * tx) * tz

# ---------------------------------------------------------------- materiais
MATS = {}
def mat(name, color=(1, 1, 1), **ex):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.get('poco_' + name) or bpy.data.materials.new('poco_' + name)
    for k in list(m.keys()): del m[k]
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if b:
        b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = 0.8
        if ex.get('glow') or ex.get('aditivo'):
            b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = ex.get('brilho', 2)
    m.diffuse_color = (*color, 1)
    for k, v in ex.items(): m[k] = v
    MATS[name] = m; return m
def T(tex, normal=None, **kw):
    d = dict(tex=tex, **kw)
    if normal: d['normal'] = normal
    return d
M = dict(
    pedra=mat('pedra', (0.55, 0.58, 0.6), **T('pedra', 'pedra_n')),
    pedra_escura=mat('pedra_escura', **T('pedra', 'pedra_n', cor=[0.55, 0.58, 0.62])),
    lajes=mat('lajes', **T('lajes')),
    laca=mat('laca', (0.55, 0.12, 0.08), **T('laca', rim=0.2, spec=0.25)),
    madeira=mat('madeira', (0.2, 0.15, 0.1), **T('madeira')),
    corda=mat('corda', **T('corda')),
    papel=mat('papel', (0.78, 0.76, 0.7), dupla=1),
    casca=mat('casca', **T('casca')),
    casca_mae=mat('casca_mae', **T('casca_antiga')),
    copa_azul=mat('copa_azul', **T('copa_azul', recorte=1, vento=0.07)),
    copa_escura=mat('copa_escura', **T('copa_escura', recorte=1, vento=0.07)),
    copa_roxa=mat('copa_roxa', **T('copa_roxa', recorte=1, vento=0.08)),
    galhos=mat('galhos', **T('galhos', recorte=1, vento=0.04)),
    cipo=mat('cipo', **T('cipo', recorte=1, vento=0.14)),
    samambaia=mat('samambaia', **T('samambaia', recorte=1, vento=0.05)),
    capim=mat('capim', **T('capim', recorte=1, vento=0.12)),
    agua=mat('agua', (0.6, 0.9, 1.0), glow=1, brilho=1.7, tex='agua_lua'),
    agua_brilho=mat('agua_brilho', (0.8, 0.95, 1.0), aditivo=1, brilho=1.8, tex='agua_brilho'),
    circulo=mat('circulo', (0.7, 0.95, 1.0), aditivo=1, brilho=1.7, tex='circulo'),
    runa=mat('runa', (0.7, 0.95, 1.0), aditivo=1, brilho=1.8, tex='runa_pedra'),
    feixe=mat('feixe', (0.55, 0.8, 1.0), aditivo=1, brilho=1.25, tex='feixe'),
    lua=mat('lua', (0.75, 0.95, 1.0), glow=1, brilho=1.9),
    cogu_azul=mat('cogu_azul', (0.35, 0.85, 1.0), glow=1, brilho=1.7),
    cogu_roxo=mat('cogu_roxo', (0.78, 0.36, 1.0), glow=1, brilho=1.7),
    haste=mat('haste', (0.78, 0.76, 0.7)),
    cristal=mat('cristal', (0.55, 0.92, 1.0), glow=1, brilho=1.9),
    fruto=mat('fruto', (0.82, 0.42, 1.0), glow=1, brilho=2.0),
    chama=mat('chama', (1.0, 0.72, 0.35), glow=1, brilho=2.2),
    cera=mat('cera', (0.93, 0.9, 0.8)),
    almofada_azul=mat('almofada_azul', (0.16, 0.22, 0.42)),
    almofada_roxa=mat('almofada_roxa', (0.32, 0.16, 0.4)),
    bronze=mat('bronze', (0.55, 0.42, 0.24), spec=0.8, rim=0.3),
    flor=mat('flor', (0.85, 0.95, 1.0), glow=1, brilho=1.5),
    terra=mat('terra', (0.16, 0.12, 0.1)),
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
        faces = list({f for v in verts for f in v.link_faces}); idx = self.mi(m)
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
    def sphere(self, r, loc, m, seg=10, rings=6, sc=(1, 1, 1), uvs=2.0, rx=0, ry=0, rz=0, jitter=0.0, seed=0):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r); vs = res['verts']
        if jitter:
            rr = random.Random(seed)
            for v in vs: v.co *= 1 + (rr.random() - 0.5) * jitter
        self.xform(vs, Matrix.Translation(loc) @ rot(rx, ry, rz) @ Matrix.Diagonal((*sc, 1)))
        return self.fin(vs, m, uvs)
    def ico(self, r, loc, m, sc=(1, 1, 1), ry=0, jitter=0.25, seed=0, sub=1, uvs=2.0):
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r); vs = res['verts']
        rr = random.Random(seed)
        for v in vs: v.co *= 1 + (rr.random() - 0.5) * jitter
        self.xform(vs, Matrix.Translation(loc) @ rot(0, ry, 0) @ Matrix.Diagonal((*sc, 1)))
        return self.fin(vs, m, uvs)
    def poly(self, pts, m, uv=None):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs); f.material_index = self.mi(m)
        if uv:
            for l, q in zip(f.loops, uv): l[self.uv].uv = q
        else: self.fin(vs, m)
        return f
    def tubo(self, pts, radii, m, seg=7, uvs=1.2, rugas=0.0, seed=0, fecha=True, torce=0.0):
        """tubo ao longo de uma linha (troncos, galhos, raízes, cordas): anéis perpendiculares, UV em volta e ao longo"""
        P = [Vector(p) for p in pts]; rr = random.Random(seed); idx = self.mi(m)
        rings = []; acc = 0.0; vs_ = []; u = None
        rep = max(1, round(2 * math.pi * max(radii) / uvs))
        for k, p in enumerate(P):
            t = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
            if u is None:   # primeiro anel: qualquer perpendicular; depois, transporte paralelo (os anéis não torcem sozinhos)
                a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                u = t.cross(a).normalized()
            else:
                u = (u - t * u.dot(t)); u = u.normalized() if u.length > 1e-6 else t.orthogonal().normalized()
            w = t.cross(u).normalized()
            if k: acc += (P[k] - P[k - 1]).length
            ring = []
            for j in range(seg):
                th = 2 * math.pi * j / seg + torce * k
                r = radii[k] * (1 + rugas * (math.sin(th * 3 + k * 1.7 + seed) * 0.5 + (rr.random() - 0.5) * 0.6))
                v = self.bm.verts.new(p + (u * math.cos(th) + w * math.sin(th)) * r); ring.append((v, j / seg, acc)); vs_.append(v)
            rings.append(ring)
        for k in range(len(rings) - 1):
            for j in range(seg):
                a, b = rings[k][j], rings[k][(j + 1) % seg]; c, d = rings[k + 1][(j + 1) % seg], rings[k + 1][j]
                f = self.bm.faces.new((a[0], b[0], c[0], d[0])); f.material_index = idx
                ub = b[1] if j + 1 < seg else 1.0
                for l, (uu, vv) in zip(f.loops, [(a[1], a[2]), (ub, b[2]), (ub, c[2]), (d[1], d[2])]): l[self.uv].uv = (uu * rep, -vv / uvs)
        if fecha and radii[-1] > 0.02:
            f = self.bm.faces.new([q[0] for q in rings[-1]]); f.material_index = idx
            for l in f.loops: l[self.uv].uv = (l.vert.co.x / uvs, l.vert.co.z / uvs)
        return vs_
    def card(self, c, w, h, ry, m, uv=(0, 0, 1, 1), tilt=0.0):
        """cartão vertical com a base em c (folhagem); tilt inclina para trás"""
        x, y, z = c; dx, dz = math.cos(ry) * w / 2, -math.sin(ry) * w / 2
        nx, nz = math.sin(ry) * h * tilt, math.cos(ry) * h * tilt
        u0, v0, u1, v1 = uv
        self.poly([(x - dx, y, z - dz), (x + dx, y, z + dz), (x + dx + nx, y + h, z + dz + nz), (x - dx + nx, y + h, z - dz + nz)], m, uv=[(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
    def flat(self, c, r, m, y=None, ry=0.0, uv=(0, 0, 1, 1)):
        """quadrado deitado (círculos de runas, copas vistas de baixo)"""
        x, yy, z = c; ca, sa = math.cos(ry), math.sin(ry)
        pts = [(-r, -r), (r, -r), (r, r), (-r, r)]
        u0, v0, u1, v1 = uv
        self.poly([(x + px * ca - pz * sa, yy, z + px * sa + pz * ca) for px, pz in pts], m, uv=[(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
    def done(self, col, extras=None, loc=None, ry=0):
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
    c = bpy.data.collections.get('COL_PocoDaLua')
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    c = bpy.data.collections.new('COL_PocoDaLua'); bpy.context.scene.collection.children.link(c); return c
def polar(r, a, c=None):
    c = c or C; return (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))
def lerp(a, b, t): return a + (b - a) * t

# ================================================================ SANTUÁRIO
def poco(S, W, E):
    x, z = C; ht = PL['h_tab']; ri, ro = PL['r_poco']; rt0, rt1 = PL['r_tab']
    # tablado: dois degraus de pedra (o de baixo afunda no chão)
    S.cyl(rt1, rt1, 0.5, (x, -0.32, z), M['pedra'], seg=40, uvs=3)
    S.cyl(rt1 - 0.02, rt0 + 0.25, 0.04, (x, -0.06, z), M['pedra'], seg=40, uvs=3)
    S.cyl(rt0, rt0, 0.42, (x, ht - 0.21, z), M['pedra'], seg=40, uvs=3)
    S.cyl(rt0 - 0.05, rt0 - 0.05, 0.02, (x, ht + 0.005, z), M['lajes'], seg=40, uvs=7.5, caps=True)
    # borda do poço: blocos de pedra em anel, com uma laje de cobertura e as runas que brilham por fora
    nb = 18; yb = ht; hb = 0.95
    for k in range(nb):
        a = 360 * k / nb; rm = (ri + ro) / 2
        bx, bz = polar(rm, a); w = 2 * math.pi * rm / nb * 1.02
        S.box((w, hb, ro - ri), (bx, yb + hb / 2, bz), M['pedra'], ry=-math.radians(a + 90), uvs=1.6)
    # laje de cobertura: anel de pedras um pouco mais largas, desencontradas dos blocos
    for k in range(nb):
        a = 360 * (k + 0.5) / nb; rm = (ri + ro) / 2
        bx, bz = polar(rm, a); w = 2 * math.pi * (ro + 0.1) / nb * 1.04
        S.box((w, 0.18, ro - ri + 0.3), (bx, yb + hb + 0.09, bz), M['pedra_escura'], ry=-math.radians(a + 90), uvs=1.6)
    for k in range(8):
        a = 360 * k / 8 + 11.25; rr = ro + 0.02
        cx, cz = polar(rr, a); ang = math.radians(a)
        tx, tz = -math.sin(ang), math.cos(ang)
        w = 0.62; yc = yb + hb * 0.5; hh = 0.62
        S.poly([(cx - tx * w / 2, yc - hh / 2, cz - tz * w / 2), (cx + tx * w / 2, yc - hh / 2, cz + tz * w / 2),
                (cx + tx * w / 2, yc + hh / 2, cz + tz * w / 2), (cx - tx * w / 2, yc + hh / 2, cz - tz * w / 2)], M['runa'], uv=[(1, 1), (0, 1), (0, 0), (1, 0)])
    # quatro postes com crescentes de luz sobre a borda
    for k in range(4):
        a = 45 + 90 * k; px, pz = polar((ri + ro) / 2, a)
        S.cyl(0.11, 0.13, 1.1, (px, yb + hb + 0.71, pz), M['pedra_escura'], seg=6)
        crescente(S, (px, yb + hb + 1.55, pz), 0.32, -math.radians(a) + math.pi / 2, M['lua'])
    # interior escuro do poço
    S.cyl(ri - 0.02, ri - 0.02, 0.9, (x, yb + 0.45, z), M['pedra_escura'], seg=24, caps=False, uvs=2)
    # água: disco que gira e o brilho por cima (ao contrário)
    A = B('GIRA_agua'); A.cyl(ri, ri, 0.02, (0, 0, 0), M['agua'], seg=28, caps=True)
    for f in A.bm.faces:   # UV radial: o disco mostra a espiral inteira
        for l in f.loops: l[A.uv].uv = (0.5 + l.vert.co.x / (2 * ri), 0.5 + l.vert.co.y / (2 * ri))
    A.done(COL, {'gira_eixo': 'y', 'gira_vel': 0.35}, loc=(x, yb + 0.78, z))
    Br = B('GIRA_brilho'); Br.flat((0, 0, 0), ri * 0.98, M['agua_brilho'])
    Br.done(COL, {'gira_eixo': 'y', 'gira_vel': -0.6}, loc=(x, yb + 0.81, z))
    # raio de luar subindo do poço (some na visão de cima)
    nseg = 18; h0 = yb + 0.8; h1 = 30.0; r0, r1 = ri * 0.9, ri * 1.45
    for k in range(nseg):
        a0 = 2 * math.pi * k / nseg; a1 = 2 * math.pi * (k + 1) / nseg
        p = lambda a, r, y: (x + math.cos(a) * r, y, z + math.sin(a) * r)
        W.poly([p(a0, r0, h0), p(a1, r0, h0), p(a1, r1, h1), p(a0, r1, h1)], M['feixe'], uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    # círculos de runas: um grande no chão da praça e um anel no tablado
    Cg = B('GIRA_circulo'); Cg.flat((0, 0, 0), 7.6, M['circulo'])
    Cg.done(COL, {'gira_eixo': 'y', 'gira_vel': 0.06}, loc=(x, 0.035, z))
    Ct = B('GIRA_circulo_tab'); Ct.flat((0, 0, 0), rt0 - 0.1, M['circulo'], uv=(0.0, 0.0, 1.0, 1.0))
    Ct.done(COL, {'gira_eixo': 'y', 'gira_vel': -0.14}, loc=(x, ht + 0.03, z), ry=0.4)

def crescente(S, c, r, ry, m, esp=0.06):
    """lua crescente (placa recortada): dois arcos"""
    x, y, z = c; ca, sa = math.cos(ry), math.sin(ry)
    pts_o = [(math.cos(t) * r, math.sin(t) * r) for t in [math.radians(40 + 280 * k / 14) for k in range(15)]]
    pts_i = [(math.cos(t) * r * 0.78 + r * 0.32, math.sin(t) * r * 0.78) for t in [math.radians(320 - 280 * k / 14) for k in range(15)]]
    loop = pts_o + pts_i
    for s in (-1, 1):
        q = loop if s > 0 else loop[::-1]
        S.poly([(x + px * ca + s * esp / 2 * sa, y + py, z - px * sa + s * esp / 2 * ca) for px, py in q], m)

def arco(S, it):
    """arco de madeira laqueada (portal do santuário): pilares, travessa, viga de cima com as pontas curvadas e a placa da lua"""
    x, z = it['x'], it['z']; a = math.radians(it['a'] + 90); tx, tz = math.cos(a), math.sin(a)
    ry = -a; g = ground(x, z)
    for k in (-1, 1):
        px, pz = x + tx * 2.1 * k, z + tz * 2.1 * k; gp = ground(px, pz)
        S.box((0.85, 0.5, 0.85), (px, gp + 0.1, pz), M['pedra_escura'], ry=ry, uvs=1.5)
        S.cyl(0.26, 0.22, 4.6, (px, gp + 2.6, pz), M['laca'], seg=10, uvs=1.2)
        S.cyl(0.3, 0.3, 0.22, (px, gp + 0.42, pz), M['madeira'], seg=10)
    y0 = g + 3.55
    S.box((5.4, 0.3, 0.24), (x, y0, z), M['laca'], ry=ry, uvs=1.5)                          # travessa (nuki)
    S.box((6.0, 0.32, 0.46), (x, g + 4.62, z), M['laca'], ry=ry, uvs=1.5)                    # viga de cima
    # cobertura escura com as pontas viradas para cima (kasagi)
    n = 9
    for k in range(n):
        t0 = -1 + 2 * k / n; t1 = -1 + 2 * (k + 1) / n
        tm = (t0 + t1) / 2; L = 7.2 / n * 1.04
        yy = g + 4.92 + (abs(tm) ** 2.4) * 0.42
        ang = math.atan(2.4 * abs(tm) ** 1.4 * 0.42 / 3.6) * (1 if tm > 0 else -1)
        S.box((L, 0.26, 0.62), (x + tx * tm * 3.6, yy, z + tz * tm * 3.6), M['madeira'], ry=ry, rz=ang, uvs=1.5)
    # placa central com o crescente
    S.box((0.36, 0.7, 0.2), (x, g + 4.1, z), M['laca'], ry=ry)
    S.box((0.62, 0.82, 0.12), (x, g + 4.08, z), M['madeira'], ry=ry)
    crescente(S, (x, g + 4.1, z), 0.26, ry + math.pi / 2, M['lua'], esp=0.16)
    # papéis pendurados na travessa (shide)
    for k in (-1.8, -0.6, 0.6, 1.8):
        px, pz = x + tx * k, z + tz * k
        zig(S, (px, y0 - 0.15, pz), ry)

def zig(S, c, ry, n=4, w=0.1, h=0.11):
    """tira de papel em zigue-zague"""
    x, y, z = c; ca, sa = math.cos(ry), math.sin(ry)
    for k in range(n):
        off = (w * 0.5 if k % 2 else -w * 0.5)
        p = lambda dx, dy: (x + (dx + off) * ca, y - dy, z - (dx + off) * sa)
        S.poly([p(-w / 2, k * h), p(w / 2, k * h), p(w / 2, (k + 1) * h), p(-w / 2, (k + 1) * h)], M['papel'], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

def menir(S, it):
    x, z = it['x'], it['z']; g = ground(x, z); h = it['alt']; rr = random.Random(it['seed'])
    a = math.radians(it['a']); fx, fz = -math.cos(a), -math.sin(a)        # frente: virada para o poço
    lean = (rr.random() - 0.5) * 0.12
    pts = [(x, g - 0.4, z), (x + lean * 0.4, g + h * 0.5, z), (x + lean, g + h, z)]
    S.tubo(pts, [0.62, 0.55, 0.32], M['pedra'], seg=6, uvs=1.6, rugas=0.12, seed=it['seed'], torce=0.2)
    S.ico(0.55, (x - fx * 0.5, g + 0.1, z - fz * 0.5), M['pedra'], sc=(1.2, 0.5, 1.0), seed=it['seed'] + 3)
    # entalhe brilhante na face voltada para o poço
    yc = g + h * 0.52; w = 0.7; hh = 1.2
    px, pz = x + fx * 0.6, z + fz * 0.6; tx, tz = -fz, fx
    S.poly([(px - tx * w / 2, yc - hh / 2, pz - tz * w / 2), (px + tx * w / 2, yc - hh / 2, pz + tz * w / 2),
            (px + tx * w / 2, yc + hh / 2, pz + tz * w / 2), (px - tx * w / 2, yc + hh / 2, pz - tz * w / 2)], M['runa'], uv=[(0, 1), (1, 1), (1, 0), (0, 0)])

def cordas(S):
    """cordas sagradas entre os menires (nos vãos diagonais, longe dos arcos) com papéis pendurados"""
    men = [s for s in PL['santuario'] if s['t'] == 'menir']
    for k in range(0, 8, 2):
        a, b = men[k], men[(k + 1) % 8]
        ya = ground(a['x'], a['z']) + a['alt'] * 0.82; yb = ground(b['x'], b['z']) + b['alt'] * 0.82
        pts = []
        for i in range(13):
            t = i / 12; sag = math.sin(t * math.pi) * 0.75
            pts.append((lerp(a['x'], b['x'], t), lerp(ya, yb, t) - sag, lerp(a['z'], b['z'], t)))
        S.tubo(pts, [0.075] * 13, M['corda'], seg=5, uvs=0.6, fecha=False, torce=0.9)
        ry = -math.atan2(b['z'] - a['z'], b['x'] - a['x'])
        for i in (3, 6, 9):
            zig(S, pts[i], ry, n=3)

def altar(S, it):
    x, z = it['x'], it['z']; g = ground(x, z); a = math.radians(it['a']); ry = -a + math.pi / 2
    S.box((1.7, 0.75, 0.95), (x, g + 0.37, z), M['pedra_escura'], ry=ry, uvs=1.5)
    S.box((1.95, 0.14, 1.15), (x, g + 0.81, z), M['pedra'], ry=ry, uvs=1.5)
    ca, sa = math.cos(ry), math.sin(ry)
    loc = lambda dx, dy, dz: (x + dx * ca + dz * sa, g + dy, z - dx * sa + dz * ca)
    # velas, tigela de oferendas e um cacho de cristais
    for (dx, dz, h) in ((-0.7, 0.25, 0.32), (-0.55, -0.2, 0.22), (0.72, 0.2, 0.26)):
        S.cyl(0.06, 0.06, h, loc(dx, 0.88 + h / 2, dz), M['cera'], seg=6)
        S.sphere(0.05, loc(dx, 0.92 + h, dz), M['chama'], seg=5, rings=3, sc=(1, 1.8, 1))
    S.cyl(0.26, 0.16, 0.12, loc(0, 0.94, 0.1), M['bronze'], seg=10)
    for k in range(5): S.sphere(0.06, loc(-0.1 + k * 0.05, 1.0, 0.1 + (k % 2) * 0.06), M['flor'], seg=5, rings=3)
    for k, (dx, dz, h, t) in enumerate(((0.3, -0.25, 0.42, 0.0), (0.42, -0.18, 0.28, 0.4), (0.2, -0.15, 0.3, -0.4))):
        S.cyl(0.07, 0.0, h, loc(dx, 0.88 + h / 2, dz), M['cristal'], seg=5, rz=t)
    # cristal flutuando sobre o altar
    Cr = B('BALANCA_cristal_%d' % int(it['a']))
    Cr.cyl(0.0, 0.2, 0.42, (0, 0.21, 0), M['cristal'], seg=6); Cr.cyl(0.2, 0.0, 0.26, (0, -0.13, 0), M['cristal'], seg=6)
    Cr.done(COL, {'balanca': 0.12, 'gira_eixo': 'y', 'gira_vel': 0.5}, loc=(x, g + 2.0, z))

def almofada(S, it):
    x, z = it['x'], it['z']; g = ground(x, z)
    m = M['almofada_azul'] if int(it['x'] * 10) % 2 else M['almofada_roxa']
    S.sphere(0.42, (x, g + 0.1, z), m, seg=10, rings=5, sc=(1, 0.28, 1))
    for k in range(4):
        a = math.radians(45 + 90 * k); S.sphere(0.06, (x + math.cos(a) * 0.36, g + 0.1, z + math.sin(a) * 0.36), M['bronze'], seg=4, rings=2)

def vaso(S, it):
    x, z = it['x'], it['z']; g = ground(x, z)
    S.cyl(0.18, 0.3, 0.45, (x, g + 0.225, z), M['bronze'], seg=10); S.cyl(0.3, 0.22, 0.2, (x, g + 0.55, z), M['bronze'], seg=10)
    rr = random.Random(int(it['x'] * 100))
    for k in range(7):
        a = rr.random() * 6.28; d = rr.random() * 0.22
        p = (x + math.cos(a) * d, g + 0.75 + rr.random() * 0.25, z + math.sin(a) * d)
        S.cyl(0.012, 0.012, p[1] - g - 0.55, (p[0], (p[1] + g + 0.55) / 2, p[2]), M['haste'], seg=3, caps=False)
        S.sphere(0.07, p, M['flor'], seg=5, rings=3, sc=(1, 0.6, 1))

def ruina(S, it):
    x, z = it['x'], it['z']; g = ground(x, z); rr = random.Random(int(x * 77 + z))
    if it['t'] == 'coluna':
        h = 1.6 + rr.random() * 1.8
        S.box((1.1, 0.35, 1.1), (x, g + 0.1, z), M['pedra'], ry=math.radians(it['ry']))
        S.cyl(0.42, 0.38, h, (x, g + 0.25 + h / 2, z), M['pedra'], seg=10, uvs=1.5)
        S.cyl(0.38, 0.3, 0.2, (x + 0.05, g + 0.3 + h, z), M['pedra'], seg=10, rz=0.25)
        S.ico(0.3, (x + 0.7, g + 0.1, z + 0.3), M['pedra'], seed=int(x))
    elif it['t'] == 'coluna_caida':
        a = math.radians(it['ry'])
        for k in range(3):
            d = k * 1.25; px, pz = x + math.cos(a) * d, z + math.sin(a) * d
            S.cyl(0.4, 0.4, 1.15, (px, ground(px, pz) + 0.3, pz), M['pedra'], seg=10, ry=-a + math.pi / 2, rx=math.pi / 2 + (rr.random() - 0.5) * 0.2, uvs=1.5)
    else:
        for k in range(6):
            a = rr.random() * 6.28; d = rr.random() * 1.4
            px, pz = x + math.cos(a) * d, z + math.sin(a) * d
            S.ico(0.25 + rr.random() * 0.3, (px, ground(px, pz) + 0.05, pz), M['pedra'], sc=(1, 0.6, 1), seed=k + int(x))

def pedras_trilha(S):
    """lajes soltas nas trilhas, perto do santuário"""
    rr = random.Random(5)
    for ti, frac in ((0, 0.45), (1, 0.35), (2, 0.25)):
        tr = PL['trilhas'][ti]; n = int(len(tr) * frac)
        for k in range(1, n, 2):
            x, z = tr[k]; nx, nz = tr[k + 1]; a = math.atan2(nz - z, nx - x)
            off = (rr.random() - 0.5) * 0.9
            px, pz = x - math.sin(a) * off, z + math.cos(a) * off
            if math.hypot(px - C[0], pz - C[1]) < PL['r_praca'] - 0.3: continue
            S.cyl(0.36 + rr.random() * 0.14, 0.4 + rr.random() * 0.14, 0.12, (px, ground(px, pz) + 0.0, pz), M['lajes'], seg=7, ry=rr.random() * 3, uvs=2.5)

# ================================================================ ÁRVORES
COPA = {'azul': 'copa_azul', 'escura': 'copa_escura', 'roxa': 'copa_roxa'}
def tufo(W, c, r, m, n=3, rr=None, tilt=0.12):
    """um tufo de folhas: cartões cruzados e um deitado"""
    rr = rr or RND; x, y, z = c
    for k in range(n): W.card((x, y - r * 0.85, z), r * 2.2, r * 1.9, k * math.pi / n + rr.random() * 0.5, m, tilt=(rr.random() - 0.5) * tilt)
    W.flat((x, y + r * 0.1, z), r * 0.95, m, ry=rr.random() * 3)

def arvore(S, W, a):
    rr = random.Random(a['seed']); x, z, g, h, tr = a['x'], a['z'], a['y'], a['h'], a['tr']
    tipo = a['tipo']; longe = a['lod']
    seg = 5 if longe else 7
    lean = (rr.random() - 0.5) * 0.18 * h; lz = (rr.random() - 0.5) * 0.18 * h
    nr = 3 if longe else 5
    pts = []; rad = []
    for k in range(nr):
        t = k / (nr - 1)
        pts.append((x + lean * t * t + math.sin(t * 5 + a['seed']) * 0.15, g - 0.3 + t * h * 0.78, z + lz * t * t))
        rad.append(tr * (1.45 if k == 0 else 1.0 - 0.62 * t))
    S.tubo(pts, rad, M['casca'], seg=seg, uvs=1.0, rugas=0.18, seed=a['seed'] % 97)
    top = Vector(pts[-1])
    if tipo == 'seca':
        nb = 3 if longe else 5
        for k in range(nb):
            t = 0.45 + 0.5 * k / nb; ang = rr.random() * 6.28; L = h * (0.28 + rr.random() * 0.2)
            p0 = Vector((lerp(pts[0][0], pts[-1][0], t), g + h * 0.78 * t, lerp(pts[0][2], pts[-1][2], t)))
            p1 = p0 + Vector((math.cos(ang) * L, L * (0.5 + rr.random() * 0.5), math.sin(ang) * L))
            if not longe: S.tubo([p0, (p0 + p1) / 2 + Vector((0, 0.3, 0)), p1], [tr * 0.38, tr * 0.22, 0.03], M['casca'], seg=4, uvs=1.0)
            W.card((p1.x, p1.y - L * 0.55, p1.z), L * 1.2, L * 1.2, ang + 1.2, M['galhos'])
        W.card((top.x, top.y - 0.8, top.z), h * 0.45, h * 0.45, rr.random() * 3, M['galhos'])
        return
    m = M[COPA[tipo]]
    # galhos e tufos de folhas nas pontas
    nb = 0 if longe else 3
    ends = [top + Vector((0, h * 0.12, 0))]
    for k in range(nb):
        t = 0.5 + 0.38 * k / max(1, nb); ang = rr.random() * 6.28 + k * 2.1; L = h * (0.22 + rr.random() * 0.12)
        p0 = Vector((lerp(pts[0][0], pts[-1][0], t), g - 0.3 + h * 0.78 * t, lerp(pts[0][2], pts[-1][2], t)))
        p1 = p0 + Vector((math.cos(ang) * L, L * 0.75, math.sin(ang) * L))
        S.tubo([p0, p1], [tr * 0.42, tr * 0.18], M['casca'], seg=4, uvs=1.0, fecha=False)
        ends.append(p1)
    if longe:
        for k in range(2):
            ang = rr.random() * 6.28; ends.append(top + Vector((math.cos(ang) * h * 0.18, -h * 0.12, math.sin(ang) * h * 0.18)))
    rc = h * (0.2 if longe else 0.17)
    for k, e in enumerate(ends):
        tufo(W, (e.x, e.y, e.z), rc * (1.25 if k == 0 else 1.0) * (0.85 + rr.random() * 0.3), m, n=2 if longe else 3, rr=rr)
    if tipo == 'roxa' and not longe and rr.random() < 0.5:
        for k in range(2):
            e = ends[1 + k % max(1, len(ends) - 1)] if len(ends) > 1 else ends[0]
            W.card((e.x, e.y - h * 0.38, e.z), 1.0, h * 0.34, rr.random() * 3, M['cipo'])

# ---------------------------------------------------------------- a Árvore-Mãe
def arvore_mae(S, W):
    mx, mz = PL['mae']; g = ground(mx, mz); rr = random.Random(77)
    # tronco: grosso, torcido e com sulcos fundos
    pts = []; rad = []
    for k in range(9):
        t = k / 8; y = g - 0.6 + t * 14.0
        pts.append((mx + math.sin(t * 2.6) * 0.9, y, mz + math.cos(t * 2.1) * 0.7 - t * 0.6))
        rad.append(4.4 if k == 0 else 3.0 * (1 - 0.42 * t) + (0.7 if k == 1 else 0))
    S.tubo(pts, rad, M['casca_mae'], seg=16, uvs=2.2, rugas=0.22, seed=3, torce=0.18)
    # raízes enormes que descem para o chão
    for (a, L) in PL['raizes']:
        ar = math.radians(a); rp = []; rd = []
        for k in range(6):
            t = k / 5; d = 1.6 + t * L
            px, pz = mx + math.cos(ar + math.sin(t * 3) * 0.12) * d, mz + math.sin(ar + math.sin(t * 3) * 0.12) * d
            rp.append((px, ground(px, pz) + (1.6 * (1 - t) ** 1.6) - 0.15 * t, pz)); rd.append(1.25 * (1 - t) + 0.16)
        S.tubo(rp, rd, M['casca_mae'], seg=7, uvs=1.6, rugas=0.2, seed=int(a))
    # galhos principais e secundários
    topo = Vector(pts[-1]); ends = []
    for k in range(6):
        ar = math.radians(k * 60 + rr.uniform(-15, 15)); L = rr.uniform(8.5, 11.5)
        p0 = Vector(pts[5 + k % 3]); bp = []; bd = []
        for i in range(6):
            t = i / 5
            bp.append(p0 + Vector((math.cos(ar) * L * t, (5.5 + rr.random() * 2) * math.sin(t * 1.7) + t * 1.2, math.sin(ar) * L * t))); bd.append(1.25 * (1 - t) + 0.22)
        S.tubo(bp, bd, M['casca_mae'], seg=8, uvs=1.6, rugas=0.15, seed=k)
        ends.append(bp[-1])
        for j in range(2):
            q0 = bp[2 + j * 2]; ang2 = ar + rr.uniform(-0.9, 0.9); L2 = rr.uniform(3, 5)
            q1 = q0 + Vector((math.cos(ang2) * L2, rr.uniform(1.5, 3.2), math.sin(ang2) * L2))
            W.tubo([q0, q1], [0.42, 0.1], M['casca_mae'], seg=5, uvs=1.2)
            ends.append(q1)
    ends.append(topo + Vector((0, 3.5, 0)))
    # copa: tufos grandes, roxos
    for k, e in enumerate(ends):
        r = rr.uniform(2.6, 3.6) if k % 3 else rr.uniform(3.4, 4.4)
        tufo(W, (e.x, e.y + 0.5, e.z), r, M['copa_roxa'], n=3, rr=rr)
        for j in range(2):
            o = Vector((rr.uniform(-1, 1) * r, rr.uniform(-0.6, 0.6) * r, rr.uniform(-1, 1) * r))
            tufo(W, (e.x + o.x, e.y + o.y, e.z + o.z), r * 0.7, M['copa_roxa'], n=2, rr=rr)
    # cipós pendurados (salgueiro corrompido) e frutos de luz
    for k in range(46):
        e = ends[k % len(ends)]; ang = rr.random() * 6.28; d = rr.uniform(0, 3.4)
        L = rr.uniform(5.5, 10.5); x, z = e.x + math.cos(ang) * d, e.z + math.sin(ang) * d; ytop = e.y - 0.4
        L = min(L, ytop - ground(x, z) - 2.4)
        if L < 2: continue
        W.card((x, ytop - L, z), rr.uniform(1.0, 1.6), L, rr.random() * 3, M['cipo'])
        if k % 3 == 0: W.sphere(0.16, (x + 0.1, ytop - L + 0.2, z), M['fruto'], seg=6, rings=4)
    # musgo e cogumelos que brilham nas raízes
    for (a, L) in PL['raizes']:
        for j in range(3):
            d = 2.5 + rr.random() * L * 0.7; aa = math.radians(a) + rr.uniform(-0.3, 0.3)
            px, pz = mx + math.cos(aa) * d, mz + math.sin(aa) * d
            cogumelos(S, px, pz, ground(px, pz), 'roxo', rr.randint(0, 9999), n=4)

def cogumelos(S, x, z, g, cor, seed, n=None):
    rr = random.Random(seed); n = n or rr.randint(3, 6)
    m = M['cogu_azul'] if cor == 'azul' else M['cogu_roxo']
    for k in range(n):
        a = rr.random() * 6.28; d = rr.random() * 0.45; h = rr.uniform(0.15, 0.45); r = h * rr.uniform(0.45, 0.8)
        px, pz = x + math.cos(a) * d, z + math.sin(a) * d
        S.cyl(r * 0.22, r * 0.18, h, (px, g + h / 2, pz), M['haste'], seg=4, caps=False)
        S.cyl(r, 0.02, r * 0.6, (px, g + h + r * 0.25, pz), m, seg=6)

# ================================================================ MATO
def mato(S):
    for e in PL['mato']:
        t = e['t']; x, z, g = e['x'], e['z'], e['y']
        rr = random.Random(int(x * 131 + z * 17))
        if t == 'samambaia':
            s = e['s']
            for k in range(3): S.card((x, g - 0.05, z), 1.3 * s, 1.0 * s, math.radians(e['ry']) + k * 1.05, M['samambaia'], tilt=0.25 * (1 if k % 2 else -1))
        elif t == 'capim':
            s = e['s']
            for k in range(2): S.card((x, g - 0.05, z), 0.9 * s, 0.75 * s, math.radians(e['ry']) + k * 1.57, M['capim'])
        elif t == 'cogumelos': cogumelos(S, x, z, g, e['cor'], e['seed'])
        elif t == 'pedra':
            s = e['s']; S.ico(s, (x, g + s * 0.15, z), M['pedra'], sc=(1.2, 0.7, 1.0), ry=math.radians(e['ry']), jitter=0.35, seed=e['seed'], uvs=1.5)
        elif t == 'tronco':
            a = math.radians(e['a']); L = e['L']; ex, ez = math.cos(a) * L / 2, math.sin(a) * L / 2
            pts = [(x - ex, e['y1'] + 0.35, z - ez), (x, g + 0.42, z), (x + ex, e['y2'] + 0.35, z + ez)]
            S.tubo(pts, [0.55, 0.5, 0.42], M['casca'], seg=7, uvs=1.0, rugas=0.15, seed=int(L * 10))
            for k in range(3):
                t2 = rr.random() * 0.8 - 0.4; px, pz = x + ex * t2 * 2, z + ez * t2 * 2
                cogumelos(S, px, pz, ground(px, pz) + 0.55, 'azul' if rr.random() < 0.5 else 'roxo', rr.randint(0, 9999), n=3)
                S.card((px, ground(px, pz) - 0.05, pz), 1.1, 0.9, rr.random() * 3, M['samambaia'])
        elif t == 'espinheiro':
            s = e['s']
            for k in range(4): S.card((x, g - 0.1, z), 1.8 * s, 1.4 * s, math.radians(e['ry']) + k * 0.8, M['galhos'], tilt=0.2 * (1 if k % 2 else -1))
            for k in range(3):
                a = rr.random() * 6.28; S.sphere(0.07, (x + math.cos(a) * 0.4 * s, g + 0.5 * s, z + math.sin(a) * 0.4 * s), M['fruto'], seg=4, rings=3)

def main():
    global COL
    for o in list(bpy.data.objects):
        if o.name.startswith(('poco_', 'TELHADO', 'GIRA_', 'BALANCA_')): bpy.data.objects.remove(o, do_unlink=True)
    COL = collection()
    for me in list(bpy.data.meshes):   # malhas da rodada anterior (senão os nomes ganham .001)
        if me.users == 0: bpy.data.meshes.remove(me)
    S = B('poco_estatico'); W = B('TELHADO_copas')
    poco(S, W, None)
    for it in PL['santuario']:
        t = it['t']
        if t == 'arco': arco(S, it)
        elif t == 'menir': menir(S, it)
        elif t == 'altar': altar(S, it)
        elif t == 'almofada': almofada(S, it)
        elif t == 'vaso_oferenda': vaso(S, it)
        elif t in ('coluna', 'coluna_caida', 'pedras'): ruina(S, it)
    cordas(S); pedras_trilha(S)
    arvore_mae(S, W)
    for a in PL['arvores']: arvore(S, W, a)
    mato(S)
    info = {}
    for b_, ex in [(S, None), (W, {'telhado': 1})]:
        o = b_.done(COL, ex); info[o.name] = b_.tris
    for o in COL.objects:
        if o.name not in info: info[o.name] = sum(len(p.vertices) - 2 for p in o.data.polygons)
    total = sum(info.values())
    print('triângulos:', info, 'total ~', total)
    os.makedirs(PASTA, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in COL.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_materials='EXPORT',
                              export_image_format='NONE', export_apply=True, export_yup=True)
    print('GLB: %.2f MB' % (os.path.getsize(OUT) / 1e6))
    try: bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    except Exception as e: print('blend não salvo:', e)
    return dict(tris=total, objetos=len(COL.objects), glb=OUT, glb_mb=round(os.path.getsize(OUT) / 1e6, 2), blend=BLEND)

if __name__ == '__main__':
    print(main())
