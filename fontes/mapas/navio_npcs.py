"""Rotinas dos marujos do galeão Albatroz Rubro (mesmo formato dos NPCs de Letarion).

Cada marujo repete um ciclo de passos: andar por uma rota (lista de pontos) ou parar um tempo fazendo alguma coisa
(uma animação parada, olhando para um ponto). O jogo calcula onde cada um está pelo relógio do servidor,
então todas as telas veem os marujos no mesmo lugar sem precisar mandar nada pela rede.
As rotas são escritas em coordenadas do navio (u ao longo, v de lado) e conferidas contra a colisão do mapa, na altura\nde cada trecho (v45: os conveses são empilhados; cada trecho guarda o piso, y e y2, e o Zé e a Marta usam as escadas).

Rodar:  python3 fontes/mapas/navio_npcs.py      (depois de navio_gerar.py)
Saída:  public/assets/maps/navio/npcs.json
"""
import base64, array, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import navio_planta as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PASTA = os.path.join(ROOT, 'public', 'assets', 'maps', 'navio')
D = json.load(open(os.path.join(PASTA, 'dados.json')))
M = 4 / 3
def piso(u, v, ref):
    """o piso mais alto abaixo de ref (+ um degrau), como no jogo"""
    ps = [h for h in P.pisos(u, v) if h <= ref + 0.75]
    return max(ps) if ps else None
def vel_anim(H, stride, frames):
    perna = H * (0.44 if H < 1.45 else 0.47)
    passo = 2 * perna * math.sin(math.radians(stride))
    return 2 * passo * M / (frames / 30)

# rotas em (u, v) do navio; y0 = piso onde começa; 'olhar' também em (u, v). As rotas sobem e descem as escadas.
NPCS = [
    dict(id='tobias', nome='Tobias', titulo='timoneiro', y0=P.QD, H=1.78, vel=1.2, fase=0, inicio=(-25.0, 0.0), passos=[
        ('parar', 38, 'timao', (-20.0, 0.0)), ('ir', [(-25.0, 1.4)]), ('parar', 7, 'olhar', (-18.0, 7.0)), ('ir', [(-25.0, 0.0)])]),
    dict(id='nilo', nome='Nilo', titulo='vigia', y0=P.FC, H=1.70, vel=1.2, fase=5, inicio=(21.8, -1.4), passos=[
        ('parar', 14, 'vigiar', (60.0, -12.0)), ('ir', [(21.8, 1.4)]), ('parar', 12, 'vigiar', (60.0, 12.0)),
        ('ir', [(22.6, 4.2)]), ('parar', 10, 'vigiar', (22.6, 40.0)), ('ir', [(21.8, 1.4), (21.8, -1.4)])]),
    dict(id='bento', nome='Bento', titulo='moço do convés', y0=P.DK, H=1.64, vel=1.0, fase=3, inicio=(-12.5, 3.6), passos=[
        ('parar', 16, 'esfregar', (-12.5, 2.4)), ('ir', [(-9.0, 3.6)]), ('parar', 14, 'esfregar', (-9.0, 2.4)),
        ('ir', [(-4.0, 3.6), (-0.6, 3.6), (-0.6, -3.6)]), ('parar', 16, 'esfregar', (-2.0, -3.6)),
        ('ir', [(-0.6, 3.6), (-4.0, 3.6), (-9.0, 3.6), (-12.5, 3.6)])]),
    dict(id='joca', nome='Joca', titulo='gajeiro', y0=P.DK, H=1.76, vel=1.15, fase=9, inicio=(1.0, -7.0), passos=[
        ('parar', 18, 'puxar', (1.0, -10.0)), ('ir', [(3.0, -4.0)]), ('parar', 14, 'puxar', (2.0, 0.0)), ('ir', [(1.0, -7.0)])]),
    # Zé desce a escada grande com um caixote, deixa na bateria e sobe de novo
    dict(id='ze', nome='Zé', titulo='carregador', y0=P.DK, H=1.58, vel=1.05, fase=14, carry=True, inicio=(2.6, 2.8), passos=[
        ('parar', 5, None, (9.0, 0.0)), ('ir', [(0.0, 2.8), (-0.4, 0.0), (-8.9, 0.0), (-10.6, 0.0)]), ('parar', 6, None, (-13.0, 0.0)),
        ('ir', [(-8.9, 0.0), (-0.4, 0.0), (0.0, 2.8), (2.6, 2.8)])]),
    # Marta, a contramestra, circula na cintura e sobe a escada de bombordo ao tombadilho
    dict(id='marta', nome='Marta', titulo='contramestra', y0=P.DK, H=1.72, vel=1.25, fase=21, inicio=(-6.0, -4.0), passos=[
        ('parar', 9, 'conversar', (-9.0, 3.6)), ('ir', [(5.5, -4.0)]), ('parar', 9, 'olhar_ceu', (5.5, -9.0)),
        ('ir', [(-6.0, -4.0), (-13.0, -4.0), (-13.6, -8.1), (-20.8, -8.1), (-22.5, -5.0)]), ('parar', 10, 'olhar', (-26.0, 0.0)),
        ('ir', [(-20.8, -8.1), (-13.6, -8.1), (-13.0, -4.0), (-6.0, -4.0)])]),
    dict(id='gaspar', nome='Gaspar', titulo='cozinheiro', y0=P.YB, H=1.62, vel=0.9, fase=2, robe=True, inicio=(19.0, 2.4), passos=[
        ('parar', 18, 'mexer', (21.0, 3.4)), ('ir', [(18.6, 0.0), (19.0, -1.6)]), ('parar', 16, 'trabalhar', (20.0, -3.6)), ('ir', [(18.6, 0.0), (19.0, 2.4)])]),
    dict(id='aurelio', nome='Capitão Aurélio', titulo='capitão', y0=P.DK, H=1.82, vel=1.0, fase=11, inicio=(-30.0, 0.9), passos=[
        ('parar', 18, 'ler', (-31.5, 3.2)), ('ir', [(-32.5, 0.0), (-33.9, 1.6)]), ('parar', 14, 'olhar_ceu', (-40.0, 1.6)),
        ('ir', [(-32.5, 0.0), (-30.0, -2.4)]), ('parar', 12, 'olhar', (-32.0, -7.0)), ('ir', [(-30.0, 0.9)])]),
    dict(id='otto', nome='Otto', titulo='intendente', y0=P.YC, H=1.70, vel=1.0, fase=7, inicio=(-4.0, -1.5), passos=[
        ('parar', 14, 'anotar', (-2.5, -4.8)), ('ir', [(4.6, -2.6)]), ('parar', 12, 'anotar', (5.2, 4.4)), ('ir', [(14.5, -2.6)]),
        ('parar', 10, 'olhar', (16.5, -4.2)), ('ir', [(4.6, -2.6), (-4.0, -1.5)])]),
]

