"""Peças comuns dos modelos novos dos heróis (Kaira, Guy e Ghult'ok, segunda versão).

Os GLB novos chegam sem esqueleto, numa peça só, com 1 unidade de altura, pés em z = 0 e o rosto para -y.
Cada herói tem o próprio script (kaira_v2_rig.py, guy_v2_rig.py, ghultok_v2_rig.py) com:
  - as articulações medidas nas vistas ortográficas (coordenadas do modelo recebido, 0..1 de altura);
  - os ossos extras (cabelo, capa, mangas, saia...) com os MESMOS nomes dos modelos antigos, para que as
    animações antigas (idle, magia, ataque, dano, morte) sirvam sem mudança;
  - a divisão dos vértices em partes (cabeça, perna, mão, capa...) e os ossos candidatos de cada parte;
  - um andar e uma corrida novos, feitos para as proporções do modelo novo.

Skills (blender-skills): rigging (esqueleto humanoide + ossos de tecido; até 4 influências por vértice; pesos
suavizados só dentro da mesma parte) e animation (ciclos com contato/descida/passagem/subida, sobreposição e laço
sem emenda, gravados quadro a quadro a 30 por segundo).
"""
import math, os, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
from kaira import X, Y, Z   # eixos (vetores) que o lib.key_pose espera
FPS = 30


class Escala:
    """modelo recebido (0..1 de altura, eixo do corpo em y = ay) -> metros no jogo (pés em 0, eixo em y = 0)."""
    def __init__(self, altura, ay):
        self.h = altura; self.ay = ay
    def __call__(self, x, y, z):
        return Vector((x * self.h, (y - self.ay) * self.h, z * self.h))


