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

# ================================================================ 1.5: resto das assinaturas
# --- Kaira (magia nasce dela: fluida, de dança, pulsos soltos; mangas, cabelo e saia atrasados)
def _kaira_base(t, atr, sleeve=(0, 0)):
    from kaira import Pose, base_arms
    P = Pose(); base_arms(P, sleeve_sway=sleeve); return P

def _kaira_tecido(P, t, atr, back=0.0, f=0.0, b=0.0):
    from kaira import hair, skirt
    hair(P, t * 1.2, back=back + 10 * atr, amp=1.2, side_amp=1 + 2 * atr)
    skirt(P, t, f=f + 6 * atr, b=b + 8 * atr)

def _dedos(P, lado, k):
    for n, a in (('HandFingers1', 16), ('HandFingers2', 20), ('HandIndex1', 10), ('HandIndex2', 14)):
        P.add(lado + n, (X, a * k))

def _aponta(P, lado, k):
    """indicador e médio esticados (sinal de magia), os outros dobrados."""
    P.add(lado + 'HandIndex1', (X, 14 * k)); P.add(lado + 'HandIndex2', (X, 16 * k))
    P.add(lado + 'HandFingers1', (X, -30 * k)); P.add(lado + 'HandFingers2', (X, -40 * k))


def kaira_sopro(t):
    """Sopro do Dragão (exalar): inspira com a cabeça para trás, dois dedos diante da boca como um anel; sopra
    varrendo da esquerda para a direita com o tronco; o cone nasce na cabeça."""
    insp = janela(t, 0.0, 0.3) * (1 - janela(t, 0.42, 0.52))
    sopra = janela(t, 0.42, 0.52) * (1 - janela(t, 0.8, 1.0))
    varre = janela(t, 0.45, 0.8)                      # esquerda -> direita
    atr = janela(t, 0.5, 0.66) * (1 - janela(t, 0.82, 1.0))
    P = _kaira_base(t, atr, sleeve=(6 * atr, 10 * atr))
    P.add('Spine1', (X, -6 * insp + 4 * sopra), (Z, (14 - 28 * varre) * sopra + 6 * insp)); P.add('Spine2', (X, -5 * insp + 3 * sopra), (Z, (8 - 16 * varre) * sopra))
    P.add('Neck', (X, -10 * insp + 8 * sopra)); P.add('Head', (X, -14 * insp + 10 * sopra), (Z, (8 - 16 * varre) * sopra))
    # mão direita: dois dedos diante da boca
    P.add('RightArm', (X, -48 * (insp + sopra)), (Z, 52 * (insp + sopra)))
    P.add('RightForeArm', (X, -112 * (insp + sopra)))
    P.add('RightHand', (X, 10 * insp))
    _aponta(P, 'Right', insp + sopra)
    P.add('LeftArm', (X, 8 * insp - 10 * sopra), (Y, -10 * sopra)); P.add('LeftForeArm', (X, -18 * sopra))
    P.add('Hips', (Z, (6 - 12 * varre) * sopra))
    P.side(1, 'UpLeg', (X, -6 * sopra)); P.side(-1, 'Leg', (X, 6 * sopra))
    _kaira_tecido(P, t, atr, back=4 * insp)
    return P


def kaira_maos_flamejantes(t):
    """Mãos Flamejantes: polegares unidos e dedos abertos (um leque), empurra para a frente com um passo."""
    junta = janela(t, 0.0, 0.3) * (1 - janela(t, 0.46, 0.56))
    empurra = janela(t, 0.46, 0.56) * (1 - janela(t, 0.8, 1.0))
    atr = janela(t, 0.52, 0.68) * (1 - janela(t, 0.84, 1.0))
    P = _kaira_base(t, atr, sleeve=(-6 * junta + 14 * atr, -6 * junta + 14 * atr))
    for lado, sz in (('Right', 1), ('Left', -1)):
        P.add(lado + 'Arm', (X, -40 * junta - 80 * empurra), (Z, sz * (40 * junta + 34 * empurra)))
        P.add(lado + 'ForeArm', (X, -70 * junta - 8 * empurra))
        P.add(lado + 'Hand', (X, 24 * empurra), (Z, sz * 20 * (junta + empurra)))
        for n, a in (('HandFingers1', 22), ('HandFingers2', 26), ('HandIndex1', 18), ('HandIndex2', 20)):
            P.add(lado + n, (X, a * (junta + empurra)))
        P.add(lado + 'HandThumb1', (Z, -sz * 20 * (junta + empurra)))
    P.add('Spine1', (X, 3 * junta + 7 * empurra)); P.add('Spine2', (X, 2 * junta + 4 * empurra)); P.add('Head', (X, 4 * junta - 2 * empurra))
    P.move('Hips', (0, -0.05 * empurra, -0.02 * junta - 0.015 * empurra))
    P.side(1, 'UpLeg', (X, -20 * empurra)); P.side(1, 'Leg', (X, 16 * empurra)); P.side(-1, 'UpLeg', (X, 10 * empurra)); P.side(-1, 'Leg', (X, 6 * empurra))
    _kaira_tecido(P, t, atr)
    return P


