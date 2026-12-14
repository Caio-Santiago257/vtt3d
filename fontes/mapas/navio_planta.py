"""Planta do navio (galeão de três conveses, v45), compartilhada pelo gerador do mapa e pelo script do Blender.

Coordenadas do navio: u = ao longo do casco (+ = proa), v = de lado (+ = boreste). No mundo: x = XC + u, z = ZA + v,
y = altura (o mar fica em y = 0). Unidades do jogo: 1 unidade = 0,75 m; 1 quadrado = 2 unidades.

v45: o navio é UMA estrutura só, com os conveses empilhados de verdade (o jogo aceita vários pisos no mesmo ponto)
e escadas fechadas por onde se desce andando. Ficou maior: 70 unidades de comprimento (52 m) e 20 de boca (15 m),
corredores de 4 unidades e portas de 3 (2,25 m), para os heróis e os monstros andarem.

  topo     tombadilho (QD, na popa), cintura (DK, no meio) e castelo de proa (FC)
  DK       embaixo do tombadilho: corredor dos oficiais, 4 camarotes e a cabine do capitão (janelas de popa);
           embaixo do castelo: o paiol do contramestre (cabos, velas, ferramentas)
  B        convés da bateria: sala de armas, 8 canhões, mesas do rancho, redes, e a cozinha na proa
  C        porão: paiol de pólvora, prisão, despensa, carga, beliches, bomba, aguada
"""
import math

G = 2.0; M = 4 / 3
SQ = 80; SIZE = SQ * G          # mapa 80 x 80 quadrados (160 unidades)
EXT = 30; RES = 0.5             # o relevo passa 30 unidades da borda; meia unidade de resolução (bordas de escotilha)
XC, ZA = 78.0, 80.0             # meio do navio no mapa
FUNDO = -30.0                   # fundo do mar

YC, YB, DK, QD, FC = -3.6, 0.4, 4.4, 8.4, 8.4    # pisos: porão, bateria, cintura (e cabines), tombadilho, castelo
ESP = 0.35                                       # espessura de um convés (o teto de baixo fica em piso_de_cima - ESP)
U_POPA, U_PROA = -36.0, 34.0     # painel de popa e roda de proa
U_GURUPES = 52.0
UQ, UF = -20.0, 20.0             # frente do tombadilho e frente do castelo
NIVEIS = {
    'C': dict(y=YC, nome='Porão'),
    'B': dict(y=YB, nome='Convés da bateria'),
    'A': dict(y=DK, nome='Convés principal e cabines'),
    'T': dict(y=QD, nome='Tombadilho e castelo de proa'),
}

def sstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

# ---------------------------------------------------------------- casco
def hw(u):
    """meia boca na altura da borda (face de fora da amurada)"""
    if u < U_POPA - 1e-6 or u > U_PROA: return 0.0
    if u < -24: return 8.2 + 1.8 * sstep((u - U_POPA) / 12)
    if u <= 8: return 10.0
    t = (u - 8) / (U_PROA - 8)
    return 10.0 * max(0.0, 1 - t ** 2.0) ** 0.55
def hw_agua(u):
    """meia boca na linha d'água (o galeão é mais largo embaixo: o costado recolhe para dentro em cima)"""
    if u < U_POPA or u > U_PROA: return 0.0
    return hw(u) + 0.5 * min(1.0, (u - U_POPA) / 4) * min(1.0, max(0.0, U_PROA - 1.5 - u) / 8)
def quilha(u):
    """fundo do casco (sobe na proa e um pouco na popa)"""
    return -4.6 + 3.8 * sstep((u - 20.0) / 13.0) + 1.2 * sstep((-31.0 - u) / 5.0)
def borda(u):
    """alto da amurada (o tombadilho e o castelo são mais altos; a popa sobe mais um pouco)"""
    if u < UQ - 0.3: return QD + 1.35 + 0.6 * sstep((-31.0 - u) / 4.0)
    if u < UQ + 0.3: return lerp(QD + 1.35, DK + 1.35, (u - UQ + 0.3) / 0.6)
    if u <= UF - 0.3: return DK + 1.35
    if u < UF + 0.3: return lerp(DK + 1.35, FC + 1.35, (u - UF + 0.3) / 0.6)
    return FC + 1.35 + 0.4 * sstep((u - 28.0) / 5.0)