def importar(glb, nome):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    # o importador põe a malha sob um nó raiz: aplica tudo e solta do pai
    for o in bpy.context.scene.objects: o.select_set(o == obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(bpy.context.scene.objects):
        if o != obj: bpy.data.objects.remove(o)
    obj.name = nome
    # junta vértices repetidos só na mesma posição E na mesma UV (as costuras continuam)
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return obj


def construir_rig(nome, E, J, extras, dedo=0.03, sockets=None):
    """J: articulações (coordenadas do modelo recebido). extras: lista de (nome, [pontos], pai) -> uma corrente
    de ossos nome1..nomeN (ou um osso só, se a lista tiver 2 pontos e o nome não terminar em '*')."""
    jp = lambda n, s=1: E(J[n][0] * s, J[n][1], J[n][2])
    ad = bpy.data.armatures.new(nome); arm = lib.link(bpy.data.objects.new(nome, ad))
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
    bone('Head', jp('neck1'), jp('headtop'), 'Neck', True)
    for s, P in ((1, 'Left'), (-1, 'Right')):
        sh, el, wr, hd = jp('sh', s), jp('el', s), jp('wr', s), jp('hand', s)
        d = (hd - wr).normalized()
        bone(P + 'Shoulder', jp('clav', s), sh, 'Spine2')
        bone(P + 'Arm', sh, el, P + 'Shoulder', True)
        bone(P + 'ForeArm', el, wr, P + 'Arm', True)
        bone(P + 'Hand', wr, hd, P + 'ForeArm', True)
        for n, a, b_ in (('HandIndex1', 0.0, 0.5), ('HandIndex2', 0.5, 1.0), ('HandFingers1', 0.0, 0.5), ('HandFingers2', 0.5, 1.0), ('HandThumb1', 0.0, 0.5), ('HandThumb2', 0.5, 1.0)):
            parent = P + ('Hand' if n.endswith('1') else n[:-1] + '1')
            bone(P + n, hd + d * dedo * a, hd + d * dedo * b_ + Vector((0, 0, -0.001)), parent, n.endswith('2'), deform=False)
        # pernas: J pode trazer cada perna separada ('hip_Left'...), para poses que não são espelhadas
        jl = lambda n: E(*J[f'{n}_{P}']) if f'{n}_{P}' in J else jp(n, s)
        bone(P + 'UpLeg', jl('hip'), jl('knee'), 'Hips')
        bone(P + 'Leg', jl('knee'), jl('ankle'), P + 'UpLeg', True)
        bone(P + 'Foot', jl('ankle'), jl('ball'), P + 'Leg', True)
        bone(P + 'ToeBase', jl('ball'), jl('toe'), P + 'Foot', True)
    for name, pts, parent in extras:
        V = [E(*p) for p in pts]
        if len(V) == 2 and not name.endswith('*'):
            bone(name, V[0], V[1], parent); continue
        base = name.rstrip('*')
        for i in range(len(V) - 1):
            bone(f'{base}{i + 1}', V[i], V[i + 1], parent if i == 0 else f'{base}{i}', i > 0)
    for name, (head, tail, parent) in (sockets or {}).items():
        bone(name, E(*head), E(*tail), parent, deform=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


def cores_por_vertice(obj):
    """cor média da textura em cada vértice (0..1, sRGB)."""
    me = obj.data
    bsdf = [n for n in obj.active_material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    img = bsdf.inputs['Base Color'].links[0].from_node.image
    w, h = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    nl = len(me.loops)
    uv = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    c = px[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
    col = np.zeros((len(me.vertices), 3)); cnt = np.zeros(len(me.vertices))
    np.add.at(col, lv, c); np.add.at(cnt, lv, 1)
    return np.clip(col / np.maximum(cnt, 1)[:, None], 0, 1)


def soltar(obj, cls, grupo):
    """separa as faces de uma parte (ex.: mãos e braços) do resto da malha (ex.: capa, cintura), para o tecido não
    esticar junto. As faces cuja maioria dos vértices é da parte viram uma ilha solta (vértices duplicados na borda).
    Devolve (quantas faces, forca): forca[i] é a parte que o vértice i TEM de ter depois do corte, ou 'fora' para
    um vértice que ficou só em faces de fora (não pode receber peso dos ossos da parte)."""
    from collections import Counter
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
    nomes = sorted(grupo); lay = bm.faces.layers.int.new('parte')   # a parte de cada face vai junto na cópia
    sel = []
    for f in bm.faces:
        cs_ = [cls[v.index] for v in f.verts if cls[v.index] in grupo]
        if len(cs_) * 2 > len(f.verts):
            f[lay] = nomes.index(Counter(cs_).most_common(1)[0][0]) + 1; sel.append(f)
        else: f[lay] = 0
    bmesh.ops.split(bm, geom=sel, use_only_faces=True)
    bm.verts.index_update(); bm.verts.ensure_lookup_table()
    forca = ['fora'] * len(bm.verts)
    for f in bm.faces:
        if f[lay]:
            for v in f.verts: forca[v.index] = nomes[f[lay] - 1]
    bm.faces.layers.int.remove(lay)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return len(sel), forca


def aplicar_forca(cls, forca, grupo, fora):
    """junta a classificação por posição com o resultado de soltar(): vértice de face da parte fica na parte;
    vértice de fora que caiu numa classe da parte vai para fora(i)."""
    out = []
    for i, (c, f) in enumerate(zip(cls, forca)):
        if f and f != 'fora': out.append(f)
        elif c in grupo: out.append(fora(i))
        else: out.append(c)
    return out


def marcar_partes(obj, cls):
    """guarda a parte de cada vértice no .blend (atributo 'parte', só para conferência; não vai para o GLB)."""
    nomes = sorted(set(cls)); obj['partes'] = nomes
    at = obj.data.attributes.new('parte', 'INT', 'POINT')
    at.data.foreach_set('value', [nomes.index(c) for c in cls])


def pesos(obj, arm, cls, cand, sig, bias=None, vizinho=None):
    """cada vértice recebe peso dos ossos candidatos da sua parte, pela distância aos segmentos dos ossos.
    vizinho(i, nome) pode trocar a distância (ex.: medir só no plano xy)."""
    bias = bias or {}
    segs = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones if b.use_deform}
    for g in list(obj.vertex_groups): obj.vertex_groups.remove(g)
    for n in segs: obj.vertex_groups.new(name=n)
    for v in obj.data.vertices:
        c = cls[v.index]; nomes = cand[c](v.co) if callable(cand[c]) else cand[c]
        ds = [(lib.seg_dist(v.co, *segs[n]) * bias.get(n, 1.0), n) for n in nomes]
        dmin = min(d for d, _ in ds); sg = sig.get(c, 0.03)
        for d, n in ds:
            w = math.exp(-((d - dmin) / sg) ** 2)
            if w > 0.01: obj.vertex_groups[n].add([v.index], w, 'REPLACE')


def suavizar(obj, cls, iters=3, k=10, radius=0.03, keep=4):
    from guy_2_rig import smooth_weights
    smooth_weights(obj, cls, iters=iters, k=k, radius=radius, keep=keep)


def suavizar_malha(obj, iters=5, keep=4):
    """suaviza os pesos pelas arestas da malha (vizinhos de verdade): um triângulo do pano não fica com um canto
    num osso e outro canto noutro osso que mexe ao contrário (isso faz as "lascas" esticadas). Braços, mãos e pernas
    já foram soltos do pano por soltar(), então o pano não puxa o membro nem o contrário."""
    from luna_2_rig import topo_smooth
    topo_smooth(obj, iters=iters, keep=keep)


def material_jogo(obj, nome, rim=0.25):
    mat = obj.active_material; mat.name = nome
    mat.use_backface_culling = False      # capa, mangas e vestido são panos de uma face só: o avesso também aparece
    mat['ramp'] = 'soft'; mat['rim'] = rim; mat['noOutline'] = True
    bsdf = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for inp in ('Metallic', 'Roughness'):
        for l in list(bsdf.inputs[inp].links): mat.node_tree.links.remove(l)
    bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = 0.8
    for img in bpy.data.images:
        if img.size[0] > 2048: img.scale(2048, 2048)


def gravar(arm, nome, fn, quadros, loop=True):
    """grava um clipe quadro a quadro; ossos que este esqueleto não tem são ignorados."""
    ossos = set(arm.pose.bones.keys())
    act = lib.new_action(arm, nome)
    for f in range(quadros + 1):
        t = f / quadros
        P = fn(t % 1.0 if loop else t)
        r = {k: v for k, v in P.r.items() if k in ossos}; l = {k: v for k, v in P.loc.items() if k in ossos}
        lib.key_pose(arm, f + 1, r, l)
    lib.push_nla(arm, act)
    return act


def medir_passo(arm, nome):
    """velocidade (m/s) do pé de apoio no clipe de andar/correr: é a velocidade em que o corpo tem de andar para o pé
    não escorregar. O jogo lê isto (extras do esqueleto, 'passo') e escolhe o clipe e o ritmo pela velocidade real."""
    act = bpy.data.actions.get(nome)
    if not act or not arm.animation_data: return None
    ad = arm.animation_data; mudos = [t.mute for t in ad.nla_tracks]
    for t in ad.nla_tracks: t.mute = True
    ad.action = act
    sc = bpy.context.scene; fps = sc.render.fps; f0, f1 = (int(x) for x in act.frame_range)
    pos = {s: [] for s in ('Left', 'Right')}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for s in pos: pos[s].append(np.array((arm.matrix_world @ arm.pose.bones[s + 'ToeBase'].head)[:]))
    vs = []
    for s, A in pos.items():
        A = np.array(A); zmin = A[:, 2].min()
        for i in range(1, len(A)):
            if A[i, 2] < zmin + 0.015 and A[i - 1, 2] < zmin + 0.015: vs.append(np.linalg.norm((A[i] - A[i - 1])[:2]) * fps)
    ad.action = None
    for t, m in zip(ad.nla_tracks, mudos): t.mute = m
    sc.frame_set(1)
    return round(float(np.median(vs)), 3) if vs else None


def exportar(obj, arm, glb, blend):
    passo = {n: medir_passo(arm, n) for n in ('walk', 'run')}
    passo = {k: v for k, v in passo.items() if v}
    if passo: arm['passo'] = passo; print('passo (m/s do pé de apoio):', passo)
    for o in bpy.context.scene.objects: o.select_set(o in (obj, arm))
    bpy.ops.export_scene.gltf(
        filepath=glb, export_format='GLB', use_selection=True,
        export_extras=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_skins=True, export_def_bones=False, export_tangents=any(m and m.get('mascara') for m in obj.data.materials), export_image_format='JPEG', export_jpeg_quality=88)
    bpy.ops.wm.save_as_mainfile(filepath=blend)


# ---------------------------------------------------------------- passada genérica (uma perna, fase 0..1)
sm = lambda x: (lambda c: c * c * (3 - 2 * c))(max(0.0, min(1.0, x)))
def perna(ph, stride, knee_max, lift, push, absorb=12):
    """0 = calcanhar tocando à frente. Apoio (0..0,5): a coxa vai de frente para trás, o joelho cede no impacto e
    estica, o pé rola do calcanhar à ponta. Balanço (0,5..1): joelho dobra, pé sobe e vai à frente."""
    thigh = -stride * math.cos(2 * math.pi * ph)
    if ph < 0.5:
        u = ph / 0.5
        knee = absorb * math.sin(math.pi * min(1, u / 0.45)) * (1 - u) + 4
        foot = -12 * (1 - sm(u / 0.18)) + push * sm((u - 0.6) / 0.4)
        toe = -push * 0.9 * sm((u - 0.65) / 0.35)
    else:
        u = (ph - 0.5) / 0.5
        knee = 6 + knee_max * math.sin(math.pi * u) ** 0.9
        foot = push * (1 - sm(u / 0.35)) + lift * math.sin(math.pi * u) - 12 * sm((u - 0.7) / 0.3)
        toe = -push * 0.9 * (1 - sm(u / 0.25))
    return thigh, knee, foot, toe


# ---------------------------------------------------------------- conferência visual
def vistas(obj, arm, saida, frames=(), escala=1.0):
    """renderiza frente e lado (ortográficas) com os ossos desenhados por cima. frames: lista de (clipe, quadro)."""
    from PIL import Image, ImageDraw
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
    R = 700; sc.render.resolution_x = sc.render.resolution_y = R
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (0.25, 0.27, 0.3)
    cam = bpy.data.objects.get('cam_qa') or bpy.data.objects.new('cam_qa', bpy.data.cameras.new('cam_qa'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.type = 'ORTHO'
    H = max(v.co.z for v in obj.data.vertices) * 1.12 * escala; cz = H / 2 - 0.03 * escala
    cam.data.ortho_scale = H
    arm.show_in_front = True
    tiles = []
    lista = [(None, 0)] + list(frames)
    for clip, fr in lista:
        if clip:
            arm.animation_data.action = bpy.data.actions[clip]
            for tr in arm.animation_data.nla_tracks: tr.mute = True
            sc.frame_set(fr)
        else:
            if arm.animation_data: arm.animation_data.action = None
            for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
            sc.frame_set(1)
        bpy.context.view_layer.update()
        for nm, loc, rot in (('frente', (0, -6, cz), (math.pi / 2, 0, 0)), ('lado', (6, 0, cz), (math.pi / 2, 0, math.pi / 2))):
            cam.location = loc; cam.rotation_euler = rot
            fp = f'/tmp/_qa_{nm}.png'; sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
            im = Image.open(fp).convert('RGB'); d = ImageDraw.Draw(im)
            def P(v):
                u = v.x if nm == 'frente' else v.y
                return (R / 2 + u / H * R, R / 2 - (v.z - cz) / H * R)
            if not clip:
                for pb in arm.pose.bones:
                    if not pb.bone.use_deform: continue
                    a = arm.matrix_world @ pb.head; b = arm.matrix_world @ pb.tail
                    d.line([P(a), P(b)], fill=(255, 60, 60), width=2); d.ellipse([P(a)[0] - 3, P(a)[1] - 3, P(a)[0] + 3, P(a)[1] + 3], outline=(255, 255, 0))
            d.text((4, 4), f'{clip or "repouso"} {fr if clip else ""} {nm}', fill=(255, 255, 0))
            tiles.append(im)
    if arm.animation_data:
        arm.animation_data.action = None
        for tr in arm.animation_data.nla_tracks: tr.mute = False
    cols = 4; rows = (len(tiles) + cols - 1) // cols
    W = Image.new('RGB', (cols * R, rows * R))
    for i, im in enumerate(tiles): W.paste(im, ((i % cols) * R, (i // cols) * R))
    W.save(saida)


# ================================================================ nado (v44): swim e swim_idle, iguais para os três heróis
"""Na água o jogo põe a ORIGEM do modelo na superfície (não no fundo). Os dois clipes de nado deixam a base do
pescoço na altura da origem (z = 0): a cabeça fica fora d'água e o corpo, embaixo. Como o herói só começa a
nadar quando a água passa da altura do pescoço, a troca de 'em pé no fundo' para 'nadando' não dá pulo.
Os ossos de tecido (saia, capa, capuz, cabelo, mangas) que o herói não tiver são ignorados pelo gravar()."""
from kaira import Pose as _Pose

def _rot(y, z, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return y * c - z * s, y * s + z * c

def pescoco_fk(E, J, ang):
    """onde a base do pescoço vai parar (y, z) depois de girar Hips/Spine/Spine1/Spine2 em X (graus)"""
    pts = [E(*J[n]) for n in ('hips', 'spine', 'spine1', 'spine2', 'neck0')]
    y, z = pts[4].y, pts[4].z
    for k in reversed(range(4)):
        dy, dz = _rot(y - pts[k].y, z - pts[k].z, ang[k]); y, z = pts[k].y + dy, pts[k].z + dz
    return y, z

def _chaves(t, chaves):
    """interpola (suave) entre poses-chave {t: {canal: valor}} num ciclo fechado"""
    ts = sorted(chaves)
    for i, a in enumerate(ts):
        b = ts[(i + 1) % len(ts)]; bb = b if b > a else b + 1.0
        tt = t if t >= a else t + 1.0
        if a <= tt <= bb:
            u = sm((tt - a) / (bb - a)); A, B = chaves[a], chaves[b]
            return {k: A[k] + (B[k] - A[k]) * u for k in A}
    return dict(chaves[ts[0]])

def _tecido_nado(P, t, f, b, lr, onda, cabelo, freq=2):
    """tecido na água: a saia/capa abre e ondula devagar, o cabelo flutua para trás"""
    for i in (1, 2, 3):
        k = (0.45, 0.8, 1.0)[i - 1]; w = onda * math.sin(2 * math.pi * (freq * t - 0.12 * i)) * (0.3 + 0.35 * i)
        P.add(f'SkirtF{i}', (X, -(f * k + w))); P.add(f'SkirtB{i}', (X, b * k + w))
        P.add(f'SkirtL{i}', (Y, lr * k + w * 0.6)); P.add(f'SkirtR{i}', (Y, -(lr * k + w * 0.6)))
        P.add(f'BackHair{i}', (X, cabelo * 0.12 * k + w * 0.5)); P.add(f'Hood{min(i, 2)}', (X, b * 0.6 * k + w * 0.5)) if i <= 2 else None
        for tag in ('C', 'L', 'R'): P.add(f'HairBack{tag}{i}', (X, cabelo * k + w * 0.8))
        for s in (1, -1):
            P.side(s, f'HairFront{i}', (X, cabelo * 0.7 * k + w * 0.6))
            P.side(s, f'Sleeve{i}', (X, onda * 0.8 * math.sin(2 * math.pi * (freq * t - 0.15 * i))), (Y, 6 * k))
    P.add('Hair1', (X, -cabelo * 0.6 + onda * 0.3 * math.sin(2 * math.pi * (freq * t - 0.1))))
    P.add('Hair2', (X, -cabelo * 0.9 + onda * 0.5 * math.sin(2 * math.pi * (freq * t - 0.22))))

# nado de peito: puxada (os braços abrem e voltam ao peito, o corpo sobe e a cabeça sai), recuperação
# (mãos juntas sob o queixo, joelhos dobram), pernada de sapo junto com os braços indo à frente, e deslize.
NADO = {
    0.00: dict(sw=-166, out=8, tw=0, el=-4, hd=0, th=4, tho=3, kn=4, ft=42, fo=0, hz=-0.035, pit=80, sp=-6, nk=-22, hdp=-34),
    0.14: dict(sw=-158, out=44, tw=-18, el=-16, hd=-14, th=4, tho=3, kn=6, ft=40, fo=0, hz=-0.02, pit=79, sp=-7, nk=-24, hdp=-34),
    0.34: dict(sw=-92, out=54, tw=10, el=-104, hd=-24, th=-2, tho=6, kn=22, ft=30, fo=6, hz=0.05, pit=68, sp=-10, nk=-20, hdp=-30),
    0.46: dict(sw=-118, out=14, tw=0, el=-134, hd=-6, th=-36, tho=20, kn=104, ft=-14, fo=30, hz=0.035, pit=70, sp=-9, nk=-21, hdp=-30),
    0.62: dict(sw=-164, out=6, tw=0, el=-10, hd=0, th=8, tho=26, kn=24, ft=22, fo=24, hz=0.0, pit=79, sp=-6, nk=-23, hdp=-34),
    0.76: dict(sw=-167, out=7, tw=0, el=-4, hd=0, th=4, tho=2, kn=4, ft=44, fo=0, hz=-0.03, pit=82, sp=-6, nk=-22, hdp=-35),
}

def pose_swim(E, J):
    def fn(t):
        P = _Pose(); k = _chaves(t, NADO)
        sp = k['sp']; ang = [k['pit'], sp * 0.3, sp * 0.35, sp * 0.35]
        P.add('Hips', (X, ang[0]), (Z, 1.5 * math.sin(2 * math.pi * t)))
        P.add('Spine', (X, ang[1])); P.add('Spine1', (X, ang[2])); P.add('Spine2', (X, ang[3]))
        P.add('Neck', (X, k['nk'])); P.add('Head', (X, k['hdp'] + 3 * math.sin(2 * math.pi * (t - 0.4))))
        ny, nz = pescoco_fk(E, J, ang)
        h = E(*J['headtop']).z
        P.move('Hips', (0, -0.04 * h * math.sin(2 * math.pi * (t - 0.62)), -nz + k['hz'] * h))
        for s in (1, -1):
            P.side(s, 'Shoulder', (X, -6 if k['out'] > 30 else -2))
            P.side(s, 'Arm', (Y, k['out']), (X, k['sw']), (Z, k['tw']))
            P.side(s, 'ForeArm', (X, k['el']))
            P.side(s, 'Hand', (X, k['hd']))
            P.side(s, 'HandFingers1', (X, -6)); P.side(s, 'HandFingers2', (X, -8))
            P.side(s, 'UpLeg', (Y, -k['tho']), (X, k['th']))
            P.side(s, 'Leg', (X, k['kn'])); P.side(s, 'Foot', (X, k['ft']), (Z, -k['fo'])); P.side(s, 'ToeBase', (X, 10))
        _tecido_nado(P, t, f=-4, b=5, lr=10, onda=6, cabelo=24, freq=1)
        return P
    return fn

def pose_swim_idle(E, J):
    """boiando no lugar (pernada de 'batedeira'): corpo quase em pé, braços abertos fazendo um oito para se manter,
    pernas alternadas em círculo; a cabeça sobe e desce um pouco a cada braçada e olha em volta."""
    def fn(t):
        P = _Pose(); w = 2 * math.pi
        ang = [14, -3, -3, -2]
        P.add('Hips', (X, ang[0]), (Z, 4 * math.sin(w * t)), (Y, 2 * math.sin(w * (t + 0.25))))
        P.add('Spine', (X, ang[1])); P.add('Spine1', (X, ang[2])); P.add('Spine2', (X, ang[3]))
        P.add('Neck', (X, -6), (Z, 10 * math.sin(w * (t - 0.05))))
        P.add('Head', (X, -6 + 2 * math.sin(w * 2 * t)), (Z, 12 * math.sin(w * (t - 0.1))))
        ny, nz = pescoco_fk(E, J, ang)
        h = E(*J['headtop']).z
        P.move('Hips', (0, 0, -nz + 0.02 * h * math.sin(w * (2 * t - 0.15))))
        for s in (1, -1):
            sc = math.sin(w * 2 * t); pc = math.cos(w * 2 * t)
            P.side(s, 'Shoulder', (X, -3))
            P.side(s, 'Arm', (Y, 68), (X, -38), (Z, -22 * sc))
            P.side(s, 'ForeArm', (X, -58 + 8 * pc), (Z, 14 * sc))
            P.side(s, 'Hand', (X, -6 + 22 * pc))
            P.side(s, 'HandFingers1', (X, -8)); P.side(s, 'HandFingers2', (X, -10))
            p = w * (t + (0.0 if s > 0 else 0.5))
            P.side(s, 'UpLeg', (Y, -(16 + 10 * math.cos(p))), (X, -42 + 12 * math.sin(p)))
            P.side(s, 'Leg', (X, 82 + 16 * math.sin(p - 1.2)))
            P.side(s, 'Foot', (X, -8 + 18 * math.sin(p - 0.6)), (Z, -18))
        _tecido_nado(P, t, f=14, b=18, lr=22, onda=7, cabelo=10, freq=1)
        return P
    return fn

def gravar_nado(arm, E, J):
    gravar(arm, 'swim', pose_swim(E, J), 42)            # 1,4 s por braçada
    gravar(arm, 'swim_idle', pose_swim_idle(E, J), 60)  # 2 s, duas braçadas de sustentação