def kaira_relampago(t):
    """Relâmpago: um braço ao céu puxa a carga, o corpo arqueia para trás, e o braço desce como uma lança
    apontando a linha; a outra mão vai para trás."""
    sobe = janela(t, 0.0, 0.34) * (1 - janela(t, 0.48, 0.56))
    desce = janela(t, 0.48, 0.56) * (1 - janela(t, 0.8, 1.0))
    trem = math.sin(TAU * 10 * t) * janela(t, 0.2, 0.46) * (1 - janela(t, 0.46, 0.5)) * 1.5
    atr = janela(t, 0.52, 0.66) * (1 - janela(t, 0.84, 1.0))
    P = _kaira_base(t, atr, sleeve=(10 * sobe - 8 * atr, 0))
    P.add('RightArm', (X, -170 * sobe - 78 * desce + trem), (Z, 10 * sobe + 6 * desce))
    P.add('RightForeArm', (X, -12 * sobe - 6 * desce)); P.add('RightHand', (X, 6 * desce))
    _aponta(P, 'Right', desce)
    for n in ('HandFingers1', 'HandFingers2', 'HandIndex1', 'HandIndex2'): P.add('Right' + n, (X, -40 * sobe))   # punho fechado puxando
    P.add('LeftArm', (X, 22 * desce), (Y, -14 * sobe - 8 * desce)); P.add('LeftForeArm', (X, -16 * sobe - 30 * desce))
    for n, a in (('Spine', 1.0), ('Spine1', 1.3), ('Spine2', 1.0)): P.add(n, (X, a * (-6 * sobe + 6 * desce)))
    P.add('Neck', (X, -6 * sobe + 2 * desce)); P.add('Head', (X, -12 * sobe + 2 * desce))
    P.move('Hips', (0, 0.02 * sobe - 0.05 * desce, 0.01 * sobe - 0.02 * desce))
    P.side(1, 'UpLeg', (X, 4 * sobe - 18 * desce)); P.side(1, 'Leg', (X, 14 * desce)); P.side(-1, 'UpLeg', (X, 10 * desce))
    _kaira_tecido(P, t, atr, back=-6 * sobe)
    return P


def kaira_misseis(t):
    """Mísseis Mágicos: três toques rápidos no ar com o indicador (um por dardo), girando o pulso entre eles;
    depois aponta para o alvo."""
    toques = [janela(t, a, a + 0.06) * (1 - janela(t, a + 0.07, a + 0.13)) for a in (0.3, 0.42, 0.54)]
    erguer = janela(t, 0.0, 0.26) * (1 - janela(t, 0.82, 1.0))
    aponta = janela(t, 0.64, 0.72) * (1 - janela(t, 0.84, 1.0))
    atr = janela(t, 0.36, 0.7) * (1 - janela(t, 0.85, 1.0))
    P = _kaira_base(t, atr, sleeve=(0, 10 * atr))
    lado = [0.0, 14.0, -14.0]
    tz = sum(k * d for k, d in zip(toques, lado)); tx = sum(toques)
    P.add('RightArm', (X, -60 * erguer - 18 * tx - 20 * aponta), (Z, 22 * erguer - tz))
    P.add('RightForeArm', (X, -60 * erguer + 30 * tx + 40 * aponta))
    P.add('RightHand', (X, 14 * erguer - 22 * tx), (Z, 10 * tx))
    _aponta(P, 'Right', erguer)
    P.add('Spine1', (Z, -6 * erguer + 3 * tx), (X, 2 * tx)); P.add('Head', (Z, 4 * erguer), (X, 3 * tx))
    P.add('LeftArm', (X, 6 * erguer), (Y, -8 * erguer)); P.add('LeftForeArm', (X, -20 * erguer))
    P.add('Hips', (Z, -4 * erguer))
    _kaira_tecido(P, t, atr)
    return P


def kaira_raio_gelo(t):
    """Raio de Gelo (truque): braço direito estendido, a mão esquerda segura o pulso; recuo leve no disparo."""
    arma = janela(t, 0.0, 0.32) * (1 - janela(t, 0.8, 1.0))
    recuo = math.exp(-((t - 0.5) / 0.06) ** 2)
    atr = janela(t, 0.46, 0.66) * (1 - janela(t, 0.84, 1.0))
    P = _kaira_base(t, atr, sleeve=(4 * atr, 8 * atr))
    P.add('RightArm', (X, -78 * arma + 8 * recuo), (Z, 10 * arma))
    P.add('RightForeArm', (X, -8 * arma - 10 * recuo)); P.add('RightHand', (X, 24 * arma))
    _dedos(P, 'Right', arma)
    P.add('LeftArm', (X, -56 * arma), (Z, -40 * arma)); P.add('LeftForeArm', (X, -62 * arma)); P.add('LeftHand', (Z, -20 * arma))
    P.add('Spine1', (Z, -6 * arma), (X, 3 * arma - 4 * recuo)); P.add('Spine2', (X, -2 * recuo)); P.add('Head', (X, 2 * arma))
    P.move('Hips', (0, 0.02 * recuo, 0))
    _kaira_tecido(P, t, atr)
    return P


