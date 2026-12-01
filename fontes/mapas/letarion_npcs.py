"""Rotinas dos NPCs do Observatório de Letarion.

Cada NPC repete um ciclo de passos: andar por uma rota (lista de pontos) ou parar um tempo fazendo alguma coisa
(uma animação parada, olhando para um ponto). O jogo calcula onde cada um está pelo relógio do servidor,
então todas as telas veem os NPCs no mesmo lugar sem precisar mandar nada pela rede.

O script confere cada rota contra a colisão do mapa (paredes, muretas, móveis, caixas) e para com erro se algum
NPC atravessar alguma coisa.

Rodar:  python3 fontes/mapas/letarion_npcs.py      (depois de letarion_gerar.py)
Saída:  public/assets/maps/letarion/npcs.json
"""
import base64, array, json, math, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PASTA = os.path.join(ROOT, 'public', 'assets', 'maps', 'letarion')
D = json.load(open(os.path.join(PASTA, 'dados.json')))
PL = json.load(open(os.path.join(ROOT, 'fontes', 'mapas', 'letarion_plano.json')))
M = 4 / 3

_raw = base64.b64decode(PL['relevo']); _n = PL['n']; _x0 = PL['x0']; _res = PL['res']
_H = array.array('h'); _H.frombytes(_raw)
def ground(x, z):
    fx = min(_n - 1.001, max(0, (x - _x0) / _res)); fz = min(_n - 1.001, max(0, (z - _x0) / _res))
    i, j = int(fx), int(fz); tx, tz = fx - i, fz - j; k = j * _n + i
    h = lambda q: _H[q] / 100
    return (h(k) * (1 - tx) + h(k + 1) * tx) * (1 - tz) + (h(k + _n) * (1 - tx) + h(k + _n + 1) * tx) * tz

# velocidade de cada animação de andar, em unidades por segundo, tirada das passadas do script dos modelos
def vel_anim(H, stride, frames, robe):
    perna = H * (0.44 if H < 1.45 else 0.47)
    passo = 2 * perna * math.sin(math.radians(stride))
    return 2 * passo * M / (frames / 30)

