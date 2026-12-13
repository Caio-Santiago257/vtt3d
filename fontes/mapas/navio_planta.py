"""Planta do navio (galeão de três conveses), compartilhada pelo gerador do mapa e pelo script do Blender.

Coordenadas do navio: u = ao longo do casco (+ = proa), v = de lado (+ = boreste/estibordo, - = bombordo).
No mundo do jogo: x = XC + u, z = Z do convés + v. Unidades do jogo (1 unidade = 0,75 m; 1 quadrado = 2 unidades).

Os três conveses ficam em lugares diferentes do mapa (o relevo do jogo só tem uma altura por ponto):
  A  convés principal   o navio de verdade, no mar (tombadilho na popa, castelo na proa, cintura com os canhões)
  B  convés inferior    cabine do capitão, corredor dos oficiais, bateria de canhões com as mesas da tripulação, cozinha
  C  porão              paiol de pólvora, prisão, despensa, carga, beliches dos marujos, bomba e barris de água
B e C ficam 30 unidades abaixo do mar, escondidos; escadas e escotilhas levam de um convés ao outro (passagens).
"""
import math

G = 2.0; M = 4 / 3
SQ = 72; SIZE = SQ * G          # mapa 72 x 72 quadrados (144 unidades)
EXT = 30; RES = 1.0             # o relevo passa 30 unidades da borda do mapa
XC = 68.0                       # u = 0 (meia-nau) em x = 68
SEA = -30.0                     # fundo (e piso de B e C)

DK, QD, FC = 3.6, 6.8, 6.6      # cintura, tombadilho e castelo de proa (altura do piso)
NIVEIS = {
    'A': dict(z=44.0, y=DK, nome='Convés principal'),
    'B': dict(z=86.0, y=SEA, teto=3.2, nome='Convés inferior'),
    'C': dict(z=116.0, y=SEA, teto=3.4, nome='Porão'),
}
# regiões de cada convés no mapa (x0, z0, x1, z1): o jogo esconde os outros conveses e o mar quando a câmera está em B ou C
REGIOES = {'A': [0, 0, SIZE, 65], 'B': [0, 65, SIZE, 101], 'C': [0, 101, SIZE, SIZE]}
U_POPA, U_PROA = -27.0, 26.0     # painel de popa e roda de proa (na altura do convés)
U_GURUPES = 38.0                 # ponta do gurupés

def sstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def hw(u):
    """meia boca do casco na altura do convés principal (face de fora da amurada)"""
    if u < U_POPA - 1e-6 or u > U_PROA: return 0.0
    if u < -14: return 5.4 + 1.6 * sstep((u - U_POPA) / 13)
    if u <= 6: return 7.0
    t = (u - 6) / (U_PROA - 6)
    return 7.0 * max(0.0, 1 - t ** 2.0) ** 0.55
def hw_agua(u):
    """meia boca na linha d'água: o galeão é mais largo embaixo (o costado recolhe para dentro em cima)"""
    if u < U_POPA + 0.5 or u > U_PROA - 1.5: return max(0.0, hw(u) * 0.9)
    return hw(u) + 0.45 * min(1.0, (u - U_POPA) / 3) * min(1.0, (U_PROA - 1.5 - u) / 6)
def hwB(u): return max(0.0, hw(u) + 0.25 - 0.55)        # parede de dentro do convés inferior (fica mais embaixo, o casco é mais largo)
def hwC(u): return max(0.0, hw(u) * 0.88 - 0.55)        # porão: o fundo do casco estreita
B_U0, B_U1 = -27.0, 23.0
C_U0, C_U1 = -24.0, 21.0

def W(nivel, u, v):
    return (XC + u, NIVEIS[nivel]['z'] + v)

