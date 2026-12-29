"""Etapa 4 da Kaira com asas (passo 1.5 das magias): gestos das magias com as asas como parte do gesto.

O .blend do rig da Kaira com asas não está neste PC (ver kaira_asas_3_cor.py), então os gestos são gravados sobre o
esqueleto lido do próprio GLB do jogo. O teste de ida e volta (importar e exportar) deu os 46 nós com a mesma
rotação, posição e escala, então as animações exportadas daqui servem no modelo do jogo sem mudança.
As poses usam as mesmas peças do rig original (kaira_asas_2_rig.py: wings, float_body, stroke, Pose), em eixos do
esqueleto, por isso valem com qualquer rolagem dos ossos.

Saída: public/assets/characters/kaira/char_kaira_asas_gestos.glb e os clipes em public/assets/magias/gestos.json.
Rodar: python3 fontes/blender/kaira_asas_4_gestos.py
"""
import math, os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import heroi_v2 as H
from heroi_v2 import X, Y, Z
import kaira_asas_2_rig as KA
import gestos as GE

ROOT = H.ROOT
GLB = os.path.join(ROOT, 'public', 'assets', 'characters', 'kaira', 'char_kaira_asas.glb')
OUT = os.path.join(ROOT, 'public', 'assets', 'characters', 'kaira')
TAU = 2 * math.pi
j = GE.janela


class PoseAsas(KA.Pose):
    """a Pose do rig com asas, com side() como nas outras (Y e Z trocam de sinal à direita)."""
    def side(self, s, bone, *rots):
        return self.add(('Left' if s > 0 else 'Right') + bone, *[(ax, d * (s if ax != X else 1)) for ax, d in rots])


def _base(arm, t, amp=1.0):
    """pairando, como no fly_idle (duas batidas por ciclo), mas sem as asas: elas vêm do gesto."""
    P = PoseAsas(arm)
    KA.float_body(P, t, amp)
    P.add('Hips', (X, 3)); P.add('Head', (X, -3))
    for side, sg in (('Left', 1), ('Right', -1)):
        P.add(side + 'UpLeg', (X, -5), (Y, -sg * 2)); P.add(side + 'Leg', (X, 12)); P.add(side + 'Foot', (X, 18))
    return P


def asas_projetar(arm, t):
    """lançar à frente com as asas (projéteis): as asas sobem e vão para trás armando junto com o braço direito,
    e descem de uma vez para a frente no arremesso, empurrando o corpo; o braço estica à frente."""
    arma = j(t, 0.0, 0.38) * (1 - j(t, 0.46, 0.54))
    lanca = j(t, 0.46, 0.54) * (1 - j(t, 0.8, 1.0))
    bat = math.sin(TAU * 2 * t) * (1 - arma) * (1 - lanca)      # batida de pairar fora do gesto
    P = _base(arm, t)
    KA.wings(P, flap=6 + 18 * bat - 26 * arma + 46 * lanca, sweep=4 + 30 * arma - 18 * lanca, tip=-6 - 18 * arma + 30 * lanca, low=-2 - 10 * arma + 16 * lanca)
    P.add('RightArm', (X, 30 * arma - 95 * lanca), (Z, 10 * arma + 20 * lanca)); P.add('RightForeArm', (X, -70 * arma - 4 * lanca))
    P.add('LeftArm', (X, -20 * arma + 20 * lanca), (Y, -10 * lanca)); P.add('LeftForeArm', (X, -30 * arma))
    P.add('Spine', (X, -6 * arma + 8 * lanca), (Z, -8 * arma + 6 * lanca)); P.add('Spine2', (X, -5 * arma + 6 * lanca), (Z, -6 * arma + 5 * lanca))
    P.add('Head', (X, -4 * arma + 3 * lanca))
    P.move((0, -0.08 * lanca, 0.05 * arma - 0.04 * lanca))
    return P