def kaira_tempestade_gelo(t):
    """Tempestade de Gelo: os braços sobem em espiral (giro do tronco e dos pulsos) e descem de uma vez com as
    palmas para baixo; os joelhos cedem no golpe."""
    sobe = janela(t, 0.0, 0.46) * (1 - janela(t, 0.5, 0.57))
    desce = janela(t, 0.5, 0.57) * (1 - janela(t, 0.82, 1.0))
    giro = math.sin(TAU * janela(t, 0.0, 0.5) * 1.0) * sobe
    atr = janela(t, 0.54, 0.7) * (1 - janela(t, 0.86, 1.0))
    P = _kaira_base(t, atr, sleeve=(12 * sobe - 10 * atr, 12 * sobe - 10 * atr))
    for lado, sz in (('Right', 1), ('Left', -1)):
        P.add(lado + 'Arm', (X, -150 * sobe - 50 * desce), (Z, sz * (-14 * sobe + 30 * desce + 16 * giro)))
        P.add(lado + 'ForeArm', (X, -30 * sobe - 10 * desce))
        P.add(lado + 'Hand', (X, -30 * desce), (Z, sz * 24 * giro))
        _dedos(P, lado, sobe + desce)
    P.add('Spine1', (Z, 10 * giro), (X, -6 * sobe + 10 * desce)); P.add('Spine2', (X, -4 * sobe + 6 * desce)); P.add('Head', (X, -10 * sobe + 6 * desce))
    P.move('Hips', (0, 0.01 * desce, 0.015 * sobe - 0.07 * desce))
    for s in (1, -1): P.side(s, 'UpLeg', (X, -24 * desce)); P.side(s, 'Leg', (X, 40 * desce)); P.side(s, 'Foot', (X, -16 * desce))
    _kaira_tecido(P, t, atr, back=-6 * sobe + 8 * desce)
    return P


def kaira_padrao(t):
    """Padrão Hipnótico: as mãos desenham um losango lento à frente e giram uma sobre a outra; o corpo ondula."""
    k = janela(t, 0.0, 0.2) * (1 - janela(t, 0.84, 1.0))
    u = janela(t, 0.1, 0.8)                                  # volta do losango
    a = TAU * u
    dx, dy = math.sin(a), math.cos(a)                        # losango aproximado (|x|+|y|)
    lz = (abs(dx) - abs(dy)) * 0.5
    atr = janela(t, 0.3, 0.7) * (1 - janela(t, 0.86, 1.0))
    P = _kaira_base(t, atr, sleeve=(10 * k * dy, -10 * k * dy))
    for lado, sz, f in (('Right', 1, 1.0), ('Left', -1, -1.0)):
        P.add(lado + 'Arm', (X, (-62 + 16 * dy * f) * k), (Z, sz * (30 + 14 * dx * f) * k))
        P.add(lado + 'ForeArm', (X, (-52 + 10 * lz) * k))
        P.add(lado + 'Hand', (X, 12 * dx * f * k), (Z, sz * 26 * dy * k))
        _dedos(P, lado, k)
    P.add('Spine1', (Z, 6 * dx * k), (X, 2 * k)); P.add('Spine2', (Z, 3 * dx * k)); P.add('Head', (Z, -5 * dx * k), (X, 3 * k))
    P.add('Hips', (Z, 4 * dx * k)); P.move('Hips', (0.015 * dx * k, 0, 0.008 * dy * k))
    _kaira_tecido(P, t, atr)
    return P


def kaira_muralha_fogo(t):
    """Muralha de Fogo: ajoelha um pouco com a mão esquerda no chão; a direita, por baixo, puxa a parede
    para cima até acima da cabeça enquanto ela se ergue."""
    baixa = janela(t, 0.0, 0.32) * (1 - janela(t, 0.5, 0.66))
    puxa = janela(t, 0.48, 0.62) * (1 - janela(t, 0.84, 1.0))
    atr = janela(t, 0.52, 0.7) * (1 - janela(t, 0.86, 1.0))
    P = _kaira_base(t, atr, sleeve=(-10 * puxa, 18 * atr))
    P.move('Hips', (0, 0.02 * baixa, -0.28 * baixa))
    P.side(1, 'UpLeg', (X, -70 * baixa)); P.side(1, 'Leg', (X, 60 * baixa)); P.side(1, 'Foot', (X, 10 * baixa))
    P.side(-1, 'UpLeg', (X, -10 * baixa)); P.side(-1, 'Leg', (X, 100 * baixa)); P.side(-1, 'Foot', (X, -40 * baixa)); P.side(-1, 'ToeBase', (X, -30 * baixa))
    for n, a in (('Spine', 6), ('Spine1', 10), ('Spine2', 6)): P.add(n, (X, a * baixa - 4 * puxa))
    P.add('Head', (X, 6 * baixa - 10 * puxa))
    P.add('LeftArm', (X, -40 * baixa), (Z, -12 * baixa)); P.add('LeftForeArm', (X, -10 * baixa)); P.add('LeftHand', (X, 40 * baixa)); _dedos(P, 'Left', baixa)
    P.add('RightArm', (X, -30 * baixa - 160 * puxa), (Z, 10 * baixa)); P.add('RightForeArm', (X, -50 * baixa - 20 * puxa)); P.add('RightHand', (X, -30 * puxa))
    _dedos(P, 'Right', puxa)
    _kaira_tecido(P, t, atr, f=6 * baixa)
    return P