def perfil(u):
    """meia seção do casco (v, y), da quilha até o alto da amurada: fundo cheio (cabe o porão), costado reto e o
    recolhimento de cima"""
    a = hw_agua(u); d = hw(u); top = borda(u); k = quilha(u)
    return [(min(0.3, a), k), (a * 0.62, k + 0.02), (a * 0.86, lerp(k, -0.3, 0.35)), (a * 0.97, lerp(k, -0.3, 0.7)), (a, -0.3),
            (a, 1.4), (lerp(a, d, 0.5), DK - 1.0), (lerp(a, d, 0.85), DK - 0.15), (d, DK + 0.55), (d, top)]
def sup_v(u, y):
    """v da face de fora do casco na altura y"""
    pf = perfil(u)
    if y <= pf[0][1]: return pf[0][0]
    for (v1, y1), (v2, y2) in zip(pf, pf[1:]):
        if y1 <= y <= y2 and y2 > y1: return lerp(v1, v2, (y - y1) / (y2 - y1))
    return pf[-1][0]
PAREDE = 0.42                    # espessura do costado (forro por dentro)
def dentro(u, y): return max(0.0, sup_v(u, y) - PAREDE)

# meias larguras dos pisos e das paredes de colisão em cada convés
def meiaC(u): return dentro(u, YC + 0.25)
def meiaB(u): return dentro(u, YB + 0.3)
def meiaA(u): return max(0.0, hw(u) - 0.4)          # cintura, cabines, tombadilho, castelo: a amurada por dentro
C_U0, C_U1 = -31.0, 21.5          # o porão acaba onde a quilha sobe
B_U0, B_U1 = U_POPA + 0.45, 30.5
A_U0, A_U1 = U_POPA + 0.42, U_PROA - 0.8
PROA_U1 = 29.0                    # fundo do paiol do contramestre (embaixo do castelo)

def W(u, v): return (XC + u, ZA + v)

# ---------------------------------------------------------------- escadas (rampas): andando, sobe-se de um piso ao outro
# (nome, u do pé, u do topo, v0, v1, y do pé, y do topo); a escada é fechada dos lados e por baixo
def _escadas():
    E = [dict(id='grande', nome='Escada da escotilha grande', u0=-8.0, u1=-1.5, v0=-1.8, v1=1.8, y0=YB, y1=DK),
         dict(id='porao', nome='Escada do porão', u0=12.5, u1=6.0, v0=-1.8, v1=1.8, y0=YC, y1=YB)]
    for s in (1, -1):
        a, b = sorted((s * 6.8, s * 9.4)); E.append(dict(id=f'tomb{s:+d}', nome='Escada do tombadilho', u0=-14.5, u1=UQ, v0=a, v1=b, y0=DK, y1=QD))
        a, b = sorted((s * 5.0, s * 7.6)); E.append(dict(id=f'cast{s:+d}', nome='Escada do castelo', u0=14.5, u1=UF, v0=a, v1=b, y0=DK, y1=FC))
    return E
ESCADAS = _escadas()
def rampa(e, u):
    t = (u - e['u0']) / (e['u1'] - e['u0'])
    return lerp(e['y0'], e['y1'], max(0.0, min(1.0, t)))
def na_escada(e, u, v, folga=0.0):
    lo, hi = sorted((e['u0'], e['u1']))
    return lo - folga <= u <= hi + folga and e['v0'] - folga <= v <= e['v1'] + folga

# aberturas nos pisos (onde a escada passa)
BURACOS = {'A': [(-8.0, -1.5, -1.8, 1.8)], 'B': [(6.0, 12.5, -1.8, 1.8)]}
def _buraco(n, u, v): return any(a <= u <= b and c <= v <= d for a, b, c, d in BURACOS.get(n, []))

def pisos(u, v):
    """todos os pisos que existem no ponto (u, v) do navio, de baixo para cima"""
    out = []
    av = abs(v)
    if C_U0 <= u <= C_U1 and av < meiaC(u): out.append(YC)
    if B_U0 <= u <= B_U1 and av < meiaB(u) and not _buraco('B', u, v): out.append(YB)
    if A_U0 <= u <= A_U1 and av < meiaA(u) and not _buraco('A', u, v):
        if u < UQ: out += [DK, QD]                           # cabines embaixo do tombadilho
        elif u > UF: out += ([DK] if u < PROA_U1 else []) + [FC]   # paiol do contramestre embaixo do castelo
        else: out.append(DK)
    for e in ESCADAS:
        if na_escada(e, u, v): out.append(rampa(e, u))
    return sorted(set(round(h, 3) for h in out))

