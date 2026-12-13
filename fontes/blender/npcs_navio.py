"""Marujos do galeão Albatroz Rubro: nove personagens feitos do zero por script, com esqueleto e animações.

Usa o mesmo construtor dos NPCs de Letarion (fontes/blender/npcs_letarion.py: corpo de peças, rosto pintado,
material 'anime', mesmo esqueleto dos heróis) e acrescenta o que um navio pede:
  chapéus novos: tricórnio (com galão dourado) e lenço de marinheiro amarrado na nuca;
  objetos: caixote no colo (carregador), escova de esfregar o convés;
  animações novas: timao (mãos no leme, corrigindo o rumo), vigiar (mão na testa, olhando o horizonte),
  esfregar (ajoelhado, esfregando o convés), puxar (alando um cabo, braços de cima para baixo).

Personagens:
  tobias      timoneiro: camisa de linho, colete de couro, lenço vermelho, barba cheia
  nilo        vigia: camisa listrada, gorro de lã vermelho
  bento       moço do convés: camisa clara, calça arregaçada, lenço azul, escova
  joca        gajeiro: camisa listrada, lenço vermelho, alando os cabos
  ze          carregador: largo e baixo, gorro verde, caixote
  marta       contramestra: casaca vinho, colete preto, tricórnio marrom, rabo de cavalo
  gaspar      cozinheiro: barrigudo, avental, gorro branco, concha
  aurelio     capitão: casaca azul-marinho de abas, colete, tricórnio preto com galão, barba e bigode, diário de bordo
  otto        intendente: óculos, careca de barba longa, colete verde, caderno
Rodar:   python3 fontes/blender/npcs_navio.py          (todos)
         python3 fontes/blender/npcs_navio.py nilo     (só um)
Saída:   public/assets/characters/npcs/npc_<id>.glb  (+ fontes/blender/npcs/<id>.blend)
"""
import math, os, sys
import bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import npcs_letarion as NL
from npcs_letarion import X, Y, Z, TAU, Pose, respira, bracos_soltos, ease, pilha, tubo, esfera, caixa, anel, lerp_