def kaira_porta(t):
    """Porta Dimensional e Piscar: rasga o ar de cima a baixo com dois dedos e avança para dentro da fenda."""
    ergue = janela(t, 0.0, 0.3) * (1 - janela(t, 0.4, 0.5))
    rasga = janela(t, 0.4, 0.5) * (1 - janela(t, 0.66, 0.8))
    passa = janela(t, 0.5, 0.7) * (1 - janela(t, 0.84, 1.0))
    atr = janela(t, 0.46, 0.66) * (1 - janela(t, 0.86, 1.0))
    P = _kaira_base(t, atr, sleeve=(4 * passa, 14 * atr))
    P.add('RightArm', (X, -120 * ergue - 40 * rasga - 20 * passa), (Z, 30 * ergue + 20 * rasga))
    P.add('RightForeArm', (X, -40 * ergue - 6 * rasga)); P.add('RightHand', (X, 10 * rasga))
    _aponta(P, 'Right', ergue + rasga)
    P.add('LeftArm', (X, -30 * passa), (Y, -16 * passa)); P.add('LeftForeArm', (X, -30 * passa))
    P.add('Spine1', (X, 4 * rasga + 8 * passa), (Z, -6 * ergue)); P.add('Head', (X, 4 * passa))
    P.move('Hips', (0, -0.08 * passa, -0.02 * passa))
    P.side(1, 'UpLeg', (X, -26 * passa)); P.side(1, 'Leg', (X, 22 * passa)); P.side(-1, 'UpLeg', (X, 14 * passa)); P.side(-1, 'Leg', (X, 10 * passa))
    _kaira_tecido(P, t, atr)
    return P


# --- Guy (magia é pedida: firme, simétrico, curto; mão no peito, símbolo erguido, palmas unidas, olhar para cima)
def _guy(P_fn):
    import guy_2_rig as G
    from kaira import Pose
    return G, Pose()

def _guy_dedos(P, s, k):
    P.side(s, 'HandFingers1', (X, 18 * k)); P.side(s, 'HandFingers2', (X, 26 * k)); P.side(s, 'HandIndex1', (X, 12 * k)); P.side(s, 'HandIndex2', (X, 16 * k))

def _guy_punho(P, s, k):
    P.side(s, 'HandFingers1', (X, -50 * k)); P.side(s, 'HandFingers2', (X, -50 * k)); P.side(s, 'HandIndex1', (X, -48 * k)); P.side(s, 'HandIndex2', (X, -48 * k))


def guy_palavra_curativa(t):
    """Palavra Curativa: dois dedos aos lábios (a palavra) e um aceno curto e firme da mão para o alvo."""
    G, P = _guy(None)
    labios = janela(t, 0.0, 0.3) * (1 - janela(t, 0.44, 0.54))
    aceno = janela(t, 0.44, 0.54) * (1 - janela(t, 0.78, 1.0))
    G.arms(P, low=0, swing=(-3, -3 - 50 * labios - 70 * aceno), elbow=(-16, -16 - 120 * labios + 4 * aceno), out=(2, 2), hand=(-4, -4 + 20 * aceno))
    P.side(-1, 'Arm', (Z, -44 * labios - 4 * aceno))
    P.side(-1, 'HandIndex1', (X, 14 * labios)); P.side(-1, 'HandIndex2', (X, 16 * labios))
    P.side(-1, 'HandFingers1', (X, -30 * labios + 18 * aceno)); P.side(-1, 'HandFingers2', (X, -30 * labios + 26 * aceno))
    P.add('Head', (X, 6 * labios - 6 * aceno)); P.add('Spine1', (X, 4 * aceno))
    G.hair(P, t, base=2 * aceno, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=0, amp=1.0)
    return P


def guy_chama_sagrada(t):
    """Chama Sagrada (truque): ergue o símbolo (mão esquerda fechada acima da cabeça), fecha o punho e desce."""
    G, P = _guy(None)
    ergue = janela(t, 0.0, 0.32) * (1 - janela(t, 0.44, 0.54))
    desce = janela(t, 0.44, 0.54) * (1 - janela(t, 0.78, 1.0))
    G.arms(P, low=0, swing=(-3 - 160 * ergue - 70 * desce, -3), elbow=(-16 - 20 * ergue - 60 * desce, -16 - 60 * ergue), out=(2 - 8 * ergue, 2), hand=(-4, -4))
    _guy_punho(P, 1, ergue + desce)
    P.side(-1, 'Arm', (X, -40 * ergue), (Z, -30 * ergue)); _guy_punho(P, -1, 0.0)
    P.add('Head', (X, -10 * ergue + 6 * desce)); P.add('Spine1', (X, -4 * ergue + 6 * desce))
    G.hair(P, t, base=-2 * ergue + 3 * desce, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=-2 * ergue, amp=1.0)
    return P


def guy_raio_guia(t):
    """Raio Guia: arma um arco com as duas mãos (esquerda à frente, direita puxa a corda até o rosto) e solta
    como uma flecha: a direita abre para trás."""
    G, P = _guy(None)
    arma = janela(t, 0.0, 0.36) * (1 - janela(t, 0.5, 0.56))
    solta = janela(t, 0.5, 0.56) * (1 - janela(t, 0.8, 1.0))
    G.arms(P, low=0, swing=(-3 - 80 * (arma + solta), -3 - 70 * arma - 50 * solta), elbow=(-16 - 4 * (arma + solta), -16 - 110 * arma - 20 * solta),
           out=(2, 2 - 6 * arma + 30 * solta), hand=(-4 + 14 * (arma + solta), -4))
    P.side(1, 'Arm', (Z, 10 * (arma + solta)))                       # esquerda à frente, um pouco para dentro
    P.side(-1, 'Arm', (Z, -30 * arma + 10 * solta))
    _guy_punho(P, 1, arma + solta); _guy_dedos(P, -1, solta)
    P.add('Spine1', (Z, 14 * arma + 12 * solta)); P.add('Spine2', (Z, 6 * arma + 4 * solta)); P.add('Head', (Z, -14 * arma - 12 * solta))
    G.hair(P, t, base=2 * solta, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=1 * solta, amp=1.0)
    return P