# ---------------------------------------------------------------- canhões (os interativos)
def _canhoes():
    out = []
    lado = lambda s: 'boreste' if s > 0 else 'bombordo'
    k = 0
    for i, u in enumerate((-11.0, -4.0, 4.0, 11.0)):          # cintura: 4 de cada lado
        for s in (1, -1):
            k += 1; vw = meiaA(u)
            out.append(dict(id=f'A{k}', nivel='A', y=DK, u=u, v=s * (vw - 1.55), ry=0.0 if s > 0 else math.pi, arco=35,
                            nome=f'Canhão {i + 1} de {lado(s)} (convés principal)', operador=(u, s * (vw - 3.4)),
                            boca=(XC + u, DK + 1.05, ZA + s * (hw(u) + 0.75))))
    for s in (1, -1):                                         # caçadores de popa no tombadilho (atiram para trás)
        k += 1
        out.append(dict(id=f'A{k}', nivel='T', y=QD, u=U_POPA + 1.9, v=s * 3.0, ry=-math.pi / 2, arco=30, nome=f'Caçador de popa de {lado(s)} (tombadilho)',
                        operador=(U_POPA + 3.8, s * 3.0), boca=(XC + U_POPA - 1.0, QD + 1.05, ZA + s * 3.0)))
    for i, u in enumerate((-18.0, -9.0, 0.0, 9.0)):           # bateria: as balas saem pelas portinholas do costado
        for s in (1, -1):
            k += 1; vw = meiaB(u)
            out.append(dict(id=f'B{k}', nivel='B', y=YB, u=u, v=s * (vw - 1.5), ry=0.0 if s > 0 else math.pi, arco=30,
                            nome=f'Canhão {i + 1} de {lado(s)} (bateria)', operador=(u, s * (vw - 3.35)),
                            boca=(XC + u, YB + 1.05, ZA + s * (sup_v(u, YB + 1.05) + 0.7))))
    return out
CANHOES = _canhoes()
CANHAO = dict(nome='Canhão (Guia do Mestre 2024)', ca=19, pv=75, bonus=6, dano='8d10', media=44, tipo='contundente', alcance=[180, 720])

# ---------------------------------------------------------------- paredes de colisão: (u1, v1, u2, v2, y de baixo, y de cima)
def _poly(f, u0, u1, passo=1.0):
    us = [u0]
    while us[-1] < u1 - 1e-6: us.append(min(u1, us[-1] + passo))
    return [(u, f(u)) for u in us]
def _antepara(S, u, meia, porta, bot, top):
    """parede de lado a lado em u, com uma porta |v| < porta (porta = 0: sem porta)"""
    w = meia(u)
    if porta <= 0: S.append((u, -w, u, w, bot, top)); return
    S.append((u, -w, u, -porta, bot, top)); S.append((u, porta, u, w, bot, top))