def asas_varrer(arm, t):
    """cones e linhas com as asas abertas: as asas se abrem por inteiro (bem largas), o corpo gira e o braço
    direito varre da esquerda para a direita."""
    abre = j(t, 0.0, 0.36) * (1 - j(t, 0.84, 1.0))
    varre = j(t, 0.46, 0.62)
    solta = j(t, 0.46, 0.54) * (1 - j(t, 0.84, 1.0))
    P = _base(arm, t)
    KA.wings(P, flap=6 - 30 * abre + 10 * solta, sweep=4 - 20 * abre, tip=-6 - 20 * abre, low=-2 - 12 * abre)
    P.add('RightArm', (X, -70 * abre), (Z, (40 - 80 * varre) * abre)); P.add('RightForeArm', (X, -20 * abre))
    P.add('LeftArm', (X, -30 * abre), (Y, -30 * abre)); P.add('LeftForeArm', (X, -20 * abre))
    P.add('Spine', (Z, (10 - 20 * varre) * abre)); P.add('Spine2', (Z, (8 - 16 * varre) * abre)); P.add('Head', (Z, (6 - 12 * varre) * abre))
    return P


def asas_erguer(arm, t):
    """áreas que vêm de cima: as asas sobem juntas acima da cabeça com os dois braços (o halo cresce) e descem de
    uma vez, palmas para baixo; o corpo afunda no ar com a batida."""
    sobe = j(t, 0.0, 0.44) * (1 - j(t, 0.5, 0.57))
    desce = j(t, 0.5, 0.57) * (1 - j(t, 0.84, 1.0))
    P = _base(arm, t)
    KA.wings(P, flap=6 - 50 * sobe + 52 * desce, sweep=4 + 10 * sobe, tip=-6 - 30 * sobe + 34 * desce, low=-2 - 16 * sobe + 18 * desce)
    for s in (1, -1):
        P.side(s, 'Arm', (X, -150 * sobe - 55 * desce), (Z, -14 * sobe + 24 * desce)); P.side(s, 'ForeArm', (X, -20 * sobe - 8 * desce))
        P.side(s, 'Hand', (X, -30 * desce))
    P.add('Spine', (X, -6 * sobe + 8 * desce)); P.add('Spine2', (X, -5 * sobe + 6 * desce)); P.add('Head', (X, -12 * sobe + 6 * desce))
    P.s['Halo'] = 1.0 + 0.35 * sobe
    P.move((0, 0, 0.06 * sobe - 0.1 * desce))
    return P


def gravar(arm, lista):
    ad = arm.animation_data or arm.animation_data_create()
    for tr in list(ad.nla_tracks): ad.nla_tracks.remove(tr)
    ad.action = None
    bpy.context.scene.render.fps = H.FPS
    meta = {}
    for nome, fn, quadros, frac in lista:
        assert 0.45 <= frac <= 0.65
        KA.bake(arm, nome, fn, quadros, loop=False)
        dur = quadros / H.FPS; meta[nome] = {'soltar': round(dur * frac, 3), 'dur': round(dur, 3), 'camada': 'tronco'}
    for o in bpy.context.scene.objects: o.select_set(o == arm)
    bpy.context.view_layer.objects.active = arm
    saida = os.path.join(OUT, 'char_kaira_asas_gestos.glb')
    bpy.ops.export_scene.gltf(filepath=saida, export_format='GLB', use_selection=True, export_extras=False,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_optimize_animation_size=True, export_optimize_animation_keep_anim_armature=False,
        export_skins=False, export_def_bones=False, export_materials='NONE')
    import json
    g = json.load(open(GE.JSON, encoding='utf8'))
    g['Kaira_Asas']['clipes'].update(meta)
    json.dump(g, open(GE.JSON, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('gestos Kaira_Asas', meta, os.path.getsize(saida), 'bytes')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    arm = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    gravar(arm, [('asas_projetar', asas_projetar, 48, 0.5), ('asas_varrer', asas_varrer, 48, 0.5), ('asas_erguer', asas_erguer, 54, 0.53)])


if __name__ == '__main__':
    main()