# ---------------------------------------------------------------- alturas do piso (A tem tombadilho, castelo e escadas)
RAMPA_TOMB = (-12.0, -8.0)     # u: topo (QD) -> pé (DK); |v| >= 4
RAMPA_CAST = (10.0, 14.0)      # u: pé (DK) -> topo (FC)
def piso_A(u, v):
    if u < U_POPA + 0.6 or u > U_PROA or abs(v) > hw(u) - 0.15: return None   # o vão do relevo fica por dentro do casco
    if u <= -12: return QD
    if u >= 14: return FC
    if abs(v) >= 3.5:
        if RAMPA_TOMB[0] < u < RAMPA_TOMB[1]: return QD - (u - RAMPA_TOMB[0]) * (QD - DK) / (RAMPA_TOMB[1] - RAMPA_TOMB[0])
        if RAMPA_CAST[0] < u < RAMPA_CAST[1]: return DK + (u - RAMPA_CAST[0]) * (FC - DK) / (RAMPA_CAST[1] - RAMPA_CAST[0])
    return DK

# ---------------------------------------------------------------- canhões (os interativos)
# p: onde fica o artilheiro (u, v); boca: de onde sai a bala (mundo); ry: direção do tiro; arco: meio ângulo (graus)
def _canhoes():
    out = []
    lado = lambda s: 'boreste' if s > 0 else 'bombordo'
    k = 0
    for i, u in enumerate((-5.0, -1.0, 3.0, 7.0)):          # cintura do convés principal: 4 de cada lado
        for s in (1, -1):
            k += 1
            out.append(dict(id=f'A{k}', nivel='A', u=u, v=s * (hw(u) - 0.35 - 1.55), ry=0.0 if s > 0 else math.pi, arco=35,
                            nome=f'Canhão {i + 1} de {lado(s)} (convés principal)', operador=(u, s * 3.35),
                            boca=(XC + u, DK + 1.05, NIVEIS['A']['z'] + s * (hw(u) + 0.75))))
    for s in (1, -1):                                         # caçadores de popa (atiram para trás)
        k += 1
        out.append(dict(id=f'A{k}', nivel='A', u=-25.2, v=s * 2.9, ry=-math.pi / 2, arco=30, nome=f'Caçador de popa de {lado(s)} (tombadilho)',
                        operador=(-23.4, s * 2.9), boca=(XC + U_POPA - 1.0, QD + 1.0, NIVEIS['A']['z'] + s * 2.9)))
    for i, u in enumerate((-3.5, 1.5, 6.5)):                  # bateria do convés inferior: as balas saem pelas portinholas do casco
        for s in (1, -1):
            k += 1
            out.append(dict(id=f'B{k}', nivel='B', u=u, v=s * (hwB(u) - 1.5), ry=0.0 if s > 0 else math.pi, arco=30,
                            nome=f'Canhão {i + 1} de {lado(s)} (bateria do convés inferior)', operador=(u, s * (hwB(u) - 3.25)),
                            boca=(XC + u, 1.45, NIVEIS['A']['z'] + s * (hw_agua(u) + 0.7))))
    return out
CANHOES = _canhoes()
CANHAO = dict(nome='Canhão (Guia do Mestre 2024)', ca=19, pv=75, bonus=6, dano='8d10', media=44, tipo='contundente', alcance=[180, 720])

# ---------------------------------------------------------------- passagens (escadas, escotilhas e portas entre os conveses)
# (nível, u, v, raio) -> (nível, u, v, direção para onde olha, em graus: 0 = proa)
PASSAGENS = [
    dict(de=('A', -10.6, 0.0, 1.7), para=('B', -10.2, -0.6, 180), nome='Porta do tombadilho: corredor dos oficiais e cabine do capitão', icone='⬇', custo=3),
    dict(de=('B', -10.4, 0.4, 1.3), para=('A', -10.0, 0.0, 0), nome='Subir ao convés principal (porta do tombadilho)', icone='⬆', custo=3),
    dict(de=('A', -2.5, 0.0, 2.5), para=('B', -0.2, 1.9, 0), nome='Escotilha grande: descer à bateria do convés inferior', icone='⬇', custo=3),
    dict(de=('B', -0.4, 0.0, 1.6), para=('A', 0.0, 2.0, 0), nome='Subir ao convés principal (escotilha grande)', icone='⬆', custo=3),
    dict(de=('A', 12.6, 0.0, 1.6), para=('B', 17.2, -1.9, 180), nome='Porta do castelo de proa: descer à cozinha', icone='⬇', custo=3),
    dict(de=('B', 18.4, -1.6, 1.4), para=('A', 11.9, 0.0, 180), nome='Subir ao convés principal (castelo de proa)', icone='⬆', custo=3),
    dict(de=('B', 9.0, 0.0, 2.1), para=('C', 10.7, 1.3, 180), nome='Escotilha de proa: descer ao porão', icone='⬇', custo=4.5),
    dict(de=('C', 9.0, 0.0, 1.9), para=('B', 10.8, 1.5, 180), nome='Subir à bateria do convés inferior', icone='⬆', custo=4.5),
]