def guy_bencao(t):
    """Bênção: palmas unidas diante do peito, cabeça baixa; abre os braços para os lados e olha para cima."""
    G, P = _guy(None)
    une = janela(t, 0.0, 0.3) * (1 - janela(t, 0.44, 0.56))
    abre = janela(t, 0.44, 0.56) * (1 - janela(t, 0.8, 1.0))
    G.arms(P, low=0, swing=(-3 - 40 * une - 20 * abre, -3 - 40 * une - 20 * abre), elbow=(-16 - 90 * une + 6 * abre, -16 - 90 * une + 6 * abre),
           out=(2 - 4 * une - 60 * abre, 2 - 4 * une - 60 * abre), hand=(-4 + 10 * une + 14 * abre, -4 + 10 * une + 14 * abre))
    for s in (1, -1): P.side(s, 'Arm', (Z, -40 * une)); _guy_dedos(P, s, une + abre)
    P.add('Head', (X, 10 * une - 14 * abre)); P.add('Neck', (X, 4 * une - 6 * abre)); P.add('Spine1', (X, 3 * une - 5 * abre)); P.add('Spine2', (X, -3 * abre))
    G.hair(P, t, base=-3 * abre, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=-2 * abre, amp=1.0)
    G.robe(P, f=2 * abre, b=2 * abre)
    return P


def guy_guardioes(t):
    """Guardiões Espirituais: ajoelha e põe o símbolo no chão (mão esquerda), e levanta com os braços abertos."""
    G, P = _guy(None)
    ajoelha = janela(t, 0.0, 0.34) * (1 - janela(t, 0.5, 0.66))
    levanta = janela(t, 0.5, 0.66) * (1 - janela(t, 0.84, 1.0))
    P.move('Hips', (0, 0.0, -0.2 * ajoelha))
    P.side(1, 'UpLeg', (X, -80 * ajoelha)); P.side(1, 'Leg', (X, 80 * ajoelha)); P.side(1, 'Foot', (X, 0))
    P.side(-1, 'UpLeg', (X, -6 * ajoelha)); P.side(-1, 'Leg', (X, 96 * ajoelha)); P.side(-1, 'Foot', (X, -40 * ajoelha)); P.side(-1, 'ToeBase', (X, -30 * ajoelha))
    for n, a in (('Spine', 8), ('Spine1', 12), ('Spine2', 6)): P.add(n, (X, a * ajoelha - 4 * levanta))
    P.add('Head', (X, 8 * ajoelha - 12 * levanta))
    G.arms(P, low=0, swing=(-3 - 60 * ajoelha - 20 * levanta, -3 - 20 * levanta), elbow=(-16 + 6 * ajoelha, -16 - 30 * ajoelha),
           out=(2 - 60 * levanta, 2 - 60 * levanta), hand=(-4 + 40 * ajoelha, -4))
    _guy_punho(P, 1, ajoelha); _guy_dedos(P, 1, levanta); _guy_dedos(P, -1, levanta)
    G.hair(P, t, base=2 * ajoelha - 2 * levanta, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=2 * ajoelha, amp=1.0)
    G.robe(P, f=4 * ajoelha + 3 * levanta, b=3 * levanta, wave=2 * levanta)
    return P


def guy_arma_espiritual(t):
    """Arma Espiritual: estende a mão ao lado, fecha como quem pega um cabo no ar, puxa e aponta para o alvo."""
    G, P = _guy(None)
    pega = janela(t, 0.0, 0.3) * (1 - janela(t, 0.44, 0.54))
    aponta = janela(t, 0.44, 0.54) * (1 - janela(t, 0.8, 1.0))
    G.arms(P, low=0, swing=(-3, -3 - 30 * pega - 80 * aponta), elbow=(-16, -16 - 10 * pega - 4 * aponta), out=(2, 2 - 50 * pega + 4 * aponta), hand=(-4, -4 + 10 * aponta))
    _guy_punho(P, -1, janela(t, 0.22, 0.32) + aponta * 0)
    P.add('Spine1', (Z, -10 * pega + 6 * aponta)); P.add('Head', (Z, -14 * pega + 4 * aponta))
    G.hair(P, t, base=2 * aponta, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=1 * aponta, amp=1.0)
    return P


def guy_coluna_chamas(t):
    """Coluna de Chamas: os dois braços ao céu e puxa para baixo com o corpo todo (joelhos dobram)."""
    G, P = _guy(None)
    sobe = janela(t, 0.0, 0.42) * (1 - janela(t, 0.5, 0.58))
    puxa = janela(t, 0.5, 0.58) * (1 - janela(t, 0.84, 1.0))
    sw = -3 - 165 * sobe - 60 * puxa
    G.arms(P, low=0, swing=(sw, sw), elbow=(-16 - 10 * sobe - 70 * puxa, -16 - 10 * sobe - 70 * puxa), out=(2 - 14 * sobe, 2 - 14 * sobe), hand=(-4, -4))
    for s in (1, -1): _guy_punho(P, s, sobe + puxa)
    for n, a, b in (('Spine', -3, 6), ('Spine1', -5, 10), ('Spine2', -4, 6)): P.add(n, (X, a * sobe + b * puxa))
    P.add('Head', (X, -14 * sobe + 6 * puxa))
    P.move('Hips', (0, 0, 0.01 * sobe - 0.06 * puxa))
    for s in (1, -1): P.side(s, 'UpLeg', (X, -22 * puxa)); P.side(s, 'Leg', (X, 40 * puxa)); P.side(s, 'Foot', (X, -18 * puxa))
    G.hair(P, t, base=-3 * sobe + 4 * puxa, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=-3 * sobe + 3 * puxa, amp=1.0)
    G.robe(P, f=-2 * sobe + 4 * puxa, b=2 * sobe + 2 * puxa)
    return P