S0, SP = (65.95, 86.5)   # início do píer
NPCS = [
    dict(id='ysolde', nome='Ysolde', titulo='astrônoma-chefe', H=1.70, robe=True, vel=1.05, fase=0, passos=[
        ('parar', 14, 'anotar', (41.6, 40.2)), ('ir', [(45.5, 42.0), (45.4, 44.8), (48.0, 44.9), (48.0, 40.0), (47.6, 37.6)]),
        ('parar', 18, 'olhar_ceu', (48.6, 35.0)), ('ir', [(48.0, 40.0), (48.0, 44.9), (50.6, 44.0), (52.0, 41.6), (53.1, 41.4)]),
        ('parar', 9, 'olhar', (55.0, 40.8)), ('ir', [(52.0, 41.6), (50.6, 44.0), (48.0, 44.9), (45.4, 44.8), (45.5, 42.0), (43.3, 41.4)])], inicio=(43.3, 41.4)),
    dict(id='bartolomeu', nome='Bartolomeu', titulo='bibliotecário', H=1.62, robe=True, vel=0.95, fase=7, passos=[
        ('parar', 16, 'ler', (29.4, 45.4)), ('ir', [(31.4, 45.4), (32.6, 46.0), (34.0, 44.2)]),
        ('parar', 9, 'olhar', (34.0, 42.4)), ('ir', [(33.2, 46.4), (33.1, 48.6)]),
        ('parar', 18, 'ler', (34.6, 48.6)), ('ir', [(32.3, 50.4), (31.2, 52.0), (31.0, 53.2)]),
        ('parar', 8, 'olhar', (31.4, 54.6)), ('ir', [(31.2, 52.0), (32.3, 50.4), (33.1, 48.6), (32.6, 46.2), (31.4, 45.4)])], inicio=(31.4, 45.4)),
    dict(id='pip', nome='Pip', titulo='aprendiz', H=1.0, heavy=True, carry=True, vel=1.25, fase=20, passos=[
        ('parar', 6, None, (40.0, 50.8)), ('ir', [(36.8, 50.6), (39.2, 50.8), (41.6, 50.8), (44.4, 48.6), (47.2, 47.3), (48.0, 45.6), (45.4, 44.6)]),
        ('parar', 6, None, (43.6, 43.4)), ('ir', [(48.0, 45.6), (49.0, 47.4), (51.4, 48.9), (51.8, 52.6), (48.4, 55.4), (48.0, 57.8)]),
        ('parar', 6, None, (48.0, 64.0)), ('ir', [(47.6, 55.4), (44.0, 52.8), (43.6, 51.0), (41.6, 50.8), (39.2, 50.8), (36.8, 50.6)])], inicio=(36.8, 50.6)),
    dict(id='merinda', nome='Merinda', titulo='alquimista', H=1.66, robe=True, vel=1.15, fase=3, passos=[
        ('parar', 14, 'trabalhar', (61.0, 44.7)), ('ir', [(61.0, 46.5), (62.0, 48.6), (62.1, 51.6)]),
        ('parar', 16, 'mexer', (63.4, 51.6)), ('ir', [(60.6, 52.0), (59.2, 52.4)]),
        ('parar', 8, 'olhar', (58.6, 53.6)), ('ir', [(60.8, 52.0), (62.3, 50.2), (64.6, 49.0), (67.4, 48.7)]),
        ('parar', 8, 'olhar', (78.0, 46.0)), ('ir', [(64.6, 49.0), (61.6, 47.8), (61.0, 46.5)])], inicio=(61.0, 46.5)),
    dict(id='corvin', nome='Corvin', titulo='recepcionista', H=1.78, vel=1.35, fase=11, passos=[
        ('parar', 14, None, (48.0, 56.0)), ('ir', [(48.0, 48.7), (49.6, 48.2), (51.4, 48.9), (51.8, 52.6), (48.6, 55.2)]),
        ('parar', 7, 'olhar', (48.0, 62.0)), ('ir', [(51.8, 52.6), (51.4, 48.9), (49.6, 48.2), (48.0, 48.7)]),
        ('parar', 10, 'conversar', (48.0, 56.0))], inicio=(48.0, 48.7)),
    dict(id='thalia', nome='Thalia', titulo='visitante', H=1.75, robe=True, vel=1.1, fase=0, ciclo=74, passos=[
        ('parar', 22, 'conversar', (51.3, 60.9)), ('ir', [(49.8, 60.0), (46.0, 61.4), (42.6, 62.3)]),
        ('parar', 10, 'olhar', (41.0, 63.4)), ('ir', [(46.0, 61.4), (49.8, 60.0)]),
        ('parar', 0, 'conversar', (51.3, 60.9))], inicio=(49.8, 60.0)),
    dict(id='osric', nome='Osric', titulo='viajante', H=1.80, robe=True, vel=1.2, fase=0, ciclo=74, passos=[
        ('parar', 22, 'idle', (49.8, 60.0)), ('ir', [(51.3, 60.9), (54.4, 61.0), (57.6, 62.0), (59.0, 63.9)]),
        ('parar', 12, 'olhar', (68.0, 68.0)), ('ir', [(57.6, 62.0), (54.4, 61.0), (51.3, 60.9)]),
        ('parar', 0, 'conversar', (49.8, 60.0))], inicio=(51.3, 60.9)),
    dict(id='brann', nome='Brann', titulo='barqueiro', H=1.35, heavy=True, vel=1.1, fase=5, passos=[
        ('parar', 12, 'olhar', (S0, SP + 20)), ('ir', [(S0 + 0.9, SP + 6.6)]),
        ('parar', 10, 'trabalhar', (S0 + 3.7, SP + 7.0)), ('ir', [(S0 - 0.4, SP + 4.4), (S0 - 0.6, SP + 2.8)]),
        ('parar', 8, None, (S0 - 2.3, SP + 1.6)), ('ir', [(S0 - 0.4, SP + 5.6), (S0 - 0.55, SP + 7.6)])], inicio=(S0 - 0.55, SP + 7.6)),
    dict(id='garrick', nome='Garrick', titulo='guarda', H=1.84, vel=1.3, fase=9, passos=[
        ('parar', 18, None, (44.6, 80.0)), ('ir', [(44.6, 67.8), (46.0, 66.2), (46.6, 63.6)]),
        ('parar', 8, 'olhar', (48.0, 50.0)), ('ir', [(46.0, 66.2), (44.6, 67.8)])], inicio=(44.6, 67.8)),
]