MARUJOS = {
    'tobias': dict(H=1.78, larg=1.05, cab=1.0, roupa='calca', cor='#e6ddc8', colete='#6a4426', calca='#3a3a48', bota='#2a1e16', pele='#d8a882',
                   cabelo='#3a2a1a', penteado='curto', barba='cheia', chapeu='bandana', chapeu_cor='#a8282a', olhos='#4a3a2a', faixa='#5a3a22',
                   clips=['timao', 'olhar']),
    'nilo': dict(H=1.70, larg=0.95, cab=1.0, roupa='calca', cor='#ffffff', estampa='listras', calca='#2a3a5a', bota='#3a2a1a', pele='#e8c09a',
                 cabelo='#7a4a22', penteado='curto', chapeu='gorro', chapeu_cor='#b02a2a', olhos='#3a5a7a', faixa='#4a3a2a', clips=['vigiar', 'olhar']),
    'bento': dict(H=1.64, larg=0.95, cab=1.05, roupa='calca', cor='#d8ccaa', calca='#6a5a40', bota='#c8956c', pele='#c8956c', cabelo='#2a1e16',
                  penteado='curto', chapeu='bandana', chapeu_cor='#2c4a8a', olhos='#3a2a1a', faixa='#6a4a2a', props=['escova'], clips=['esfregar']),
    'joca': dict(H=1.76, larg=1.0, cab=1.0, roupa='calca', cor='#ffffff', estampa='listras', calca='#3a2a1a', bota='#2a1e16', pele='#b07a54',
                 cabelo='#1a1210', penteado='curto', bigode=True, chapeu='bandana', chapeu_cor='#b8322f', olhos='#2a1e16', faixa='#2a2a2a', clips=['puxar']),
    'ze': dict(H=1.58, larg=1.25, barriga=0.2, cab=1.05, roupa='calca', cor='#a85a3a', calca='#3a3a3a', bota='#2a1e16', pele='#e2b48c', cabelo='#5a3a22',
               penteado='curto', barba='cheia', chapeu='gorro', chapeu_cor='#3a6a3a', olhos='#3a4a2a', faixa='#3a2a1a', props=['caixote'],
               clips=['idle_carregar', 'walk_carregar'], parado='idle_carregar', andar='walk_carregar', carry=True),
    'marta': dict(H=1.72, larg=0.92, cab=1.0, roupa='calca', cor='#7a2a22', colete='#22201e', calca='#2a2a35', bota='#151210', pele='#e8c4a6', cabelo='#2a1a14',
                  penteado='rabo', chapeu='tricornio', chapeu_cor='#5a3a22', mulher=True, olhos='#4a6a3a', faixa='#c8a040', clips=['conversar', 'olhar', 'olhar_ceu']),
    'gaspar': dict(H=1.62, larg=1.15, barriga=0.45, cab=1.05, roupa='tunica', cor='#ece6d6', avental='#d6cfbf', pele='#eac2a0', cabelo='#8a8a8a', penteado='careca',
                   bigode=True, chapeu='gorro', chapeu_cor='#f4f0e8', olhos='#3a3a3a', faixa='#6a4a2a', manga='justa', props=['concha'], clips=['mexer', 'trabalhar']),
    'aurelio': dict(H=1.82, larg=1.05, cab=1.0, roupa='calca', cor='#f2ece0', colete='#1e2f5a', calca='#22222e', bota='#151210', pele='#dcae88', capa='#1a2a52',
                    cabelo='#4a3a2a', penteado='curto', barba='cheia', bigode=True, chapeu='tricornio', chapeu_cor='#141414', galao=True, olhos='#3a4a6a',
                    faixa='#d8b25a', props=['livro'], clips=['ler', 'olhar_ceu', 'olhar']),
    'otto': dict(H=1.70, larg=1.0, cab=1.0, roupa='calca', cor='#d8d0b8', colete='#3a5a3a', calca='#3a3020', bota='#2a1e16', pele='#ecc8a8', cabelo='#cfcfcf',
                 penteado='careca', barba='longa', oculos=True, olhos='#4a4a3a', faixa='#4a3a2a', props=['caderno'], clips=['anotar', 'olhar']),
}
NL.NPCS.update(MARUJOS)