# cabines embaixo do tombadilho
U_CAP = -27.0          # antepara da cabine do capitão
U_DIV = -23.5          # divisória entre os camarotes
V_COR = 2.2            # corredor dos oficiais: |v| < 2,2
PORTA_CAB = ((-26.4, -24.0), (-22.9, -20.5))     # portas dos camarotes no corredor (de u a u)
def paredes():
    S = []
    def casco_lado(f, u0, u1, bot, top, passo=1.0):
        pts = _poly(f, u0, u1, passo)
        for s in (1, -1):
            for (a, b), (c, d) in zip(pts, pts[1:]): S.append((a, s * b, c, s * d, bot, top))
    # ---- porão (C)
    casco_lado(meiaC, C_U0, C_U1, YC, YB)
    _antepara(S, C_U0, meiaC, 0, YC, YB); _antepara(S, C_U1, meiaC, 0, YC, YB)
    _antepara(S, -24.0, meiaC, 1.45, YC, YB)                                  # paiol de pólvora
    S.append((-23.5, -2.4, -20.6, -2.4, YC, YB)); S.append((-18.4, -2.4, -14.0, -2.4, YC, YB))   # grades da prisão (portão no meio)
    S.append((-14.0, -2.4, -14.0, -meiaC(-14.0), YC, YB))
    for s in (1, -1): S.append((6.0, s * 1.8, 12.5, s * 1.8, YC, YB))          # caixa da escada (não se entra por baixo)
    S.append((6.0, -1.8, 6.0, 1.8, YC, YC + 1.6))
    # ---- bateria (B)
    casco_lado(meiaB, B_U0, B_U1, YB, DK)
    _antepara(S, B_U0, meiaB, 0, YB, DK); _antepara(S, B_U1, meiaB, 0, YB, DK)
    _antepara(S, -26.0, meiaB, 1.7, YB, DK)                                   # sala de armas
    _antepara(S, 16.0, meiaB, 2.3, YB, DK)                                    # cozinha: vão largo para o rancho
    for s in (1, -1): S.append((-8.0, s * 1.8, -1.5, s * 1.8, YB, DK))        # por baixo da escada grande
    S.append((-1.5, -1.8, -1.5, 1.8, YB, YB + 1.6))   # baixa: quem desce pela escada passa por cima
    for s in (1, -1): S.append((6.0, s * 1.8, 12.5, s * 1.8, YB, YB + 1.15))  # grade em volta da escada do porão
    S.append((12.5, -1.8, 12.5, 1.8, YB, YB + 1.15))
    # ---- DK: cintura, cabines embaixo do tombadilho e paiol embaixo do castelo
    casco_lado(meiaA, A_U0, UQ, DK, QD)
    casco_lado(meiaA, UQ, UF, DK, DK + 1.35)
    casco_lado(meiaA, UF, PROA_U1, DK, FC)
    _antepara(S, A_U0, meiaA, 0, DK, QD + 1.35)                               # painel de popa por dentro
    _antepara(S, PROA_U1, meiaA, 0, DK, FC)
    # frente das cabines e do castelo (portas de 3,2); onde a escada encosta, a parede é baixa (quem sobe passa por cima)
    for (uf, yt, v0, v1) in ((UQ, QD, 6.8, 9.4), (UF, FC, 5.0, 7.6)):
        w = meiaA(uf)
        for s in (1, -1):
            S.append((uf, s * 1.6, uf, s * v0, DK, yt)); S.append((uf, s * v0, uf, s * min(v1, w), DK, yt - 1.8))
            if w > v1: S.append((uf, s * v1, uf, s * w, DK, yt))
    _antepara(S, U_CAP, meiaA, 1.6, DK, QD)                                   # cabine do capitão
    for s in (1, -1):
        (a0, a1), (b0, b1) = PORTA_CAB
        S.append((U_CAP, s * V_COR, a0, s * V_COR, DK, QD)); S.append((a1, s * V_COR, b0, s * V_COR, DK, QD)); S.append((b1, s * V_COR, UQ, s * V_COR, DK, QD))
        S.append((U_DIV, s * V_COR, U_DIV, s * meiaA(U_DIV), DK, QD))
    for s in (1, -1): S.append((-8.0, s * 1.8, -1.5, s * 1.8, DK, DK + 1.15))  # grade da escotilha grande
    S.append((-8.0, -1.8, -8.0, 1.8, DK, DK + 1.15))
    for e in ESCADAS:          # escadas do tombadilho e do castelo: caixa fechada dos lados (a amurada é o outro lado)
        if not e['id'].startswith(('tomb', 'cast')): continue
        top = e['y1'] + 1.15
        for v in (e['v0'], e['v1']):
            if abs(abs(v) - meiaA(e['u0'])) > 0.6: S.append((e['u0'], v, e['u1'], v, DK, top))
        if e['id'].startswith('cast'):    # o vão entre a escada do castelo e a amurada fica fechado
            s = 1 if e['v0'] > 0 else -1; vo = e['v1'] if s > 0 else e['v0']
            S.append((e['u0'], vo, e['u0'], s * meiaA(e['u0']), DK, DK + 1.35))
    # ---- topo: amuradas do tombadilho e do castelo, balaustradas das frentes
    casco_lado(meiaA, A_U0, UQ, QD, QD + 1.35)
    casco_lado(meiaA, UF, A_U1, FC, FC + 1.35)
    S.append((UQ, -6.8, UQ, 6.8, QD, QD + 1.15))
    S.append((UF, -5.0, UF, 5.0, FC, FC + 1.15))
    for s in (1, -1): S.append((UF, s * 7.6, UF, s * meiaA(UF), FC, FC + 1.15))
    _antepara(S, A_U1, meiaA, 0, FC, FC + 1.35)
    # ---- o costado por fora, na linha d'água (v46): quem nada bate no casco; passa por baixo só abaixo da quilha
    pts = _poly(hw_agua, U_POPA, U_PROA, 1.0)
    for s in (1, -1):
        for (a, b), (c, d) in zip(pts, pts[1:]): S.append((a, s * b, c, s * d, min(quilha(a), quilha(c)) - 0.3, DK))
    return S