# ---------------------------------------------------------------- checagem contra a colisão do mapa
SEGS = D['colisao']; OBST = D['obstaculos']
def dist_seg(px, pz, s):
    x1, z1, x2, z2 = s[:4]; vx, vz = x2 - x1, z2 - z1; L2 = vx * vx + vz * vz or 1
    t = max(0, min(1, ((px - x1) * vx + (pz - z1) * vz) / L2))
    return math.hypot(px - x1 - vx * t, pz - z1 - vz * t)
def livre(x, z):
    g = ground(x, z)
    for s in SEGS:
        if s[4] < 900 and s[4] < g + 0.5: continue          # muro baixo que está abaixo dos pés (rampa, degraus)
        if dist_seg(x, z, s) < 0.55: return 'parede %s' % [round(v, 1) for v in s]
    for (ox, oz, r) in OBST:
        if math.hypot(x - ox, z - oz) < r + 0.25: return 'objeto %s' % [ox, oz, r]
    return None

def montar(n):
    """converte os passos num ciclo com tempos; volta ao começo no fim"""
    sp_anim = vel_anim(n['H'], 15 if n.get('robe') else (20 if n.get('heavy') else 24), 22 if n.get('carry') else (24 if n.get('heavy') else 30), n.get('robe'))
    pos = n['inicio']; t = 0.0; segs = []; erros = []
    for p in n['passos']:
        if p[0] == 'parar':
            segs.append(dict(t=round(t, 3), d=p[1], tipo='parar', x=pos[0], z=pos[1], anim=p[2], olhar=p[3])); t += p[1]
        else:
            for q in p[1]:
                L = math.hypot(q[0] - pos[0], q[1] - pos[1])
                if L < 0.01: continue
                k = 0.0
                while k <= L:
                    x = pos[0] + (q[0] - pos[0]) * k / L; z = pos[1] + (q[1] - pos[1]) * k / L
                    e = livre(x, z)
                    if e: erros.append(f"{n['id']}: ({x:.1f}, {z:.1f}) bate em {e}")
                    k += 0.2
                d = L / n['vel']
                segs.append(dict(t=round(t, 3), d=round(d, 3), tipo='ir', x=pos[0], z=pos[1], x2=q[0], z2=q[1])); t += d
                pos = q
    if math.hypot(pos[0] - n['inicio'][0], pos[1] - n['inicio'][1]) > 0.05:
        erros.append(f"{n['id']}: a rota não volta ao início")
    if n.get('ciclo'):
        falta = n['ciclo'] - t
        if falta < 0: erros.append(f"{n['id']}: ciclo de {n['ciclo']} s é menor que a rota ({t:.1f} s)")
        segs[-1]['d'] = round(segs[-1]['d'] + max(0, falta), 3); t = n['ciclo']
    for s in segs:
        if s['tipo'] == 'parar':
            e = livre(s['x'], s['z'])
            if e: erros.append(f"{n['id']}: parado em ({s['x']}, {s['z']}) bate em {e}")
    out = dict(id=n['id'], nome=n['nome'], titulo=n['titulo'], url=f"/assets/characters/npcs/npc_{n['id']}.glb", ciclo=round(t, 3), fase=n.get('fase', 0),
               andar='walk_carregar' if n.get('carry') else 'walk', parado='idle_carregar' if n.get('carry') else 'idle',
               vel_anim=round(sp_anim, 3), passos=segs)
    return out, erros

def main():
    todos, erros = [], []
    for n in NPCS:
        o, e = montar(n); todos.append(o); erros += e
        print(f"{n['id']:<11} ciclo {o['ciclo']:6.1f} s  {len(o['passos'])} trechos  andar {o['vel_anim']:.2f} u/s (anim) a {n['vel']} u/s")
    if erros:
        print('\n'.join(erros)); sys.exit(1)
    json.dump(dict(npcs=todos), open(os.path.join(PASTA, 'npcs.json'), 'w'), ensure_ascii=False, indent=1)
    print('npcs.json ok')

if __name__ == '__main__':
    main()