def guy_revivificar(t):
    """Revivificar: ajoelha diante do aliado, as duas mãos à frente e para baixo (sobre ele), e ergue o rosto."""
    G, P = _guy(None)
    ajoelha = janela(t, 0.0, 0.3) * (1 - janela(t, 0.84, 1.0))
    maos = janela(t, 0.2, 0.42) * (1 - janela(t, 0.82, 0.96))
    ergue = janela(t, 0.48, 0.6) * (1 - janela(t, 0.82, 1.0))
    P.move('Hips', (0, -0.02 * ajoelha, -0.2 * ajoelha))
    P.side(1, 'UpLeg', (X, -80 * ajoelha)); P.side(1, 'Leg', (X, 80 * ajoelha))
    P.side(-1, 'UpLeg', (X, -6 * ajoelha)); P.side(-1, 'Leg', (X, 96 * ajoelha)); P.side(-1, 'Foot', (X, -40 * ajoelha)); P.side(-1, 'ToeBase', (X, -30 * ajoelha))
    for n, a in (('Spine', 10), ('Spine1', 12), ('Spine2', 6)): P.add(n, (X, a * maos - 3 * ergue))
    P.add('Neck', (X, 6 * maos - 14 * ergue)); P.add('Head', (X, 10 * maos - 22 * ergue))
    G.arms(P, low=0, swing=(-3 - 55 * maos, -3 - 55 * maos), elbow=(-16 - 10 * maos, -16 - 10 * maos), out=(2 - 8 * maos, 2 - 8 * maos), hand=(-4 + 30 * maos, -4 + 30 * maos))
    for s in (1, -1): P.side(s, 'Arm', (Z, -10 * maos)); _guy_dedos(P, s, maos)
    G.hair(P, t, base=2 * maos - 3 * ergue, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=2 * maos - 2 * ergue, amp=1.0)
    G.robe(P, f=4 * ajoelha, b=2 * ajoelha)
    return P


# ================================================================ FAMÍLIAS (fase 2, níveis B e C)
# Uma família é um gesto compartilhado pelas magias do mesmo jeito (projetar, invocar do céu, tocar…). Cada família tem
# duas variações: 'a' curta (truques, 1º e 2º círculo) e 'b' longa, mais ampla (3º círculo ou mais). As magias de
# uma família se diferenciam pelo efeito, pela cor, pela mão, pelo som e pelo ritmo (catálogo).
# Pose em graus, espaço do esqueleto com side(): braço (X frente/cima negativo, Y abre para o lado, Z negativo para
# dentro), antebraço (X dobra), mão (X dobra, Z gira). 'D' = mão principal (direita), 'E' = a outra.
# Cada pose: {'D': (X, Y, Z, antebraço, mão), 'E': (...), 'tr': (X, Z) tronco, 'cab': (X, Z), 'qu': descida do quadril,
#             'dedos': {'D': 'abre'|'aponta'|'punho', 'E': ...}}
def _P(D=(0, 0, 0, 0, 0), E=(0, 0, 0, 0, 0), tr=(0, 0), cab=(0, 0), qu=0.0, dedos=None):
    return {'D': D, 'E': E, 'tr': tr, 'cab': cab, 'qu': qu, 'dedos': dedos or {}}