# ---------------------------------------------------------------- móveis e objetos (o Blender modela; o gerador tira a colisão)
# n: 'A' = no convés de cima que estiver ali (tombadilho, cintura ou castelo); 'CAB' = cabines embaixo do tombadilho;
# 'PROA' = paiol embaixo do castelo; 'B' e 'C' = conveses de baixo.
# col: ('c', r, h) círculo | ('r', meio_comprimento, meia_largura, altura) retângulo alinhado ao objeto
def y_de(n, u, v=0.0):
    if n == 'A': return QD if u < UQ else FC if u > UF else DK
    if n in ('CAB', 'PROA'): return DK
    return YB if n == 'B' else YC
def teto_de(n, u=0.0):
    if n == 'B': return DK - ESP - YB
    if n == 'C': return YB - ESP - YC
    if n in ('CAB', 'PROA'): return QD - ESP - DK
    return 99.0
def moveis():
    F = []
    add = lambda t, n, u, v, a=0.0, col=None, **kw: F.append(dict(t=t, n=n, u=u, v=v, a=a, col=col, **kw))
    lado = lambda s: 90 if s > 0 else -90
    # ===================== topo
    for c in CANHOES:
        if c['nivel'] in ('A', 'T'):
            add('canhao', 'A', c['u'], c['v'], math.degrees(c['ry']) - 90 if abs(c['ry']) < 3 else 90, col=('r', 0.75, 1.25, 1.2), id=c['id'])
    add('mastro', 'A', 2.0, 0.0, col=('c', 1.5), alt=38.0, r=0.72, nome='grande', malagueta=1.45)
    add('mastro', 'A', 24.0, 0.0, col=('c', 1.25), alt=32.0, r=0.62, nome='traquete', malagueta=1.2)
    add('mastro', 'A', -29.0, 0.0, col=('c', 1.1), alt=25.0, r=0.5, nome='mezena', malagueta=1.0)
    add('cabrestante', 'A', -11.5, 0.0, col=('c', 1.1))
    add('escaler', 'A', 9.0, 0.0, col=('r', 1.3, 3.2, 1.5))
    add('escotilha', 'A', 15.0, 0.0, col=None, w=2.2, d=2.2, grade=True)
    add('escotilha', 'A', -32.0, 3.6, col=None, w=1.4, d=1.2, grade=True)
    add('timao', 'A', -23.5, 0.0, col=('c', 0.95))
    add('bitacula', 'A', -21.5, 0.0, col=('c', 0.5))
    add('claraboia', 'A', -33.0, 0.0, col=('r', 0.9, 0.8, 0.7))
    add('sino', 'A', 20.9, 0.0, col=('c', 0.5))
    add('chamine', 'A', 26.5, 3.0, col=('c', 0.55))
    add('molinete', 'A', 29.5, 0.0, col=('r', 1.7, 0.5, 1.0))
    for s in (1, -1):
        add('barril', 'A', 17.6, s * 2.6, col=('c', 0.55))
        add('barril', 'A', 17.4, s * 1.7, col=('c', 0.55), r=0.4, h=0.95)
        add('rolo_corda', 'A', -7.8, s * 6.2)
        add('rolo_corda', 'A', 13.2, s * 6.2)
        add('caixote', 'A', -26.5, s * 6.6, s * 12, col=('c', 0.75))
        add('bau', 'A', -34.6, s * 6.0, 0, col=('r', 0.7, 0.4, 0.8))
        add('balas', 'A', -7.5, s * (meiaA(-7.5) - 1.0), col=('c', 0.45))
        add('balas', 'A', 7.5, s * (meiaA(7.5) - 1.0), col=('c', 0.45))
        add('banco_amurada', 'A', -27.5, s * (meiaA(-27.5) - 0.4), lado(s), col=('r', 1.6, 0.35, 0.6))
    # ===================== cabines embaixo do tombadilho (DK)
    add('mastro_baixo', 'CAB', -29.0, 0.0, col=('c', 0.6), r=0.5)
    # -- cabine do capitão (de U_POPA até -27)
    add('tapete', 'CAB', -30.5, 0.0, 0, w=7.0, d=9.0, tex='t_vermelho')
    add('escrivaninha', 'CAB', -34.0, -4.2, 0, col=('r', 1.5, 0.75, 1.0))
    add('cadeira_capitao', 'CAB', -35.0, -4.2, 0, col=('c', 0.5))
    add('mesa_cartas', 'CAB', -31.5, 3.2, 0, col=('r', 0.9, 1.3, 1.0))
    add('cadeira', 'CAB', -31.5, 4.8, 90, col=('c', 0.4)); add('cadeira', 'CAB', -31.5, 1.6, -90, col=('c', 0.4)); add('cadeira', 'CAB', -29.6, 3.2, 180, col=('c', 0.4))
    add('banco_janelas', 'CAB', -35.15, 0.0, 0, col=('r', 4.3, 0.45, 0.6), larg=8.6)
    add('cama_capitao', 'CAB', -28.6, -6.0, 0, col=('r', 1.05, 1.6, 2.0))
    add('estante', 'CAB', -32.0, -(meiaA(-32.0) - 0.45), -90, col=('r', 1.6, 0.4, 3.0), w=3.2)
    add('armario', 'CAB', -28.4, meiaA(-28.4) - 0.55, 90, col=('r', 0.9, 0.5, 2.6))
    add('globo', 'CAB', -33.8, 5.2, col=('c', 0.55))
    add('armas', 'CAB', -27.25, -4.5, 180, col=('r', 0.9, 0.3, 2.4))
    add('garrafeira', 'CAB', -27.25, 4.6, 180, col=('r', 0.6, 0.3, 2.2))
    add('bau', 'CAB', -30.0, -6.6, 0, col=('r', 0.7, 0.4, 0.8), rico=True)
    add('bau', 'CAB', -35.0, 5.6, 90, col=('r', 0.7, 0.4, 0.8))
    add('lavatorio', 'CAB', -33.4, -6.4, -90, col=('c', 0.5))
    add('quadro', 'CAB', -27.12, -2.6, 180, tex='quadro_navio', w=1.6, hq=1.15, y=1.95)
    add('lustre', 'CAB', -31.0, 0.0)
    # -- camarotes dos oficiais (dois de cada lado do corredor)
    cab = [('imediato', -25.25, 1), ('navegador', -25.25, -1), ('medico', -21.75, 1), ('intendente', -21.75, -1)]
    for nome, uc, s in cab:
        wv = meiaA(uc)
        add('beliche_oficial', 'CAB', uc, s * (wv - 0.55), lado(s), col=('r', 1.05, 0.5, 1.6), cor=nome)
        add('mesinha', 'CAB', uc - 1.0, s * (V_COR + 1.6), lado(s), col=('c', 0.45), cor=nome)
        add('bau', 'CAB', uc + 1.0, s * (V_COR + 1.2), 0, col=('r', 0.7, 0.4, 0.7))
        if nome == 'medico': add('prateleira_frascos', 'CAB', uc + 1.2, s * (wv - 0.15), lado(s), col=None)
        if nome == 'navegador': add('rolos_mapas', 'CAB', uc - 1.2, s * (wv - 1.6), 0, col=('c', 0.35))
    # ===================== paiol do contramestre (embaixo do castelo)
    add('mastro_baixo', 'PROA', 24.0, 0.0, col=('c', 0.72), r=0.62)
    add('rolo_corda', 'PROA', 22.0, 4.6, s=1.5, col=('c', 0.95)); add('rolo_corda', 'PROA', 25.8, -4.4, s=1.3, col=('c', 0.85))
    add('velas_dobradas', 'PROA', 26.5, 3.6, 90, col=('r', 0.9, 0.7, 0.8))
    add('caixote', 'PROA', 22.4, -5.2, 8, col=('c', 0.65)); add('barril', 'PROA', 27.5, -2.8, col=('c', 0.55))
    add('bau', 'PROA', 27.6, 1.2, 90, col=('r', 0.7, 0.4, 0.8))
    # ===================== bateria (B)
    for c in CANHOES:
        if c['nivel'] == 'B': add('canhao', 'B', c['u'], c['v'], -90 if c['v'] > 0 else 90, col=('r', 0.75, 1.25, 1.2), id=c['id'])
    add('mastro_baixo', 'B', 2.0, 0.0, col=('c', 0.85), r=0.75)
    add('mastro_baixo', 'B', 24.0, 0.0, col=('c', 0.72), r=0.62)
    add('mastro_baixo', 'B', -29.0, 0.0, col=('c', 0.6), r=0.5)
    # -- sala de armas (popa)
    add('armas', 'B', -34.8, -3.0, 0, col=('r', 0.9, 0.3, 2.4)); add('armas', 'B', -34.8, 3.0, 0, col=('r', 0.9, 0.3, 2.4))
    add('bau', 'B', -31.5, -6.0, 0, col=('r', 0.7, 0.4, 0.8)); add('bau', 'B', -31.5, 6.0, 0, col=('r', 0.7, 0.4, 0.8))
    add('barril_polvora', 'B', -27.4, -5.2, col=('c', 0.42)); add('barril_polvora', 'B', -27.4, 5.2, col=('c', 0.42))
    add('mesa_rancho', 'B', -31.8, 0.0, 0, col=('r', 1.25, 0.45, 1.0))
    # -- rancho: mesas entre os canhões, redes por cima das laterais
    for u in (-13.5, -4.5, 4.5):
        for s in (1, -1): add('mesa_rancho', 'B', u, s * (meiaB(u) - 2.6), 0, col=('r', 1.25, 0.45, 1.0))
    for u in (-22.0, -13.5, -4.5, 4.5, 13.0):
        for s in (1, -1): add('rede', 'B', u, s * (meiaB(u) - 2.8), 0)
    for (u, v) in ((-20.5, 4.4), (-6.0, -4.6), (11.0, 4.6)): add('balas', 'B', u, v, col=('c', 0.45))
    add('barril_polvora', 'B', -15.5, 4.4, col=('c', 0.4)); add('barril_polvora', 'B', 13.0, -4.4, col=('c', 0.4))
    add('baldes', 'B', 2.5, -4.4, col=('c', 0.4))
    add('barril', 'B', 14.6, 5.4, col=('c', 0.55)); add('barril', 'B', 14.6, -5.6, col=('c', 0.55))
    # -- cozinha (de u = 16 à proa)
    add('fogao', 'B', 21.0, 3.4, 0, col=('r', 1.15, 1.2, 1.4))
    add('mesa_cozinha', 'B', 20.0, -3.6, 0, col=('r', 0.55, 1.25, 1.0))
    add('prateleira_pratos', 'B', 18.0, -(meiaB(18.0) - 0.3), -90, col=None)
    add('barril', 'B', 27.0, 2.2, col=('c', 0.55)); add('barril', 'B', 27.8, 1.1, col=('c', 0.5)); add('barril', 'B', 27.0, -2.2, col=('c', 0.55))
    add('saco', 'B', 17.4, 4.8, 20, col=('c', 0.45)); add('saco', 'B', 18.2, 5.6, -30, col=('c', 0.45)); add('saco', 'B', 17.6, 6.3, 60, col=('c', 0.45))
    add('caixote', 'B', 26.0, -4.0, 10, col=('c', 0.6), s=0.8)
    add('pendurados', 'B', 20.0, -3.6, 0)
    # ===================== porão (C)
    add('mastro_baixo', 'C', 2.0, 0.0, col=('c', 0.95), r=0.85)
    add('mastro_baixo', 'C', -29.0, 0.0, col=('c', 0.65), r=0.55)
    # paiol de pólvora (popa)
    for (u, v) in [(-29.8, 2.6), (-29.8, 1.6), (-28.9, 3.3), (-26.6, 3.4), (-25.7, 3.0), (-29.6, -2.6), (-28.7, -3.3), (-26.6, -3.4), (-25.6, -2.9), (-29.9, -1.5)]:
        add('barril_polvora', 'C', u, v, col=('c', 0.42))
    add('barril_polvora', 'C', -29.8, 2.6, empilhado=True); add('barril_polvora', 'C', -26.6, -3.4, empilhado=True)
    add('balas', 'C', -25.0, 4.3, col=('c', 0.45)); add('balas', 'C', -25.0, -4.3, col=('c', 0.45))
    add('prateleira_cartuchos', 'C', -30.6, 0.0, 0, col=('r', 0.3, 1.6, 2.4))
    # prisão (bombordo) e despensa (boreste)
    add('grades', 'C', -19.5, -2.4, 90, comp=9.4)
    add('grades', 'C', -14.0, -(2.4 + meiaC(-14.0)) / 2, 0, comp=meiaC(-14.0) - 2.4)
    add('palha', 'C', -21.0, -4.6, 0); add('algemas', 'C', -23.3, -4.2, 0); add('balde', 'C', -16.0, -5.4, col=None)
    add('presuntos', 'C', -19.0, 4.6, 0)
    for k, (u, v) in enumerate([(-22.4, 5.2), (-21.3, 5.6), (-16.4, 5.4)]): add('saco', 'C', u, v, k * 40, col=('c', 0.45))
    add('barril', 'C', -18.0, 6.0, col=('c', 0.55)); add('barril', 'C', -22.8, 3.6, col=('c', 0.55), r=0.42, h=1.0)
    add('caixote', 'C', -15.6, 3.4, 5, col=('c', 0.62))
    # carga e beliches
    blocos = [(-10.0, 4.4, 'cx'), (-8.8, 4.6, 'cx'), (-9.8, 3.2, 'cx2'), (-6.0, -4.2, 'br'), (-5.0, -4.8, 'br'), (-6.1, -5.5, 'br'),
              (5.0, 4.4, 'br'), (6.0, 4.9, 'br'), (5.2, 5.6, 'br'), (16.0, 4.0, 'br'), (17.0, 3.5, 'br'), (16.3, 5.0, 'br'),
              (15.8, -4.2, 'cx'), (17.0, -4.3, 'cx'), (16.4, -4.2, 'cx_top'), (19.6, 2.6, 'br'), (19.8, -2.4, 'br')]
    for u, v, k in blocos:
        if k.startswith('cx'): add('caixote', 'C', u, v, (u * 37) % 20 - 10, col=('c', 0.68) if k != 'cx_top' else None, s=1.0, empilhado=(k == 'cx_top'))
        else: add('barril', 'C', u, v, col=('c', 0.55))
    add('bau', 'C', -2.5, -4.8, 90, col=('r', 0.45, 0.8, 0.9), rico=True, tesouro=True)
    add('rede_pesca', 'C', -2.0, 4.8, 0, col=('c', 0.7))
    add('bomba', 'C', 3.6, 1.6, 0, col=('c', 0.45))
    for u in (-12.0, 3.0, 15.0):     # beliches da tripulação nos dois costados
        for s in (1, -1):
            add('beliche', 'C', u, s * (meiaC(u) - 0.6), lado(s), col=('r', 1.15, 0.55, 2.4))
    add('lanterna_parede', 'C', -24.12, 2.0, 180)
    return F