# ---------------------------------------------------------------- paredes (colisão) por nível, em (u, v); top = altura acima do piso do nível
def _poly_casco(f, u0, u1, passo=1.0):
    us = []; u = u0
    while u < u1 - 1e-6: us.append(u); u += passo
    us.append(u1)
    return [(u, f(u)) for u in us]
def paredes():
    """lista de (nivel, u1, v1, u2, v2, top_absoluto)"""
    S = []
    # ---- A: amuradas (o voo passa por cima), popa, frentes do tombadilho e do castelo, corrimãos das escadas
    def amurada(u0, u1, alt):
        pts = _poly_casco(lambda u: hw(u) - 0.35, u0, u1, 1.0)
        for s in (1, -1):
            for (a, b), (c, d) in zip(pts, pts[1:]):
                top = (QD if c <= -12 else FC if a >= 14 else DK) + alt
                S.append(('A', a, s * b, c, s * d, top))
    amurada(U_POPA + 0.35, U_PROA - 0.6, 1.3)
    S.append(('A', U_POPA + 0.35, -(hw(U_POPA + 0.35) - 0.35), U_POPA + 0.35, hw(U_POPA + 0.35) - 0.35, QD + 1.3))  # grade da popa
    S.append(('A', U_PROA - 0.6, -0.3, U_PROA - 0.6, 0.3, FC + 1.3))
    S.append(('A', -11.5, -3.5, -11.5, 3.5, QD + 1.2))    # frente do tombadilho (parede da cabine + balaustrada)
    S.append(('A', 13.5, -3.5, 13.5, 3.5, FC + 1.2))      # frente do castelo de proa
    for s in (1, -1):
        S.append(('A', -11.5, s * 3.5, -8.0, s * 3.5, QD + 1.2))   # corrimão da escada do tombadilho
        S.append(('A', 10.0, s * 3.5, 13.5, s * 3.5, FC + 1.2))    # corrimão da escada do castelo
    # ---- B: costado, popa (janelas), proa, anteparas e cabines
    yB = NIVEIS['B']['y']; T = yB + 99
    pts = _poly_casco(hwB, B_U0 + 0.3, B_U1, 1.0)
    for s in (1, -1):
        for (a, b), (c, d) in zip(pts, pts[1:]): S.append(('B', a, s * b, c, s * d, T))
    S.append(('B', B_U0 + 0.3, -hwB(B_U0 + 0.3), B_U0 + 0.3, hwB(B_U0 + 0.3), T))
    S.append(('B', B_U1, -hwB(B_U1), B_U1, hwB(B_U1), T))
    # antepara da cabine do capitão (porta de -1,1 a 0,3)
    S.append(('B', -13.5, -hwB(-13.5), -13.5, -1.1, T)); S.append(('B', -13.5, 0.3, -13.5, hwB(-13.5), T))
    # corredor dos oficiais: paredes em v = ±1,6 com portas, divisórias em u = -9,6 e frente em u = -6
    for s in (1, -1):
        S.append(('B', -13.5, s * 1.6, -11.3, s * 1.6, T)); S.append(('B', -9.9, s * 1.6, -7.7, s * 1.6, T)); S.append(('B', -6.3, s * 1.6, -6.0, s * 1.6, T))
        S.append(('B', -9.6, s * 1.6, -9.6, s * hwB(-9.6), T)); S.append(('B', -6.0, s * 1.6, -6.0, s * hwB(-6.0), T))
    # antepara da cozinha (porta em |v| < 0,8)
    S.append(('B', 12.0, -hwB(12.0), 12.0, -0.8, T)); S.append(('B', 12.0, 0.8, 12.0, hwB(12.0), T))
    # ---- C: costado, anteparas do paiol e da prisão
    yC = NIVEIS['C']['y']; T = yC + 99
    pts = _poly_casco(hwC, C_U0, C_U1, 1.0)
    for s in (1, -1):
        for (a, b), (c, d) in zip(pts, pts[1:]): S.append(('C', a, s * b, c, s * d, T))
    S.append(('C', C_U0, -hwC(C_U0), C_U0, hwC(C_U0), T)); S.append(('C', C_U1, -hwC(C_U1), C_U1, hwC(C_U1), T))
    S.append(('C', -16.0, -hwC(-16.0), -16.0, -0.7, T)); S.append(('C', -16.0, 0.7, -16.0, hwC(-16.0), T))   # paiol de pólvora
    S.append(('C', -16.0, -1.3, -10.0, -1.3, T)); S.append(('C', -10.0, -1.3, -10.0, -hwC(-10.0), T))       # grades da prisão
    return S