FAMILIAS = {
    # nome: (antecipação, soltura) para a variação a; a variação b amplia e usa as duas mãos quando faz sentido
    'projetar':       (_P(D=(-30, 10, 30, -70, 20), tr=(0, 10), cab=(4, -6)),
                       _P(D=(-82, 4, -6, -6, -18), E=(-20, 20, 10, -30, 0), tr=(4, -10), cab=(-2, 0), dedos={'D': 'aponta'})),
    'invocar_do_ceu': (_P(D=(-165, 10, 0, -20, -10), E=(-30, 30, 0, -30, 0), tr=(-8, 0), cab=(-16, 0), dedos={'D': 'abre'}),
                       _P(D=(-70, 6, -4, -10, 30), E=(-20, 24, 0, -30, 0), tr=(8, 0), cab=(6, 0), qu=0.03, dedos={'D': 'aponta'})),
    'tocar':          (_P(D=(-40, 6, -10, -80, 10), tr=(2, -6), cab=(6, 0)),
                       _P(D=(-62, 0, -10, -10, 30), E=(-10, 16, 0, -20, 0), tr=(14, -4), cab=(10, 0), qu=0.05, dedos={'D': 'abre'})),
    'abencoar':       (_P(D=(-45, 0, -42, -90, 10), E=(-45, 0, -42, -90, 10), tr=(3, 0), cab=(12, 0), dedos={'D': 'abre', 'E': 'abre'}),
                       _P(D=(-70, 55, 0, -8, 20), E=(-70, 55, 0, -8, 20), tr=(-5, 0), cab=(-14, 0), dedos={'D': 'abre', 'E': 'abre'})),
    'comandar':       (_P(D=(-20, 20, 30, -100, 10), tr=(-2, 8), cab=(-4, 0)),
                       _P(D=(-88, 2, 0, 0, -8), E=(-10, 10, 0, -20, 0), tr=(3, -6), cab=(2, -4), dedos={'D': 'aponta'})),
    'emanar':         (_P(D=(-40, -10, -40, -100, 0), E=(-40, -10, -40, -100, 0), tr=(8, 0), cab=(10, 0), qu=0.02, dedos={'D': 'punho', 'E': 'punho'}),
                       _P(D=(-30, 70, 0, -6, 10), E=(-30, 70, 0, -6, 10), tr=(-8, 0), cab=(-10, 0), dedos={'D': 'abre', 'E': 'abre'})),
    'erguer_do_chao': (_P(D=(-30, 10, 0, -10, 40), E=(-20, 20, 0, -20, 10), tr=(24, 0), cab=(14, 0), qu=0.12, dedos={'D': 'abre'}),
                       _P(D=(-140, 10, 0, -14, -30), E=(-60, 30, 0, -30, 0), tr=(-6, 0), cab=(-10, 0), dedos={'D': 'abre'})),
    'selar':          (_P(D=(-70, 10, -30, -60, 0), E=(-70, 10, -30, -60, 0), tr=(2, 0), cab=(4, 0), dedos={'D': 'aponta', 'E': 'aponta'}),
                       _P(D=(-80, 0, -14, -30, -10), E=(-80, 0, -14, -30, -10), tr=(4, 0), cab=(0, 0), dedos={'D': 'abre', 'E': 'abre'})),
    'canalizar':      (_P(D=(-50, 0, -20, -60, 10), E=(-50, 0, -30, -70, 10), tr=(-2, 0), cab=(2, 0)),
                       _P(D=(-84, 0, -10, -4, -20), E=(-80, 0, -30, -20, -10), tr=(4, 0), cab=(0, 0), dedos={'D': 'abre', 'E': 'abre'})),
    'ilusao':         (_P(D=(-60, 10, -50, -50, 20), E=(-30, 20, 0, -40, 0), tr=(0, -12), cab=(0, -8), dedos={'D': 'abre'}),
                       _P(D=(-70, 30, 40, -20, -20), E=(-40, 20, -20, -40, 0), tr=(0, 12), cab=(0, 8), dedos={'D': 'abre'})),
    'discreta':       (_P(D=(-60, 0, -40, -120, 10), cab=(6, 0), dedos={'D': 'aponta'}),
                       _P(D=(-40, 10, -10, -60, 0), cab=(-2, 0), dedos={'D': 'abre'})),
}
# variação b: duas mãos, maior amplitude e mais corpo (usa a mesma intenção)
FAM_B = {'projetar': 'duas', 'invocar_do_ceu': 'duas', 'tocar': 'joelho', 'abencoar': 'alto', 'comandar': 'duas', 'emanar': 'alto',
         'erguer_do_chao': 'duas', 'selar': 'gira', 'canalizar': 'longo', 'ilusao': 'gira', 'discreta': 'duas'}
QUADROS = {'a': 26, 'b': 44}       # 0,87 s e 1,47 s; a discreta é mais curta
QUADROS_DISCRETA = {'a': 20, 'b': 30}
SOLTURA = {'a': 0.5, 'b': 0.55}


def _fam_poses(fam, var):
    a, s = FAMILIAS[fam]
    if var == 'a': return a, s, 1.0
    a, s = json.loads(json.dumps(a)), json.loads(json.dumps(s)); k = FAM_B[fam]
    if k == 'duas' or k == 'gira':   # a outra mão espelha a principal
        s['E'] = list(s['D']); a['E'] = list(a['D']); s['dedos']['E'] = s['dedos'].get('D', 'abre')
    if k == 'joelho': s['qu'] = 0.14; s['tr'] = (22, s['tr'][1])
    if k == 'alto': s['cab'] = (s['cab'][0] - 8, s['cab'][1]); s['tr'] = (s['tr'][0] - 4, s['tr'][1])
    return a, s, 1.25


def _mix(a, s, ka, ks, lado):
    return [a[lado][i] * ka + s[lado][i] * ks for i in range(5)]


def _dedos_fam(P, s, modo, k, guy=False):
    if not modo or k <= 0: return
    if modo == 'punho':
        if guy: _guy_punho(P, s, k)
        else:
            for n in ('HandFingers1', 'HandFingers2', 'HandIndex1', 'HandIndex2'): P.side(s, n, (X, -46 * k))
    elif modo == 'aponta':
        P.side(s, 'HandIndex1', (X, 14 * k)); P.side(s, 'HandIndex2', (X, 16 * k))
        P.side(s, 'HandFingers1', (X, -30 * k)); P.side(s, 'HandFingers2', (X, -40 * k))
    else:
        if guy: _guy_dedos(P, s, k)
        else:
            for n, v in (('HandFingers1', 16), ('HandFingers2', 20), ('HandIndex1', 10), ('HandIndex2', 14)): P.side(s, n, (X, v * k))


def _fam_tempos(t, frac):
    ant = janela(t, 0.0, frac - 0.1) * (1 - janela(t, frac - 0.1, frac + 0.04))
    sol = janela(t, frac - 0.1, frac + 0.04) * (1 - janela(t, 0.76, 1.0))
    atr = janela(t, frac, frac + 0.18) * (1 - janela(t, 0.84, 1.0))
    return ant, sol, atr


