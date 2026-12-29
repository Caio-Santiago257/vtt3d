"""Gestos das magias (passo 1.4): clipes curtos, gravados num GLB à parte por herói (só esqueleto e animação,
`char_<herói>_gestos.glb`), carregados depois do modelo. O tempo da soltura, a duração e a camada de cada clipe vão
para public/assets/magias/gestos.json, que o diretor de magias e o validador leem.

Chamado pelo script de cada herói, depois da exportação do modelo:  gestos.gravar(arm, 'Kaira', ...)

Regras da missão: antecipação, soltura, sustentação e recuperação; soltura entre 45% e 65% do clipe; quadril antes
do ombro, ombro antes da mão; dedos participam; cabelo, manga e saia atrasados; o fim volta à pose do idle.
Eixos (espaço do esqueleto, valem para os três): X negativo = braço para a frente; Z, aplicado depois do X, varre na
horizontal (com side(): negativo = para dentro); Y gira em torno do eixo frente-trás (abre o braço para o lado).
"""
import json, math, os
import bpy

import heroi_v2 as H
from heroi_v2 import X, Y, Z

ROOT = H.ROOT
JSON = os.path.join(ROOT, 'public', 'assets', 'magias', 'gestos.json')
TAU = 2 * math.pi
sm = H.sm


def janela(t, a, b):
    return sm((t - a) / (b - a))