# ---------------------------------------------------------------- chapéus novos (tricórnio e lenço)
_cabeca0 = NL.cabeca
def cabeca(nome, P, m, m_rosto, m_pele, m_cabelo, mt, m_metal):
    ch = P.get('chapeu')
    novo = ch in ('tricornio', 'bandana')
    P2 = dict(P);
    if novo: P2.pop('chapeu', None)
    out = _cabeca0(nome, P2, m, m_rosto, m_pele, m_cabelo, mt, m_metal)
    if not novo: return out
    H, hr, hc = m.H, m.hr, m.hc; rx, ry, rz = hr * 0.95, hr * 0.92, hr
    mc = mt('chapeu', P['chapeu_cor'], double=True)
    if ch == 'tricornio':
        copa = pilha('copa', [(hc + rz * 0.35, rx * 1.1, ry * 1.1, 0), (hc + rz * 0.85, rx * 1.02, ry * 1.02, 0), (hc + rz * 1.12, rx * 0.8, ry * 0.8, 0), (hc + rz * 1.18, 0.003, 0.003, 0)], N=16, caps=(False, False))
        lib.set_material(copa, mc); out.append((copa, 'Head'))
        # aba virada para cima em três pontas (uma na frente)
        bm = bmesh.new(); N = 36; Rin, Rout = rx * 1.05, rx * 1.85
        vin, vout, vtop = [], [], []
        for k in range(N):
            a = 2 * math.pi * k / N
            ponta = max(0.0, math.cos(3 * (a + math.pi / 2))) ** 3      # três pontas (frente = -y)
            R = Rout * (0.82 + 0.3 * ponta)
            vin.append(bm.verts.new((math.cos(a) * Rin, math.sin(a) * Rin * ry / rx, hc + rz * 0.38)))
            vout.append(bm.verts.new((math.cos(a) * R, math.sin(a) * R * ry / rx, hc + rz * (0.45 + 0.55 * (1 - ponta)))))
        for k in range(N):
            k2 = (k + 1) % N; bm.faces.new((vin[k], vin[k2], vout[k2], vout[k]))
        me = bpy.data.meshes.new('aba'); bm.to_mesh(me); bm.free()
        aba = lib.link(bpy.data.objects.new('aba', me)); lib.set_material(aba, mc); out.append((aba, 'Head'))
        if P.get('galao'):
            g = anel('galao', (0, 0, hc + rz * 0.45), rx * 1.12, hr * 0.035, seg=24, tseg=4); g.scale = (1, ry / rx, 1); lib.activate(g); bpy.ops.object.transform_apply(scale=True)
            lib.set_material(g, mt('ouro', '#d8b25a', spec=0.9)); out.append((g, 'Head'))
    else:   # lenço: casca justa no alto da cabeça, nó e pontas na nuca
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * rx * 1.08, v.co.y * ry * 1.08, v.co.z * rz * 1.08 + hc))
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().z - hc) / rz < 0.05 or ((f.calc_center_median().y < -ry * 0.55) and (f.calc_center_median().z - hc) / rz < 0.35)], context='FACES')
        me = bpy.data.meshes.new('lenco'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        l = lib.link(bpy.data.objects.new('lenco', me)); lib.set_material(l, mc); out.append((l, 'Head'))
        no = esfera('no', (0, ry * 1.02, hc + rz * 0.15), hr * 0.16, 8, 6); lib.set_material(no, mc); out.append((no, 'Head'))
        for s in (-1, 1):
            pt = tubo(f'ponta{s}', [(s * rx * 0.08, ry * 1.05, hc + rz * 0.12), (s * rx * 0.22, ry * 1.25, hc - rz * 0.45)], [hr * 0.12, hr * 0.04], N=6)
            lib.set_material(pt, mc); out.append((pt, ['Head', 'Neck']))
    return out
NL.cabeca = cabeca

# ---------------------------------------------------------------- objetos novos
_objeto0 = NL.objeto
def objeto(pr, P, m, mt, m_madeira, m_metal):
    if pr not in ('escova', 'caixote'): return _objeto0(pr, P, m, mt, m_madeira, m_metal)
    H = m.H; out = []
    R_ = NL.side(m.Hd, -1)
    if pr == 'escova':
        b = caixa('escova', R_ + Vector((0.0, -0.02, -0.06)), (0.12, 0.26, 0.06)); lib.set_material(b, m_madeira)
        c = caixa('cerdas', R_ + Vector((0.0, -0.02, -0.11)), (0.11, 0.24, 0.04)); lib.set_material(c, mt('cerdas', '#c8b070'))
        out += [(b, 'RightHand'), (c, 'RightHand')]
    if pr == 'caixote':
        bx = caixa('caixote', (0.0, -H * 0.2, m.waist + H * 0.05), (0.42, 0.34, 0.3)); lib.set_material(bx, mt('caixote', '#9a7a4e'))
        for dz in (-0.12, 0.12):
            r = caixa('ripa', (0.0, -H * 0.2 - 0.172, m.waist + H * 0.05 + dz), (0.44, 0.012, 0.05)); lib.set_material(r, m_madeira); out.append((r, ['Spine1']))
        out.append((bx, ['Spine1']))
    return out
NL.objeto = objeto

# ---------------------------------------------------------------- animações novas
def pose_timao(t):
    P = respira(Pose(), t, 0.7, cab=False)
    g = math.sin(TAU * t) * 5          # corrige o rumo: as mãos giram a roda um pouco para cá e para lá
    P.side(1, 'Arm', (X, -52 + g), (Y, 14)); P.side(1, 'ForeArm', (X, -58 - g * 0.6))
    P.side(-1, 'Arm', (X, -52 - g), (Y, 14)); P.side(-1, 'ForeArm', (X, -58 + g * 0.6))
    P.add('Spine1', (X, 4), (Z, g * 0.5)); P.add('Head', (X, -4), (Z, 10 * math.sin(TAU * t * 0.5)))
    return P
def pose_vigiar(t):
    P = respira(Pose(), t, 0.6, cab=False)
    P.side(-1, 'Arm', (X, -128), (Y, 32)); P.side(-1, 'ForeArm', (X, -98)); P.side(-1, 'Hand', (X, 20))      # mão na testa
    P.side(1, 'Arm', (X, 8), (Y, 6)); P.side(1, 'ForeArm', (X, -18))
    P.add('Spine2', (X, -4)); P.add('Head', (X, -6), (Z, 28 * math.sin(TAU * t)))                              # vira a cabeça varrendo o horizonte
    P.add('Hips', (Z, 6 * math.sin(TAU * t)))
    return P
def pose_esfregar(t):
    P = Pose()
    s = math.sin(TAU * t * 2)
    P.move('Hips', (0, 0.06, -0.42))
    P.side(1, 'UpLeg', (X, -95)); P.side(1, 'Leg', (X, 105)); P.side(1, 'Foot', (X, -10))         # um joelho dobrado à frente
    P.side(-1, 'UpLeg', (X, -8)); P.side(-1, 'Leg', (X, 118)); P.side(-1, 'Foot', (X, 50))         # o outro no chão
    P.add('Spine', (X, 22)); P.add('Spine1', (X, 18), (Z, 4 * s)); P.add('Spine2', (X, 10)); P.add('Head', (X, 14))
    P.side(-1, 'Arm', (X, -62 + 16 * s), (Y, 12)); P.side(-1, 'ForeArm', (X, -18 - 10 * s))
    P.side(1, 'Arm', (X, -40 - 6 * s), (Y, 16)); P.side(1, 'ForeArm', (X, -30))
    return P
def pose_puxar(t):
    P = Pose()
    k = ease((math.sin(TAU * t) + 1) / 2)         # 0 = braços em cima segurando; 1 = puxou até o peito
    P.move('Hips', (0, 0.02 * k, -0.05 * k))
    for s in (1, -1):
        P.side(s, 'Arm', (X, -150 + 105 * k), (Y, 10 - 4 * k)); P.side(s, 'ForeArm', (X, -20 - 70 * k))
        P.side(s, 'UpLeg', (X, -10 * k)); P.side(s, 'Leg', (X, 14 * k))
    P.add('Spine', (X, -8 * k)); P.add('Spine1', (X, -6 * k)); P.add('Head', (X, -10 + 6 * k))
    return P

def animar(arm, P):
    bpy.context.scene.render.fps = 30
    robe = P['roupa'] == 'tunica'; corc = P.get('corcunda', 0); heavy = P['H'] < 1.45
    stride = 15 if robe else (20 if heavy else 24)
    fns = {
        'idle': (lambda t: NL.pose_idle(t, corc), 90),
        'walk': (lambda t: NL.pose_walk(t, stride, robe, corc=corc, heavy=heavy), 30 if not heavy else 24),
        'olhar': (lambda t: NL.pose_olhar(t, corc), 120), 'olhar_ceu': (NL.pose_olhar_ceu, 120),
        'ler': (lambda t: NL.pose_ler(t, corc), 180), 'anotar': (NL.pose_anotar, 60),
        'conversar': (NL.pose_conversar, 120), 'mexer': (NL.pose_mexer, 60), 'trabalhar': (NL.pose_trabalhar, 60),
        'idle_carregar': (NL.pose_idle_carregar, 90), 'walk_carregar': (lambda t: NL.pose_walk(t, 20, False, carry=True, heavy=True), 26),
        'timao': (pose_timao, 150), 'vigiar': (pose_vigiar, 240), 'esfregar': (pose_esfregar, 60), 'puxar': (pose_puxar, 50),
    }
    nomes = ['idle', 'walk'] + [c for c in P.get('clips', []) if c not in ('idle', 'walk')]
    for n in nomes:
        fn, fr = fns[n]; NL.bake(arm, n, fn, fr, segura=P.get('segura'))
    return nomes
NL.animar = animar

if __name__ == '__main__':
    ids = [a for a in sys.argv[1:] if a in MARUJOS] or list(MARUJOS)
    print(NL.main(ids))