SEGS = D['colisao']; OBST = D['obstaculos']
def dist_seg(px, pz, s):
    x1, z1, x2, z2 = s[:4]; vx, vz = x2 - x1, z2 - z1; L2 = vx * vx + vz * vz or 1
    t = max(0, min(1, ((px - x1) * vx + (pz - z1) * vz) / L2))
    return math.hypot(px - x1 - vx * t, pz - z1 - vz * t)
def livre(x, z, y):
    for s_ in SEGS:
        top, bot = s_[4], (s_[5] if len(s_) > 5 else -999)
        if not (y + 1.6 > bot and y < top - 0.15): continue
        if dist_seg(x, z, s_) < 0.5: return 'parede %s' % [round(v, 1) for v in s_]
    for (ox, oz, r, bot, top) in OBST:
        if not (y + 1.6 > bot and y < top - 0.1): continue
        if math.hypot(x - ox, z - oz) < r + 0.22: return 'objeto %s' % [ox, oz, r]
    return None

def montar(n):
    W = lambda q: (round(P.XC + q[0], 3), round(P.ZA + q[1], 3))
    carry = n.get('carry'); robe = n.get('robe'); heavy = n['H'] < 1.45
    stride = 15 if robe else (20 if (heavy or carry) else 24); frames = 26 if carry else (24 if heavy else 30)
    sp_anim = vel_anim(n['H'], stride, frames)
    pos = W(n['inicio']); y = piso(n['inicio'][0], n['inicio'][1], n['y0']); t = 0.0; segs = []; erros = []
    if y is None or abs(y - n['y0']) > 0.3: erros.append(f"{n['id']}: começa fora do piso ({y})")
    for p in n['passos']:
        if p[0] == 'parar':
            segs.append(dict(t=round(t, 3), d=p[1], tipo='parar', x=pos[0], z=pos[1], y=round(y, 2), anim=p[2], olhar=list(W(p[3])))); t += p[1]
        else:
            for q in p[1]:
                q = W(q); L = math.hypot(q[0] - pos[0], q[1] - pos[1])
                if L < 0.01: continue
                k = 0.0; y1 = y
                while k <= L + 1e-6:
                    x = pos[0] + (q[0] - pos[0]) * k / L; z = pos[1] + (q[1] - pos[1]) * k / L
                    yy = piso(x - P.XC, z - P.ZA, y1)
                    if yy is None: erros.append(f"{n['id']}: ({x - P.XC:.1f}, {z - P.ZA:.1f}) sem piso"); yy = y1
                    if yy < y1 - 0.8: erros.append(f"{n['id']}: ({x - P.XC:.1f}, {z - P.ZA:.1f}) cai de {y1:.1f} para {yy:.1f}")
                    y1 = yy
                    e = livre(x, z, y1)
                    if e: erros.append(f"{n['id']}: ({x - P.XC:.1f}, {z - P.ZA:.1f}, y {y1:.1f}) bate em {e}")
                    k += 0.2
                d = L / n['vel']
                segs.append(dict(t=round(t, 3), d=round(d, 3), tipo='ir', x=pos[0], z=pos[1], x2=q[0], z2=q[1], y=round(y, 2), y2=round(y1, 2))); t += d
                pos = q; y = y1
    if math.hypot(pos[0] - W(n['inicio'])[0], pos[1] - W(n['inicio'])[1]) > 0.05: erros.append(f"{n['id']}: a rota não volta ao início")
    out = dict(id=n['id'], nome=n['nome'], titulo=n['titulo'], url=f"/assets/characters/npcs/npc_{n['id']}.glb", ciclo=round(t, 3), fase=n.get('fase', 0),
               andar='walk_carregar' if carry else 'walk', parado='idle_carregar' if carry else 'idle', vel_anim=round(sp_anim, 3), passos=segs)
    return out, erros

def main():
    todos, erros = [], []
    for n in NPCS:
        o, e = montar(n); todos.append(o); erros += e
        print(f"{n['id']:<9} {n['y0']:5.1f} ciclo {o['ciclo']:6.1f} s  {len(o['passos'])} trechos")
    if erros:
        print('\n'.join(erros)); sys.exit(1)
    json.dump(dict(npcs=todos), open(os.path.join(PASTA, 'npcs.json'), 'w'), ensure_ascii=False, indent=1)
    print('npcs.json ok')

if __name__ == '__main__':
    main()