def gravar(arm, heroi, pasta, arquivo, lista):
    """lista: [(nome, fn(t) -> Pose, quadros, fração da soltura, camada)]. Apaga as faixas do modelo (já exportado),
    grava os gestos, exporta só o esqueleto com eles e atualiza gestos.json."""
    ad = arm.animation_data or arm.animation_data_create()
    for tr in list(ad.nla_tracks): ad.nla_tracks.remove(tr)
    ad.action = None
    bpy.context.scene.render.fps = H.FPS
    meta = {}
    for nome, fn, quadros, frac, camada in lista:
        assert 0.45 <= frac <= 0.65, f'{nome}: soltura fora de 45–65%'
        H.gravar(arm, nome, fn, quadros, loop=False)
        dur = quadros / H.FPS
        meta[nome] = {'soltar': round(dur * frac, 3), 'dur': round(dur, 3), 'camada': camada}
    for o in bpy.context.scene.objects: o.select_set(o == arm)
    bpy.context.view_layer.objects.active = arm
    saida = os.path.join(pasta, arquivo)
    bpy.ops.export_scene.gltf(
        filepath=saida, export_format='GLB', use_selection=True, export_extras=False,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_optimize_animation_size=True, export_optimize_animation_keep_anim_armature=False,
        export_skins=False, export_def_bones=False, export_materials='NONE')
    g = json.load(open(JSON, encoding='utf8'))
    g.setdefault(heroi, {'arquivo': '/assets/characters/' + os.path.relpath(saida, os.path.join(ROOT, 'public', 'assets', 'characters')).replace(os.sep, '/'), 'clipes': {}})
    g[heroi]['clipes'].update(meta)
    json.dump(g, open(JSON, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('gestos', heroi, meta, os.path.getsize(saida), 'bytes')


# ================================================================ KAIRA (aasimar feiticeira): magia nasce dela
def kaira_bola_de_fogo(t):
    """junta as mãos junto ao quadril direito; o fogo cresce entre as palmas enquanto o tronco enrola para a
    direita; o quadril desfaz o giro, depois o ombro, e o braço direito arremessa à frente num arco de cima,
    com meio passo da perna esquerda; a esquerda abre para equilibrar. Cabelo, mangas e saia chegam atrasados."""
    from kaira import Pose, base_arms, hair, skirt
    junta = janela(t, 0.0, 0.16)
    carga = janela(t, 0.16, 0.42)                         # o enrolar cresce durante a carga
    lanca = janela(t, 0.42, 0.55)                         # quadril
    ombro = janela(t, 0.445, 0.565)                       # ombro, um pouco depois
    mao = janela(t, 0.47, 0.57)                           # mão, depois do ombro
    volta = janela(t, 0.74, 1.0)
    A = junta * (1 - lanca)                               # pose das mãos juntas
    Ao = junta * (1 - ombro); Am = junta * (1 - mao)
    T = lanca * (1 - volta); To = ombro * (1 - volta); Tm = mao * (1 - volta)
    atr = janela(t, 0.52, 0.68) * (1 - janela(t, 0.8, 1.0))   # o que vem atrasado (cabelo, manga, saia)
    resp = math.sin(TAU * 3 * t) * carga * (1 - lanca)    # o fogo "pulsa" nas mãos
    P = Pose(); base_arms(P, sleeve_sway=(-8 * A + 14 * atr, -8 * A + 24 * atr))
    # quadril e tronco: enrola para a direita (Z-) e desenrola para a esquerda
    P.add('Hips', (Z, -10 * A - 6 * carga * (1 - lanca) + 16 * T), (X, 2 * A - 2 * T))
    P.move('Hips', (0.0, 0.02 * A - 0.06 * T, -0.025 * A + 0.01 * carga - 0.02 * T))
    P.add('Spine', (Z, -5 * Ao - 3 * carga * (1 - ombro) + 6 * To))
    P.add('Spine1', (Z, -8 * Ao - 5 * carga * (1 - ombro) + 10 * To), (X, 3 * Ao + 1.5 * resp - 4 * To + 6 * T))
    P.add('Spine2', (Z, -6 * Ao + 7 * To), (X, 2 * Ao + 3 * T))
    P.add('Neck', (Z, 8 * Ao - 6 * To)); P.add('Head', (Z, 10 * Ao - 8 * To), (X, 8 * Ao - 2 * To))   # olha o fogo, depois o alvo
    # mãos juntas: o braço esquerdo cruza para a direita, o direito fica ao lado do quadril
    P.add('LeftArm', (X, -30 * Am + 25 * Tm), (Z, -42 * Am + 10 * Tm), (Y, -6 * Tm))
    P.add('LeftForeArm', (X, -62 * Am - 20 * Tm))
    P.add('LeftHand', (Z, -30 * Am), (X, 10 * Am))
    P.add('RightArm', (X, -18 * Am - 150 * Tm * (1 - janela(t, 0.56, 0.66)) - 85 * janela(t, 0.56, 0.66) * (1 - volta)), (Z, 8 * Am + 18 * Tm))
    P.add('RightForeArm', (X, -58 * Am - 10 * Tm))
    P.add('RightHand', (Z, 30 * Am), (X, 10 * Am + 28 * Tm))
    for n, a in (('HandFingers1', 16), ('HandFingers2', 20), ('HandIndex1', 10), ('HandIndex2', 14)):
        for s in ('Left', 'Right'): P.add(s + n, (X, a * (Am + Tm)))          # dedos abertos (concha, depois palma)
    # pernas: base baixa na carga, meio passo à frente no arremesso
    P.side(1, 'UpLeg', (X, -4 * A - 18 * T)); P.side(1, 'Leg', (X, 8 * A + 14 * T)); P.side(1, 'Foot', (X, -4 * A + 4 * T))
    P.side(-1, 'UpLeg', (X, -6 * A + 10 * T)); P.side(-1, 'Leg', (X, 10 * A + 6 * T)); P.side(-1, 'Foot', (X, -4 * A))
    hair(P, t * 1.3, back=4 * A + 14 * atr, amp=1.2, side_amp=1 + 2 * atr)
    skirt(P, t, f=-4 * A + 8 * atr, b=4 * A + 10 * atr)
    return P


# ================================================================ GUY (halfling clérigo): magia é pedida
def guy_curar_ferimentos(t):
    """mão direita no peito, cabeça baixa (pede); a palma vai até o alvo, firme e reta; segura; volta."""
    import guy_2_rig as G
    from kaira import Pose
    peito = janela(t, 0.0, 0.26) * (1 - janela(t, 0.36, 0.5))
    estende = janela(t, 0.36, 0.5) * (1 - janela(t, 0.76, 1.0))
    baixa = janela(t, 0.0, 0.26) * (1 - janela(t, 0.7, 1.0))
    P = Pose()
    G.arms(P, low=0, swing=(-3, -3 - 30 * peito - 72 * estende), elbow=(-16, -16 - 100 * peito + 6 * estende), out=(2, 2 - 6 * peito - 4 * estende), hand=(-4, -4 + 24 * estende))
    P.side(-1, 'Arm', (Z, -34 * peito - 6 * estende))
    P.side(-1, 'HandFingers1', (X, 18 * estende)); P.side(-1, 'HandFingers2', (X, 26 * estende))
    P.side(-1, 'HandIndex1', (X, 12 * estende)); P.side(-1, 'HandIndex2', (X, 16 * estende))
    P.add('Spine1', (X, 4 * baixa + 3 * estende)); P.add('Spine2', (X, 3 * baixa))
    P.add('Neck', (X, 8 * baixa)); P.add('Head', (X, 12 * baixa - 4 * estende))
    P.add('Spine', (Z, -4 * estende)); P.add('Spine2', (Z, -4 * estende))
    G.hair(P, t, base=-2 * baixa, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=2 * baixa, amp=1.0)
    G.robe(P, f=2 * estende, b=1 * estende)
    return P


def guy_chama_do_altar(t):
    """(Bola de Fogo do Guy, magia do domínio) ergue as duas mãos juntas acima da cabeça, como quem levanta o
    símbolo no altar, arqueia e olha para cima; desce os dois braços à frente de uma vez e solta; segura; volta.
    Simétrico e firme."""
    import guy_2_rig as G
    from kaira import Pose
    ergue = janela(t, 0.0, 0.34) * (1 - janela(t, 0.44, 0.55))
    desce = janela(t, 0.44, 0.55) * (1 - janela(t, 0.76, 1.0))
    P = Pose()
    sw = -3 - 150 * ergue - 80 * desce
    G.arms(P, low=0, swing=(sw, sw), elbow=(-16 - 30 * ergue + 10 * desce, -16 - 30 * ergue + 10 * desce),
           out=(2 - 10 * ergue - 6 * desce, 2 - 10 * ergue - 6 * desce), hand=(-4 + 10 * ergue + 20 * desce, -4 + 10 * ergue + 20 * desce))
    for s in (1, -1):
        P.side(s, 'Arm', (Z, -16 * ergue - 12 * desce))
        P.side(s, 'HandFingers1', (X, 18 * desce)); P.side(s, 'HandFingers2', (X, 26 * desce))
        P.side(s, 'HandIndex1', (X, 12 * desce)); P.side(s, 'HandIndex2', (X, 16 * desce))
    P.add('Spine1', (X, -6 * ergue + 7 * desce)); P.add('Spine2', (X, -5 * ergue + 5 * desce))
    P.add('Neck', (X, -8 * ergue + 3 * desce)); P.add('Head', (X, -12 * ergue + 2 * desce))
    G.hair(P, t, base=-3 * ergue + 4 * desce, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=-3 * ergue + 3 * desce, amp=1.0)
    G.robe(P, f=-2 * ergue + 4 * desce, b=2 * ergue + 2 * desce)
    return P


# ================================================================ GHULT'OK (orc bárbaro): não conjura
def ghultok_furia(t):
    """bate no peito duas vezes (direita, esquerda), afunda a base com os punhos para baixo e para trás, e urra:
    o tronco abre para trás, a cabeça sobe, os braços abrem dobrados com os punhos cerrados; o corpo treme no urro;
    parada seca e volta."""
    import ghultok_2_rig as G
    from kaira import Pose
    # QA 1: os socos no peito não se liam. Agora cada um sobe longe (o cotovelo abre para fora), bate e segura
    b1 = janela(t, 0.0, 0.1) * (1 - janela(t, 0.15, 0.21))         # direita no peito
    b2 = janela(t, 0.16, 0.26) * (1 - janela(t, 0.31, 0.37))       # esquerda no peito
    toque1 = math.exp(-((t - 0.11) / 0.025) ** 2); toque2 = math.exp(-((t - 0.27) / 0.025) ** 2)
    afunda = janela(t, 0.33, 0.44) * (1 - janela(t, 0.5, 0.58))       # desce e segura embaixo antes do urro
    urra = janela(t, 0.5, 0.58) * (1 - janela(t, 0.82, 1.0))
    trem = math.sin(TAU * 11 * t) * urra * (1 - janela(t, 0.72, 0.8)) * 1.6
    P = Pose()
    # tronco
    P.move('Hips', (0, 0.03 * afunda - 0.02 * urra, -0.17 * afunda - 0.04 * urra))
    for n, k in (('Spine', 1.0), ('Spine1', 1.3), ('Spine2', 1.0)):
        P.add(n, (X, k * (5 * (toque1 + toque2) + 7 * afunda - 9 * urra) + trem * 0.4))
    P.add('Neck', (X, 6 * afunda - 12 * urra)); P.add('Head', (X, 10 * afunda - 20 * urra + trem), (Z, 3 * trem))
    for s in (1, -1):
        P.side(s, 'Shoulder', (X, -6 * urra), (Y, -6 * urra))
        P.side(s, 'UpLeg', (X, -56 * afunda - 24 * urra), (Y, 8 * (afunda + urra)))
        P.side(s, 'Leg', (X, 88 * afunda + 38 * urra)); P.side(s, 'Foot', (X, -32 * afunda - 14 * urra))
    # braços: punho no peito (cada um na sua vez), depois para baixo e para trás, depois abertos e dobrados
    def braco(s, bate):
        # (Y com side(): positivo fecha, negativo abre o braço para o lado)
        # QA 1 (repetição): o punho subia à altura da cabeça. Ângulos achados por busca no rig (punho a 2 cm de um
        # ponto 30 cm à frente do Spine2, na frente da capa)
        sw = -30 * bate + 22 * afunda - 12 * urra
        el = -90 * bate - 30 * afunda - 35 * urra
        P.side(s, 'Arm', (Y, 6 - 36 * bate + 6 * afunda - 58 * urra), (X, sw), (Z, -80 * bate))
        P.side(s, 'ForeArm', (X, el)); P.side(s, 'Hand', (X, -10 * urra))
        P.side(s, 'HandFingers1', (X, -70)); P.side(s, 'HandFingers2', (X, -70)); P.side(s, 'HandIndex1', (X, -65)); P.side(s, 'HandIndex2', (X, -65))
    braco(-1, b1); braco(1, b2)
    G.flaps(P, f=4 * afunda + 8 * urra, b=-2 * afunda + 6 * urra, l=4 * urra, r=4 * urra, wave=3 * urra)
    for i in (1, 2, 3): P.add(f'BackHair{i}', (X, (3 * afunda + 12 * urra) * (0.5 + 0.25 * i) + trem * 0.5))
    P.add('Hair1', (X, -4 * urra + trem))
    return P