# ---------------------------------------------------------------- luzes (o mestre apaga e acende); fy = piso onde ficam
def luzes():
    L = []
    def add(m, n, u, v, ry=0.0):
        x, z = W(u, v); L.append(dict(kind='luz', model=m, x=round(x, 2), z=round(z, 2), fy=y_de(n, u, v), ry=math.radians(ry), scale=1, aceso=True))
    add('lanterna', 'A', 1.2, 2.4); add('lanterna', 'A', 18.6, -2.6); add('lanterna', 'A', -22.6, 2.4)
    add('candelabro', 'CAB', -34.0, -3.1); add('lanterna', 'CAB', -31.0, 1.6); add('lanterna', 'CAB', -23.5, 0.0); add('lanterna', 'PROA', 25.0, 2.0)
    add('lanterna', 'B', -31.0, 1.6); add('lanterna', 'B', -18.0, 0.0); add('lanterna', 'B', -4.5, 2.6); add('lanterna', 'B', 9.0, -2.6)
    add('braseiro', 'B', 21.0, 3.4); add('lanterna', 'B', 22.0, -0.8)
    add('lanterna', 'C', -22.0, 0.4); add('lanterna', 'C', -6.0, 0.4); add('lanterna', 'C', 9.0, -2.6); add('lanterna', 'C', 17.0, 0.0)
    return L

SPAWN = dict(u=-10.0, v=4.0, y=DK)