# ---------------------------------------------------------------- móveis e objetos (o Blender modela; o gerador tira a colisão)
# cada um: t (tipo), n (nível), u, v, a (graus; 0 = a frente do objeto olha para a proa), mais parâmetros;
# col: ('c', r) círculo | ('r', meio_comprimento_u, meia_largura_v, altura) retângulo alinhado ao objeto
def moveis():
    F = []
    add = lambda t, n, u, v, a=0.0, col=None, **kw: F.append(dict(t=t, n=n, u=u, v=v, a=a, col=col, **kw))
    # ===================== A: convés principal
    for c in CANHOES:
        if c['nivel'] != 'A': continue
        add('canhao', 'A', c['u'], c['v'], math.degrees(c['ry']) - 90 if abs(c['ry']) < 3 else 90, col=('r', 0.75, 1.25, 1.2), id=c['id'], conves='A')
    add('mastro', 'A', 2.0, 0.0, col=('c', 1.45), alt=34.0, r=0.62, nome='grande', malagueta=1.35)
    add('mastro', 'A', 17.5, 0.0, col=('c', 1.2), alt=29.0, r=0.55, nome='traquete', malagueta=1.1)
    add('mastro', 'A', -21.0, 0.0, col=('c', 1.05), alt=22.0, r=0.45, nome='mezena', malagueta=0.95)
    add('escotilha', 'A', -2.5, 0.0, col=('r', 1.35, 1.75, 0.5), w=2.4, d=3.4, escada=True)
    add('escotilha', 'A', 12.0, 0.0, col=None, w=1.6, d=1.6, grade=True)
    add('escotilha', 'A', -15.0, 2.6, col=None, w=1.4, d=1.2, grade=True)
    add('cabrestante', 'A', -7.6, 0.0, col=('c', 1.05))
    add('escaler', 'A', 7.6, 0.0, col=('r', 1.2, 2.9, 1.5))
    add('timao', 'A', -17.0, 0.0, col=('c', 0.85))
    add('bitacula', 'A', -15.3, 0.0, col=('c', 0.45))
    add('claraboia', 'A', -24.4, 0.0, col=('r', 0.85, 0.75, 0.7))
    add('sino', 'A', 14.35, 0.0, col=('c', 0.45))
    add('chamine', 'A', 16.0, 2.7, col=('c', 0.5))
    add('molinete', 'A', 21.2, 0.0, col=('r', 1.7, 0.5, 1.0))
    for s in (1, -1):
        add('barril', 'A', 12.6, s * 2.3, col=('c', 0.55))
        add('barril', 'A', 12.4, s * 1.45, col=('c', 0.55), r=0.4, h=0.95)
        add('rolo_corda', 'A', -9.5, s * 2.7)
        add('rolo_corda', 'A', 9.2, s * 2.9)
        add('caixote', 'A', -19.2, s * 3.9, s * 12, col=('c', 0.7))
        add('bau', 'A', -26.0, s * 1.0, 0, col=('r', 0.7, 0.4, 0.8))
        add('balas', 'A', -2.9, s * 3.3, col=('c', 0.45))
        add('balas', 'A', 5.1, s * 3.3, col=('c', 0.45))
        add('banco_amurada', 'A', -20.5, s * (hw(-20.5) - 0.75), 90 if s > 0 else -90, col=('r', 1.6, 0.35, 0.6))
    # ===================== B: convés inferior
    for c in CANHOES:
        if c['nivel'] != 'B': continue
        add('canhao', 'B', c['u'], c['v'], -90 if c['v'] > 0 else 90, col=('r', 0.75, 1.25, 1.2), id=c['id'], conves='B')
    for nome, u, r in (('grande', 2.0, 0.7), ('traquete', 17.5, 0.6), ('mezena', -21.0, 0.52)):
        add('mastro_baixo', 'B', u, 0.0, col=('c', r + 0.1), r=r)
    # escadas: grande (sobe para a escotilha), de ré (porta do tombadilho), de proa (castelo)
    add('escada', 'B', -2.5, 0.0, 180, col=('r', 0.95, 1.7, 3.2), larg=1.6, comp=3.4)
    add('escada', 'B', -12.35, 1.05, 0, col=('r', 0.5, 0.95, 3.2), larg=0.9, comp=1.9)
    add('escada', 'B', 19.3, -1.6, 0, col=('r', 0.7, 0.65, 3.2), larg=1.2, comp=1.3, mao=True)
    add('escotilha_baixo', 'B', 9.0, 0.0, col=('r', 0.85, 0.85, 0.45), w=1.6, d=1.6)
    # -- cabine do capitão
    add('tapete', 'B', -19.6, 0.0, 0, w=4.8, d=6.6, tex='t_vermelho')
    add('escrivaninha', 'B', -24.3, 0.0, 0, col=('r', 1.5, 0.75, 1.0))
    add('cadeira_capitao', 'B', -25.5, 0.0, 0, col=('c', 0.5))
    add('mesa_cartas', 'B', -17.6, 0.0, 0, col=('r', 0.9, 1.3, 1.0))
    for s in (1, -1):
        add('cadeira', 'B', -17.6, s * 1.55, 90 if s > 0 else -90, col=('c', 0.4))
    add('cadeira', 'B', -15.6, 0.0, 180, col=('c', 0.4))
    add('banco_janelas', 'B', -26.4, 0.0, 0, col=('r', 4.3, 0.45, 0.6), larg=8.6)
    add('cama_capitao', 'B', -15.3, 5.1, 0, col=('r', 1.05, 1.6, 2.0))
    add('estante', 'B', -21.5, -(hwB(-21.5) - 0.45), -90, col=('r', 1.6, 0.4, 3.0), w=3.2)
    add('armario', 'B', -16.8, -(hwB(-16.8) - 0.5), -90, col=('r', 0.9, 0.5, 2.6))
    add('globo', 'B', -22.4, 3.6, col=('c', 0.55))
    add('armas', 'B', -14.0, -3.2, 180, col=('r', 0.9, 0.3, 2.4))
    add('garrafeira', 'B', -14.0, 1.6, 180, col=('r', 0.6, 0.3, 2.2))
    add('bau', 'B', -17.4, 5.2, 0, col=('r', 0.7, 0.4, 0.8), rico=True)
    add('bau', 'B', -25.0, -4.0, 90, col=('r', 0.7, 0.4, 0.8))
    add('lavatorio', 'B', -18.4, -5.4, -90, col=('c', 0.5))
    add('quadro', 'B', -13.62, -5.0, 180, tex='quadro_navio', w=1.6, hq=1.15, y=1.85)
    add('lustre', 'B', -19.5, 0.0)
    # -- cabines dos oficiais
    cab = [('imediato', -11.55, 1), ('navegador', -11.55, -1), ('medico', -7.8, 1), ('intendente', -7.8, -1)]
    for nome, uc, s in cab:
        wv = hwB(uc)
        add('beliche_oficial', 'B', uc - 0.7 if uc < -9 else uc + 0.5, s * (wv - 0.55), 90 if s > 0 else -90, col=('r', 1.05, 0.5, 1.6), cor=nome)
        add('mesinha', 'B', uc + 1.2 if uc < -9 else uc - 1.2, s * (wv - 0.6), 90 if s > 0 else -90, col=('c', 0.45), cor=nome)
        add('bau', 'B', -12.9 if uc < -9 else uc - 1.3, s * 2.4, 0, col=('r', 0.7, 0.4, 0.7))
        if nome == 'medico': add('prateleira_frascos', 'B', -8.9, s * 1.72, -90 if s > 0 else 90, col=None)
        if nome == 'navegador': add('rolos_mapas', 'B', uc - 1.3, s * 2.1, 0, col=('c', 0.35))
    # -- bateria e rancho da tripulação
    for u in (-1.0, 4.0):
        for s in (1, -1):
            add('mesa_rancho', 'B', u, s * (hwB(u) - 2.3), 0, col=('r', 1.25, 0.45, 1.0))
    for u, v in ((7.6, 3.3), (10.2, 3.3), (7.6, -3.3), (10.2, -3.3), (-4.6, 3.6), (-4.6, -3.6)):   # redes por cima das laterais (a passagem fica livre)
        add('rede', 'B', u, v, 0)
    add('barril', 'B', 11.2, 4.4, col=('c', 0.55)); add('barril', 'B', 11.2, -4.4, col=('c', 0.55))
    add('balas', 'B', -2.0, 3.6, col=('c', 0.45)); add('balas', 'B', 3.0, -3.6, col=('c', 0.45)); add('balas', 'B', 8.0, 3.6, col=('c', 0.45))
    add('barril_polvora', 'B', -5.4, 4.0, col=('c', 0.4)); add('barril_polvora', 'B', 8.4, -3.9, col=('c', 0.4))
    add('baldes', 'B', 0.0, -3.8, col=('c', 0.4))
    # -- cozinha
    add('fogao', 'B', 15.6, 2.4, 0, col=('r', 1.15, 1.2, 1.4))
    add('mesa_cozinha', 'B', 15.6, -2.9, 0, col=('r', 0.55, 1.25, 1.0))
    add('prateleira_pratos', 'B', 13.4, -(hwB(13.4) - 0.3), -90, col=None)
    add('barril', 'B', 20.6, 2.0, col=('c', 0.55)); add('barril', 'B', 21.5, 1.0, col=('c', 0.5)); add('barril', 'B', 20.6, -2.0, col=('c', 0.55))
    add('saco', 'B', 13.0, 2.4, 20, col=('c', 0.45)); add('saco', 'B', 13.0, 3.3, -30, col=('c', 0.45)); add('saco', 'B', 13.7, 4.1, 60, col=('c', 0.45))
    add('caixote', 'B', 21.8, -1.0, 10, col=('c', 0.6), s=0.8)
    add('pendurados', 'B', 15.6, -2.9, 0)
    # ===================== C: porão
    for nome, u, r in (('grande', 2.0, 0.78), ('traquete', 17.5, 0.62), ('mezena', -21.0, 0.55)):
        add('mastro_baixo', 'C', u, 0.0, col=('c', r + 0.1), r=r)
    add('escada', 'C', 9.0, 0.0, 180, col=('r', 0.55, 0.65, 3.4), larg=0.95, comp=1.2, mao=True)
    # paiol de pólvora
    for i, (u, v) in enumerate([(-22.8, 2.6), (-22.8, 1.6), (-21.9, 3.3), (-19.6, 3.4), (-18.7, 3.0), (-22.6, -2.6), (-21.7, -3.3), (-19.6, -3.4), (-18.6, -2.9), (-22.9, -1.5)]):
        add('barril_polvora', 'C', u, v, col=('c', 0.42))
    add('barril_polvora', 'C', -22.8, 2.6, empilhado=True); add('barril_polvora', 'C', -19.6, -3.4, empilhado=True)
    add('balas', 'C', -17.3, 3.2, col=('c', 0.45)); add('balas', 'C', -17.3, -3.2, col=('c', 0.45))
    add('prateleira_cartuchos', 'C', -23.55, 0.0, 0, col=('r', 0.3, 1.6, 2.4))
    # prisão (bombordo) e despensa (boreste)
    add('grades', 'C', -13.0, -1.3, 90, comp=6.0)
    add('grades', 'C', -10.0, -(1.3 + hwC(-10.0)) / 2, 0, comp=hwC(-10.0) - 1.3)
    add('palha', 'C', -14.0, -3.0, 0)
    add('algemas', 'C', -15.85, -2.6, 0)
    add('balde', 'C', -11.0, -3.6, col=None)
    add('presuntos', 'C', -13.0, 3.0, 0)
    for k, (u, v) in enumerate([(-15.2, 3.6), (-14.2, 3.9), (-11.4, 3.7)]): add('saco', 'C', u, v, k * 40, col=('c', 0.45))
    add('barril', 'C', -12.6, 4.2, col=('c', 0.55)); add('barril', 'C', -15.3, 2.2, col=('c', 0.55), r=0.42, h=1.0)
    add('caixote', 'C', -11.2, 2.0, 5, col=('c', 0.62))
    # carga do meio
    blocos = [(-7.5, 2.8, 'cx'), (-6.3, 2.9, 'cx'), (-7.4, 1.6, 'cx2'), (-4.0, -2.7, 'br'), (-3.0, -3.2, 'br'), (-4.1, -3.9, 'br'), (-2.0, 2.7, 'cx'),
              (5.0, 2.6, 'br'), (6.0, 3.0, 'br'), (5.2, 3.7, 'br'), (4.6, -2.6, 'cx'), (5.8, -2.7, 'cx'), (5.2, -2.6, 'cx_top'),
              (12.6, 2.7, 'br'), (13.6, 2.4, 'br'), (12.9, 3.6, 'br'), (13.9, 3.3, 'br'), (12.8, -2.8, 'br'), (13.8, -3.0, 'br'), (16.0, 2.5, 'br'), (16.2, -2.4, 'br')]
    for u, v, k in blocos:
        if k.startswith('cx'): add('caixote', 'C', u, v, (u * 37) % 20 - 10, col=('c', 0.68) if k != 'cx_top' else None, s=1.0, empilhado=(k == 'cx_top'))
        else: add('barril', 'C', u, v, col=('c', 0.55))
    add('bau', 'C', -1.0, -3.0, 90, col=('r', 0.45, 0.8, 0.9), rico=True, tesouro=True)
    add('rede_pesca', 'C', 1.0, 3.6, 0, col=('c', 0.7))
    add('velas_dobradas', 'C', 18.4, 1.6, 90, col=('r', 0.9, 0.7, 0.8))
    add('rolo_corda', 'C', 18.6, -1.8, s=1.4, col=('c', 0.9))
    add('bomba', 'C', 2.0, 1.35, 0, col=('c', 0.45))
    for u in (-8.2, -5.2, -2.2, 0.8):        # beliches da tripulação nos dois costados
        for s in (1, -1):
            if s < 0 and u > -5: continue
            add('beliche', 'C', u + 1.1, s * (hwC(u + 1.1) - 0.55), 90 if s > 0 else -90, col=('r', 1.15, 0.55, 2.4))
    add('lanterna_parede', 'C', -16.12, 1.4, 180)   # "sala da luz": a lanterna do paiol fica atrás de um vidro, do lado de fora
    return F

# ---------------------------------------------------------------- luzes (fontes que o mestre pode apagar e acender)
def luzes():
    L = []
    def add(m, n, u, v, ry=0.0):
        x, z = W(n, u, v); L.append(dict(kind='luz', model=m, x=round(x, 2), z=round(z, 2), ry=math.radians(ry), scale=1, aceso=True))
    add('lanterna', 'A', 1.2, 1.6); add('lanterna', 'A', 16.6, -1.4); add('lanterna', 'A', -16.6, 1.6)
    add('candelabro', 'B', -24.3, 1.1); add('lanterna', 'B', -19.5, 1.2); add('lanterna', 'B', -8.0, 0.0)
    add('lanterna', 'B', -3.0, 2.4); add('lanterna', 'B', 5.2, -2.2); add('braseiro', 'B', 15.6, 2.4); add('lanterna', 'B', 16.0, -0.8)
    add('lanterna', 'C', -15.4, 0.4); add('lanterna', 'C', -4.5, 0.4); add('lanterna', 'C', 7.0, -0.6); add('lanterna', 'C', 15.6, 0.0)
    return L