def familia_kaira(fam, var):
    """Kaira: fluida, de dança; o tronco gira, os pulsos rolam, manga, cabelo e saia chegam atrasados."""
    a, s, amp = _fam_poses(fam, var); frac = SOLTURA[var]
    gira = FAM_B[fam] == 'gira' and var == 'b'
    def fn(t):
        ant, sol, atr = _fam_tempos(t, frac)
        onda = math.sin(TAU * t * (1.5 if var == 'a' else 2.0)) * (ant + sol) * 0.5   # o balanço da dança
        P = _kaira_base(t, atr, sleeve=(8 * ant - 10 * atr, 8 * ant - 10 * atr))
        for lado, sd in (('D', -1), ('E', 1)):
            x, y, z, fo, ha = _mix(a, s, ant, sol, lado)
            z += (14 * math.sin(TAU * t * 2) * (ant + sol)) if gira else 0
            # na Kaira, Y positivo abaixa o braço (base_arms desce 38° da A-pose): para abrir, Y negativo
            P.side(sd, 'Arm', (Y, -(y * amp if var == 'b' else y) * 1.2), (X, x * 1.1), (Z, z))
            P.side(sd, 'ForeArm', (X, fo)); P.side(sd, 'Hand', (X, ha), (Z, 18 * onda * (1 if lado == 'D' else -1)))
            _dedos_fam(P, sd, s['dedos'].get(lado), sol); _dedos_fam(P, sd, a['dedos'].get(lado), ant)
        tx = a['tr'][0] * ant + s['tr'][0] * sol; tz = a['tr'][1] * ant + s['tr'][1] * sol + 6 * onda
        P.add('Hips', (Z, tz * 0.5)); P.add('Spine1', (X, tx * 0.6), (Z, tz * 0.6)); P.add('Spine2', (X, tx * 0.4), (Z, tz * 0.4))
        P.add('Head', (X, a['cab'][0] * ant + s['cab'][0] * sol), (Z, a['cab'][1] * ant + s['cab'][1] * sol))
        q = a['qu'] * ant + s['qu'] * sol
        P.move('Hips', (0, 0, -q))
        if q > 0.001:
            for sd in (1, -1): P.side(sd, 'UpLeg', (X, -260 * q)); P.side(sd, 'Leg', (X, 420 * q)); P.side(sd, 'Foot', (X, -160 * q))
        _kaira_tecido(P, t, atr, back=-6 * ant + 8 * sol * (1 if var == 'b' else 0.5))
        return P
    quadros = (QUADROS_DISCRETA if fam == 'discreta' else QUADROS)[var]
    return ('kaira_fam_%s_%s' % (fam, var), fn, quadros, frac, 'tronco')


def familia_guy(fam, var):
    """Guy: firme, simétrico e curto; mão no peito, símbolo erguido, olhar para cima. Pequeno, grande na convicção."""
    a, s, amp = _fam_poses(fam, var); frac = SOLTURA[var]
    gira = FAM_B[fam] == 'gira' and var == 'b'
    def fn(t):
        G, P = _guy(None)
        ant, sol, atr = _fam_tempos(t, frac)
        L = _mix(a, s, ant, sol, 'E'); R = _mix(a, s, ant, sol, 'D')
        if gira: R[2] += 10 * math.sin(TAU * t * 2) * (ant + sol); L[2] += 10 * math.sin(TAU * t * 2) * (ant + sol)
        G.arms(P, low=0, swing=(-3 + L[0], -3 + R[0]), elbow=(-16 + L[3], -16 + R[3]), out=(2 + L[1], 2 + R[1]), hand=(-4 + L[4], -4 + R[4]))
        P.side(1, 'Arm', (Z, L[2])); P.side(-1, 'Arm', (Z, R[2]))
        for lado, sd in (('D', -1), ('E', 1)):
            _dedos_fam(P, sd, s['dedos'].get(lado), sol, guy=True); _dedos_fam(P, sd, a['dedos'].get(lado), ant, guy=True)
        tx = a['tr'][0] * ant + s['tr'][0] * sol; tz = (a['tr'][1] * ant + s['tr'][1] * sol) * 0.6   # menos giro que a Kaira
        P.add('Spine1', (X, tx * 0.6), (Z, tz * 0.6)); P.add('Spine2', (X, tx * 0.4), (Z, tz * 0.4))
        P.add('Head', (X, a['cab'][0] * ant + s['cab'][0] * sol - 4 * sol), (Z, (a['cab'][1] * ant + s['cab'][1] * sol) * 0.6))   # olha um pouco para cima
        q = a['qu'] * ant + s['qu'] * sol
        P.move('Hips', (0, 0, -q * 0.7))
        if q > 0.001:
            for sd in (1, -1): P.side(sd, 'UpLeg', (X, -200 * q)); P.side(sd, 'Leg', (X, 330 * q)); P.side(sd, 'Foot', (X, -130 * q))
        G.hair(P, t, base=2 * sol, amp=1.5, freq=1, lag=0.15); G.hood(P, t, base=1.5 * sol, amp=1.0)
        G.robe(P, f=3 * sol + 2 * atr, b=2 * atr, wave=2 * atr)
        return P
    quadros = (QUADROS_DISCRETA if fam == 'discreta' else QUADROS)[var]
    return ('guy_fam_%s_%s' % (fam, var), fn, quadros, frac, 'tronco')


def familias(heroi):
    f = familia_kaira if heroi == 'Kaira' else familia_guy
    return [f(fam, var) for fam in FAMILIAS for var in ('a', 'b')]
