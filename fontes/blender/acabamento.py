"""Acabamento de textura dos heróis (passo 1.3 das magias): relevo, sombra de contato, máscara de material e
correção de cor, tudo gerado por script a partir da textura de cor do Meshy (4096 px).

Não há malha de alta resolução para o bake (os GLB originais do Meshy são as mesmas malhas do jogo), então o relevo
é pintado: a altura vem do brilho da textura, com força por material (couro e pelo marcam mais, pele quase nada), e
o Cycles grava o normal map pelo nó Bump. Assim não aparecem emendas entre as milhares de ilhas da UV do Meshy,
porque o Bump lê a textura dentro da mesma ilha.

A sombra de contato é um bake de AO na própria malha, multiplicado de leve na cor (sem mapa extra no jogo).

Máscara (uma imagem 1024 px, ligada a Metallic/Roughness, que o glTF guarda como metallicRoughnessTexture):
    R = pele, G = aspereza (cabelo 0,35, metal 0,25, resto 0,85), B = metal.
O jogo só lê a máscara nos materiais com a propriedade extra `mascara` (os três heróis); o resto não muda.

Uso, no script de cada herói, depois de material_jogo():
    import acabamento as A
    A.acabar(obj, arm, 'ghultok', cor=..., classes=..., relevo=...)
"""
import math, os
import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CACHE = os.path.join(ROOT, 'fontes', 'cache')       # fora do Git (.gitignore)


# ---------------------------------------------------------------- cores
def hsv(px):
    """px (..., 3) 0..1 -> h (0..360), s, v."""
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    mx = px.max(-1); mn = px.min(-1); d = mx - mn
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = m & (mx == r); gg = m & (mx == g) & ~rr; bb = m & ~rr & ~gg
    h[rr] = (60 * ((g - b)[rr] / d[rr])) % 360
    h[gg] = 60 * ((b - r)[gg] / d[gg]) + 120
    h[bb] = 60 * ((r - g)[bb] / d[bb]) + 240
    return h, s, mx


def de_hsv(h, s, v):
    h = (h % 360) / 60.0; i = np.floor(h).astype(int) % 6; f = h - np.floor(h)
    p = v * (1 - s); q = v * (1 - s * f); t = v * (1 - s * (1 - f))
    out = np.stack([v, v, v], -1)
    for k, (a, b, c) in enumerate(((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))):
        m = i == k; out[m] = np.stack([a[m], b[m], c[m]], -1)
    return out


def borrar(a, r):
    """borrão separável simples (caixa repetida 3x ~ gaussiano), raio r em pixels."""
    if r < 1: return a
    out = a.astype(np.float32)
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(out, [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)], mode='edge'), axis=ax)
            sl_hi = [slice(None)] * out.ndim; sl_lo = [slice(None)] * out.ndim
            sl_hi[ax] = slice(2 * r + 1, None); sl_lo[ax] = slice(0, -2 * r - 1)
            out = (c[tuple(sl_hi)] - c[tuple(sl_lo)]) / (2 * r + 1)
    return out


# ---------------------------------------------------------------- UV
def mascara_faces(obj, faces, tam):
    """pinta na UV (tam x tam) as faces escolhidas; devolve bool (tam, tam), linha 0 = v=0 (como bpy)."""
    from PIL import Image, ImageDraw
    me = obj.data; uv = me.uv_layers.active.data
    im = Image.new('L', (tam, tam), 0); dr = ImageDraw.Draw(im)
    for f in faces:
        p = me.polygons[f]
        pts = [(uv[li].uv[0] * tam, (1 - uv[li].uv[1]) * tam) for li in p.loop_indices]
        dr.polygon(pts, fill=255, outline=255)
    return np.flipud(np.asarray(im) > 127)


def faces_de(obj, cls, partes):
    """faces cujos vértices são, na maioria, das partes pedidas."""
    out = []
    for p in obj.data.polygons:
        n = sum(1 for v in p.vertices if cls[v] in partes)
        if n * 2 > len(p.vertices): out.append(p.index)
    return out


# ---------------------------------------------------------------- imagens bpy <-> numpy
def ler(img):
    w, h = img.size
    return np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)


