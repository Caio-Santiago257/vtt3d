"""Rotinas dos marujos do galeão Albatroz Rubro (mesmo formato dos NPCs de Letarion).

Cada marujo repete um ciclo de passos: andar por uma rota (lista de pontos) ou parar um tempo fazendo alguma coisa
(uma animação parada, olhando para um ponto). O jogo calcula onde cada um está pelo relógio do servidor,
então todas as telas veem os marujos no mesmo lugar sem precisar mandar nada pela rede.
As rotas são escritas em coordenadas do navio (u ao longo, v de lado) e conferidas contra a colisão do mapa.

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
_raw = base64.b64decode(D['relevo']); _n = D['n']; _x0 = D['x0']; _res = D['res']
_H = array.array('h'); _H.frombytes(_raw)
def ground(x, z):
    fx = min(_n - 1.001, max(0, (x - _x0) / _res)); fz = min(_n - 1.001, max(0, (z - _x0) / _res))
    i, j = int(fx), int(fz); tx, tz = fx - i, fz - j; k = j * _n + i
    h = lambda q: _H[q] / 100
    return (h(k) * (1 - tx) + h(k + 1) * tx) * (1 - tz) + (h(k + _n) * (1 - tx) + h(k + _n + 1) * tx) * tz
def vel_anim(H, stride, frames):
    perna = H * (0.44 if H < 1.45 else 0.47)
    passo = 2 * perna * math.sin(math.radians(stride))
    return 2 * passo * M / (frames / 30)

# rotas em (u, v) de cada convés; 'olhar' também em (u, v)
NPCS = [
    dict(id='tobias', nome='Tobias', titulo='timoneiro', n='A', H=1.78, vel=1.2, fase=0, inicio=(-18.35, 0.0), passos=[
        ('parar', 38, 'timao', (-14.0, 0.0)), ('ir', [(-18.4, 1.25)]), ('parar', 7, 'olhar', (-12.0, 5.0)), ('ir', [(-18.35, 0.0)])]),
    dict(id='nilo', nome='Nilo', titulo='vigia', n='A', H=1.70, vel=1.2, fase=5, inicio=(23.4, -1.0), passos=[
        ('parar', 14, 'vigiar', (45.0, -8.0)), ('ir', [(23.3, 1.0)]), ('parar', 12, 'vigiar', (45.0, 8.0)),
        ('ir', [(22.2, 2.5), (19.6, 3.4)]), ('parar', 10, 'vigiar', (19.6, 30.0)), ('ir', [(22.2, 2.5), (23.3, 1.0), (23.4, -1.0)])]),
    dict(id='bento', nome='Bento', titulo='moço do convés', n='A', H=1.64, vel=1.0, fase=3, inicio=(-10.0, 2.3), passos=[
        ('parar', 16, 'esfregar', (-10.0, 1.0)), ('ir', [(-8.6, 2.5), (-5.9, 2.4)]), ('parar', 14, 'esfregar', (-5.9, 1.0)),
        ('ir', [(-3.0, 2.3), (0.0, 2.3), (0.0, -2.3)]), ('parar', 16, 'esfregar', (-1.5, -2.3)),
        ('ir', [(0.0, 2.3), (-3.0, 2.3), (-5.9, 2.4), (-8.6, 2.5), (-10.0, 2.3)])]),
    dict(id='joca', nome='Joca', titulo='gajeiro', n='A', H=1.76, vel=1.15, fase=9, inicio=(1.0, -5.1), passos=[
        ('parar', 18, 'puxar', (1.0, -8.0)), ('ir', [(0.6, -2.7), (2.0, -1.9)]), ('parar', 14, 'puxar', (2.0, 0.0)),
        ('ir', [(0.6, -2.7), (1.0, -5.1)])]),
    dict(id='ze', nome='Zé', titulo='carregador', n='A', H=1.58, vel=1.05, fase=14, carry=True, inicio=(-4.8, 1.9), passos=[
        ('parar', 5, None, (-2.5, 0.0)), ('ir', [(-0.6, 2.3), (4.0, 2.15), (10.8, 2.15), (11.6, 0.6)]), ('parar', 6, None, (13.5, 0.0)),
        ('ir', [(10.8, 2.15), (4.0, 2.15), (-0.6, 2.3), (-4.8, 1.9), (-9.6, 1.6)]), ('parar', 6, None, (-11.5, 0.0)), ('ir', [(-4.8, 1.9)])]),
    dict(id='marta', nome='Marta', titulo='contramestra', n='A', H=1.72, vel=1.25, fase=21, inicio=(-9.8, -2.4), passos=[
        ('parar', 9, 'conversar', (-5.9, 2.4)), ('ir', [(-5.0, -2.3), (5.0, -2.1)]), ('parar', 9, 'olhar_ceu', (5.0, -9.0)),
        ('ir', [(-5.0, -2.3), (-5.6, 0.0), (-7.0, 4.9), (-12.9, 4.9), (-14.2, 2.2)]), ('parar', 10, 'olhar', (-18.0, 0.0)),
        ('ir', [(-12.9, 4.9), (-7.0, 4.9), (-5.6, 0.0), (-5.0, -2.3), (-9.8, -2.4)])]),
    dict(id='gaspar', nome='Gaspar', titulo='cozinheiro', n='B', H=1.62, vel=0.9, fase=2, robe=True, inicio=(13.85, 2.4), passos=[
        ('parar', 18, 'mexer', (15.6, 2.4)), ('ir', [(13.6, 0.3), (15.3, -1.65)]), ('parar', 16, 'trabalhar', (15.6, -2.9)), ('ir', [(13.6, 0.3), (13.85, 2.4)])]),
    dict(id='aurelio', nome='Capitão Aurélio', titulo='capitão', n='B', H=1.82, vel=1.0, fase=11, inicio=(-19.5, 0.0), passos=[
        ('parar', 18, 'ler', (-17.0, 0.0)), ('ir', [(-20.0, 1.6), (-22.0, 2.4), (-25.3, 3.0)]), ('parar', 14, 'olhar_ceu', (-32.0, 3.0)),
        ('ir', [(-22.0, 2.4), (-20.0, 1.6), (-19.5, 0.0), (-20.0, -1.6), (-21.5, -4.2)]), ('parar', 12, 'olhar', (-21.5, -6.0)), ('ir', [(-20.0, -1.6), (-19.5, 0.0)])]),
    dict(id='otto', nome='Otto', titulo='intendente', n='C', H=1.70, vel=1.0, fase=7, inicio=(-3.0, -1.0), passos=[
        ('parar', 14, 'anotar', (-3.6, -3.2)), ('ir', [(4.6, -1.2)]), ('parar', 12, 'anotar', (4.8, -2.7)), ('ir', [(12.8, -1.0)]),
        ('parar', 10, 'olhar', (13.4, -3.0)), ('ir', [(4.6, -1.2), (-3.0, -1.0)])]),
]

SEGS = D['colisao']; OBST = D['obstaculos']
def dist_seg(px, pz, s):
    x1, z1, x2, z2 = s[:4]; vx, vz = x2 - x1, z2 - z1; L2 = vx * vx + vz * vz or 1
    t = max(0, min(1, ((px - x1) * vx + (pz - z1) * vz) / L2))
    return math.hypot(px - x1 - vx * t, pz - z1 - vz * t)
def livre(x, z):
    g = ground(x, z)
    for s in SEGS:
        if s[4] < 900 and s[4] < g + 0.5: continue
        if dist_seg(x, z, s) < 0.5: return 'parede %s' % [round(v, 1) for v in s]
    for (ox, oz, r) in OBST:
        if math.hypot(x - ox, z - oz) < r + 0.22: return 'objeto %s' % [ox, oz, r]
    return None

def montar(n):
    zl = P.NIVEIS[n['n']]['z']
    W = lambda q: (round(P.XC + q[0], 3), round(zl + q[1], 3))
    carry = n.get('carry'); robe = n.get('robe'); heavy = n['H'] < 1.45
    stride = 15 if robe else (20 if (heavy or carry) else 24); frames = 26 if carry else (24 if heavy else 30)
    sp_anim = vel_anim(n['H'], stride, frames)
    pos = W(n['inicio']); t = 0.0; segs = []; erros = []
    for p in n['passos']:
        if p[0] == 'parar':
            segs.append(dict(t=round(t, 3), d=p[1], tipo='parar', x=pos[0], z=pos[1], anim=p[2], olhar=list(W(p[3])))); t += p[1]
        else:
            for q in p[1]:
                q = W(q); L = math.hypot(q[0] - pos[0], q[1] - pos[1])
                if L < 0.01: continue
                k = 0.0
                while k <= L:
                    x = pos[0] + (q[0] - pos[0]) * k / L; z = pos[1] + (q[1] - pos[1]) * k / L
                    e = livre(x, z)
                    if e: erros.append(f"{n['id']}: ({x - P.XC:.1f}, {z - zl:.1f}) bate em {e}")
                    k += 0.2
                d = L / n['vel']
                segs.append(dict(t=round(t, 3), d=round(d, 3), tipo='ir', x=pos[0], z=pos[1], x2=q[0], z2=q[1])); t += d
                pos = q
    if math.hypot(pos[0] - W(n['inicio'])[0], pos[1] - W(n['inicio'])[1]) > 0.05: erros.append(f"{n['id']}: a rota não volta ao início")
    for s in segs:
        if s['tipo'] == 'parar':
            e = livre(s['x'], s['z'])
            if e: erros.append(f"{n['id']}: parado em ({s['x'] - P.XC:.1f}, {s['z'] - zl:.1f}) bate em {e}")
    out = dict(id=n['id'], nome=n['nome'], titulo=n['titulo'], url=f"/assets/characters/npcs/npc_{n['id']}.glb", ciclo=round(t, 3), fase=n.get('fase', 0),
               andar='walk_carregar' if carry else 'walk', parado='idle_carregar' if carry else 'idle', vel_anim=round(sp_anim, 3), passos=segs)
    return out, erros

def main():
    todos, erros = [], []
    for n in NPCS:
        o, e = montar(n); todos.append(o); erros += e
        print(f"{n['id']:<9} {n['n']} ciclo {o['ciclo']:6.1f} s  {len(o['passos'])} trechos")
    if erros:
        print('\n'.join(erros)); sys.exit(1)
    json.dump(dict(npcs=todos), open(os.path.join(PASTA, 'npcs.json'), 'w'), ensure_ascii=False, indent=1)
    print('npcs.json ok')

if __name__ == '__main__':
    main()