def nova(nome, arr, cor=True):
    h, w = arr.shape[:2]
    if arr.shape[-1] == 3: arr = np.concatenate([arr, np.ones((h, w, 1), np.float32)], -1)
    img = bpy.data.images.new(nome, w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if cor else 'Non-Color'
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.pack()
    return img


def reduzir(arr, tam):
    """média em blocos (tam divide o tamanho)."""
    h = arr.shape[0]; k = h // tam
    return arr.reshape(tam, k, tam, k, -1).mean((1, 3))


# ---------------------------------------------------------------- bake
def _cycles(amostras):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = amostras
    sc.cycles.use_denoising = False
    sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND'
    return sc


def bake(obj, tipo, tam, amostras=1, distancia=0.1):
    """grava NORMAL (tangente) ou AO numa imagem nova (tam x tam), devolve numpy (tam, tam, 4)."""
    sc = _cycles(amostras)
    if tipo == 'AO':
        if sc.world is None: sc.world = bpy.data.worlds.new('mundo')
        sc.world.light_settings.distance = distancia
    mat = obj.active_material; nt = mat.node_tree
    alvo = bpy.data.images.new(f'bake_{tipo}', tam, tam, alpha=False, float_buffer=True)
    alvo.colorspace_settings.name = 'Non-Color'
    no = nt.nodes.new('ShaderNodeTexImage'); no.image = alvo
    for n in nt.nodes: n.select = False
    no.select = True; nt.nodes.active = no
    for o in bpy.context.scene.objects: o.select_set(o == obj)
    bpy.context.view_layer.objects.active = obj
    kw = dict(type=tipo, margin=6)
    if tipo == 'NORMAL': kw.update(normal_space='TANGENT')
    bpy.ops.object.bake(**kw)
    arr = ler(alvo)
    nt.nodes.remove(no); bpy.data.images.remove(alvo)
    return arr


# ---------------------------------------------------------------- principal
def acabar(obj, arm, nome, cls=None, cor=None, classes=None, relevo=None, ao=0.45, ao_dist=0.06, tam_normal=1024,
           tam_cor=2048, forca_bump=1.0, ao_classes=None):
    """cor(px, hsv, ctx) -> px: correção de cor (0..1 sRGB, (4096, 4096, 3)).
    classes(px, hsv, ctx) -> dict de máscaras bool: 'pele', 'metal', 'cabelo', 'pelo', 'tecido', 'couro'.
    relevo: força do relevo por classe (as que faltam: 'resto').
    cls: parte de cada vértice (a mesma dos pesos); ctx['regiao'](partes) -> bool (T, T) das faces dessas partes."""
    os.makedirs(CACHE, exist_ok=True)
    mat = obj.active_material; nt = mat.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    tex = bsdf.inputs['Base Color'].links[0].from_node
    img = tex.image
    px = ler(img)[:, :, :3]                        # sRGB, linha 0 = embaixo
    T = px.shape[0]
    ctx = {'obj': obj, 'T': T, 'regiao': (lambda partes: mascara_faces(obj, faces_de(obj, cls, set(partes)), T))}
    H = hsv(px)
    if cor: px = np.clip(cor(px, H, ctx), 0, 1); H = hsv(px)
    C = classes(px, H, ctx) if classes else {}
    rel = {'resto': 0.5, **(relevo or {})}

    # altura: detalhe do brilho (passa-alta), com força por classe
    lum = (px * np.array([0.3, 0.59, 0.11], np.float32)).sum(-1)
    alto = lum - borrar(lum, 6)
    k = np.full(lum.shape, rel['resto'], np.float32)
    for nomec, m in C.items():
        if nomec in rel: k[m] = rel[nomec]
    k = borrar(k, 2)
    altura = np.clip(0.5 + alto * k * 2.2, 0, 1)
    img_alt = nova(f'{nome}_altura', np.repeat(altura[..., None], 3, -1), cor=False)

    # nós do bake: Bump(altura) -> normal do Principled
    uvn = nt.nodes.new('ShaderNodeTexImage'); uvn.image = img_alt; uvn.interpolation = 'Linear'
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = forca_bump
    bump.inputs['Distance'].default_value = 0.004
    nt.links.new(uvn.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    pose = arm.data.pose_position; arm.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    print(nome, 'bake do relevo...')
    nrm = bake(obj, 'NORMAL', T // 2, 1)[:, :, :3]
    print(nome, 'bake da sombra de contato...')
    aoa = bake(obj, 'AO', T // 4, 24, ao_dist)[:, :, 0]
    arm.data.pose_position = pose
    nt.nodes.remove(bump); nt.nodes.remove(uvn); bpy.data.images.remove(img_alt)

    # cor final: sombra de contato suave (a AO sobe para 4096 por repetição de pixel, depois borrada)
    aoa = np.kron(aoa, np.ones((4, 4), np.float32)); aoa = borrar(aoa, 3)
    aoa = np.clip(aoa, 0, 1) ** 0.8
    k_ao = np.full(aoa.shape, ao, np.float32)
    for nomec, f in (ao_classes or {}).items():
        if nomec in C: k_ao[C[nomec]] *= f            # ex.: cabelo com menos sombra (as mechas viravam manchas)
    k_ao = borrar(k_ao, 2)
    px = px * (1 - k_ao + k_ao * aoa)[..., None]
    corf = reduzir(px, tam_cor)
    nova_cor = nova(f'{nome}_cor', corf, cor=True)
    tex.image = nova_cor
    bpy.data.images.remove(img)

    # normal map (1024): média do bake de 2048, renormalizada
    n = reduzir(nrm * 2 - 1, tam_normal); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    img_n = nova(f'{nome}_normal', n * 0.5 + 0.5, cor=False)
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img_n
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])

    # máscara
    z = np.zeros(lum.shape, np.float32)
    pele = C.get('pele', z > 0).astype(np.float32); metal = C.get('metal', z > 0).astype(np.float32)
    cab = C.get('cabelo', z > 0)
    rough = np.full(lum.shape, 0.85, np.float32); rough[cab] = 0.35; rough[metal > 0] = 0.25
    msk = np.stack([pele, rough, metal], -1)
    msk = reduzir(msk, 1024)
    img_m = nova(f'{nome}_mascara', msk, cor=False)
    tm = nt.nodes.new('ShaderNodeTexImage'); tm.image = img_m
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(tm.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    mat['mascara'] = 1
    bpy.context.scene.render.engine = 'BLENDER_WORKBENCH'
    frac = {k_: round(float(v.mean()), 3) for k_, v in C.items()}
    print(nome, 'acabamento pronto; classes:', frac)
    return {'cor': corf, 'classes': frac}


# ---------------------------------------------------------------- normais
def normais(obj, cls=None, suavizar=(), costuras=True):
    """normais por vértice, sem emendas duras: vértices na mesma posição (costura da UV, peça solta por soltar())
    passam a ter a mesma normal. Nas partes de `suavizar` (ex.: saia, mangas) a normal é recalculada lisa pela
    média das faces vizinhas (tira o facetado das dobras); no resto, só as costuras são unidas, com a normal do
    próprio modelo."""
    me = obj.data
    nv = len(me.vertices)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    # normal atual de cada vértice: média das normais dos cantos (loops) dele
    me.update()
    nl = len(me.loops)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    ln = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', ln); ln = ln.reshape(-1, 3)
    atual = np.zeros((nv, 3)); np.add.at(atual, lv, ln)
    # normal lisa: área x normal das faces
    fn = np.array([p.normal[:] for p in me.polygons]); fa = np.array([p.area for p in me.polygons])
    lisa = np.zeros((nv, 3))
    for p, n, a in zip(me.polygons, fn, fa):
        for v in p.vertices: lisa[v] += n * a
    usar = atual.copy()
    if cls is not None and suavizar:
        s = np.array([c in suavizar for c in cls])
        usar[s] = lisa[s]
    if costuras:
        chave = {}
        for i, p in enumerate(np.round(co / 1e-5).astype(np.int64)):
            chave.setdefault(tuple(p), []).append(i)
        for vs in chave.values():
            if len(vs) > 1:
                m = usar[vs].sum(0); usar[vs] = m
    usar /= np.maximum(np.linalg.norm(usar, axis=1, keepdims=True), 1e-9)
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set_from_vertices([tuple(n) for n in usar])
    me.update()
