"""Mapa pronto do navio (galeão "Albatroz Rubro"): relevo, colisão, canhões, passagens entre os conveses, luzes.

A planta (casco, alturas, paredes, móveis) está em navio_planta.py; o Blender lê a mesma planta (fontes/blender/navio_cenario.py).

Rodar:  python3 fontes/mapas/navio_gerar.py
Saídas: public/assets/maps/navio/dados.json, vida.json, mistura_a.png, mistura_b.png
        mapas/prontos/navio.json  (com map.canhoes e map.passagens, que o servidor confere)
        /tmp/navio_planta.png     (prévia vista de cima, para conferir)
"""
import base64, json, math, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import navio_planta as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'public', 'assets', 'maps', 'navio')
os.makedirs(OUT, exist_ok=True)
X0 = -P.EXT; SPAN = P.SIZE + 2 * P.EXT; NG = int(round(SPAN / P.RES)) + 1
NOME = 'Navio: galeão Albatroz Rubro'

def relevo():
    H = np.full((NG, NG), P.SEA, np.float64)
    zA = P.NIVEIS['A']['z']
    for j in range(NG):
        z = X0 + j * P.RES; v = z - zA
        if abs(v) > 8: continue
        for i in range(NG):
            x = X0 + i * P.RES; u = x - P.XC
            h = P.piso_A(u, v)
            if h is not None: H[j, i] = h
    return H

def mundo(n, u, v): return P.W(n, u, v)
def piso(n, u, v):
    if n == 'A': return P.piso_A(u, v) or P.DK
    return P.NIVEIS[n]['y']

def colisao():
    segs = []
    for n, u1, v1, u2, v2, top in P.paredes():
        x1, z1 = mundo(n, u1, v1); x2, z2 = mundo(n, u2, v2)
        segs.append([round(x1, 3), round(z1, 3), round(x2, 3), round(z2, 3), 999 if n != 'A' else round(top, 2)])
    obst = []
    for f in P.moveis():
        col = f.get('col')
        if not col: continue
        x, z = mundo(f['n'], f['u'], f['v'])
        if col[0] == 'c': obst.append([round(x, 2), round(z, 2), col[1]]); continue
        _, hx, hz, h = col
        A = math.radians(f['a'] + 90)
        def L(dx, dz): return (x + math.cos(A) * dx + math.sin(A) * dz, z - math.sin(A) * dx + math.cos(A) * dz)
        cs = [L(-hx, -hz), L(hx, -hz), L(hx, hz), L(-hx, hz)]
        top = piso(f['n'], f['u'], f['v']) + h
        for a, b in zip(cs, cs[1:] + cs[:1]): segs.append([round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3), round(top, 2)])
    return segs, obst

def celulas(H):
    out = []
    for j in range(P.SQ):
        for i in range(P.SQ):
            x, z = (i + 0.5) * P.G, (j + 0.5) * P.G
            dentro = False
            for n in ('A', 'B', 'C'):
                u = x - P.XC; v = z - P.NIVEIS[n]['z']
                f = P.hw if n == 'A' else P.hwB if n == 'B' else P.hwC
                if abs(v) < f(u): dentro = True
            out.append('p' if dentro else 'a')
    return ''.join(out)

def canhoes_mundo():
    out = []
    for c in P.CANHOES:
        x, z = mundo(c['nivel'], c['u'], c['v']); ox, oz = mundo(c['nivel'], *c['operador'])
        out.append(dict(id=c['id'], nome=c['nome'], nivel=c['nivel'], x=round(x, 2), z=round(z, 2), ry=round(c['ry'], 4), arco=c['arco'],
                        op=[round(ox, 2), round(oz, 2)], boca=[round(q, 2) for q in c['boca']],
                        alcance=P.CANHAO['alcance'], bonus=P.CANHAO['bonus'], dano=P.CANHAO['dano'], media=P.CANHAO['media'], tipo=P.CANHAO['tipo']))
    return out

def passagens_mundo():
    out = []
    for p in P.PASSAGENS:
        n, u, v, r = p['de']; x, z = mundo(n, u, v)
        n2, u2, v2, deg = p['para']; x2, z2 = mundo(n2, u2, v2)
        out.append(dict(x=round(x, 2), z=round(z, 2), r=r, nivel=n, nome=p['nome'], icone=p['icone'], custo=p['custo'],
                        para=dict(x=round(x2, 2), z=round(z2, 2), nivel=n2, ry=round(math.radians(90 - deg), 4))))
    return out

def mistura():
    # o chão do relevo fica quase todo escondido (pisos de madeira por cima); onde aparecer, é madeira escura
    n = 512
    A = np.zeros((n, n, 3)); A[..., 2] = 1.0
    Bm = np.zeros((n, n, 3)); Bm[..., 1] = 0.35
    Image.fromarray((A * 255).astype(np.uint8)).save(os.path.join(OUT, 'mistura_a.png'))
    Image.fromarray((Bm * 255).astype(np.uint8)).save(os.path.join(OUT, 'mistura_b.png'))

def main():
    H = relevo()
    segs, obst = colisao()
    mistura()
    hq = np.clip(np.round(H * 100), -32000, 32000).astype('<i2')
    zA = P.NIVEIS['A']['z']
    spawn = dict(x=P.XC - 5.6, z=zA)
    salas = []
    for n, f, u0, u1 in (('B', P.hwB, P.B_U0, P.B_U1), ('C', P.hwC, P.C_U0, P.C_U1)):
        z = P.NIVEIS[n]['z']; salas.append([P.XC + u0 - 2, z - 9, P.XC + u1 + 2, z + 9])
    casco = [[round(u, 2), round(P.hw_agua(u), 3)] for u in np.linspace(P.U_POPA, P.U_PROA, 54)]
    tex_dir = os.path.join(OUT, 'tex')
    tex_glb = sorted(f for f in os.listdir(tex_dir) if f not in ('agua_n.png', 'espuma.png')) if os.path.isdir(tex_dir) else []
    dados = dict(
        versao=2, nome=NOME, quadrados=P.SQ, ext=P.EXT, res=P.RES, n=NG, x0=X0,
        relevo=base64.b64encode(hq.tobytes()).decode(),
        agua=dict(rio=0.0, lab=-999, salas=salas, cor=[0.05, 0.19, 0.29], fundo=[0.01, 0.06, 0.12]),
        texturas=dict(lama='tabuas.jpg', musgo='tabuas.jpg', caverna='tabuas.jpg', piso='tabuas.jpg', rocha='tabuas.jpg',
                      escalas=[4.0, 4.0, 4.0, 4.0], limo=[0.1, 0.08, 0.06], sombra=0.5, molhado=False),
        glb='navio.glb',
        fundo=dict(chao=[0.02, 0.1, 0.17], chao_y=-0.6),
        ceu=dict(dia='ceu_dia.webp', noite='ceu_noite.webp', tarde='ceu_tarde.webp', raio=1300, y=5.6, luar=0.07),
        tex_glb=tex_glb,
        vida='vida.json', npcs='npcs.json',
        colisao=segs, obstaculos=obst, vegetacao=[], bioma='mar', spawn=spawn,
        # o navio: mar com ondas, balanço (o mundo de fora balança ao contrário; o navio e quem está nele ficam parados),
        # espuma no casco e esteira; os conveses B e C ficam escondidos até a câmera entrar neles
        navio=dict(pivo=[P.XC, 0.0, zA], regioes=P.REGIOES, casco=casco, u0=P.U_POPA, u1=P.U_PROA,
                   balanco=dict(rolagem=2.1, arfagem=0.75, subida=0.14), velocidade=1.4,
                   ondas=[[0.32, 26.0, 0.35, 1.0], [0.2, 15.0, -0.5, 1.15], [0.12, 8.5, 1.2, 1.3], [0.07, 4.6, 2.2, 1.6]]),
    )
    with open(os.path.join(OUT, 'dados.json'), 'w') as f: json.dump(dados, f, separators=(',', ':'))
    # gaivotas em volta dos mastros e a fumaça da chaminé da cozinha
    vida = dict(gaivotas=dict(n=7, c=[P.XC + 2, zA], r=[16, 38], y=[22.0, 40.0]),
                fumaca=[[round(P.XC + 16.0, 2), round(P.FC + 2.35, 2), round(zA + 2.7, 2), 'chamine']])
    json.dump(vida, open(os.path.join(OUT, 'vida.json'), 'w'))
    # céu: o mesmo panorama do mar aberto de Letarion (o horizonte já vem pintado)
    for k in ('dia', 'tarde', 'noite'):
        src = os.path.join(ROOT, 'public', 'assets', 'maps', 'letarion', f'ceu_{k}.webp')
        dst = os.path.join(OUT, f'ceu_{k}.webp')
        if not os.path.exists(dst): shutil.copy(src, dst)
    L = P.luzes()
    pronto = dict(map=dict(name=NOME, w=P.SQ, h=P.SQ, walls=[], doors=[], lights=[], hasImage=False, floorMode='tiles',
                           terrain=dict(biome='mar', cells=celulas(H)), spawn=spawn, cenario='navio',
                           canhoes=canhoes_mundo(), passagens=passagens_mundo()), ents=L)
    with open(os.path.join(ROOT, 'mapas', 'prontos', 'navio.json'), 'w') as f: json.dump(pronto, f, ensure_ascii=False)
    print('relevo %dx%d min %.1f max %.1f | colisão %d | obstáculos %d | canhões %d | passagens %d | luzes %d'
          % (NG, NG, H.min(), H.max(), len(segs), len(obst), len(P.CANHOES), len(P.PASSAGENS), len(L)))
    print('dados.json %.0f KB' % (os.path.getsize(os.path.join(OUT, 'dados.json')) / 1024))
    previa(segs, obst, L)

def previa(segs, obst, L):
    S = 8; img = Image.new('RGB', (int(P.SIZE * S), int(P.SIZE * S)), (18, 40, 60)); d = ImageDraw.Draw(img)
    T = lambda x, z: (x * S, z * S)
    for n, cor in (('A', (120, 84, 50)), ('B', (90, 64, 40)), ('C', (70, 52, 34))):
        f = P.hw if n == 'A' else P.hwB if n == 'B' else P.hwC
        z0 = P.NIVEIS[n]['z']
        pts = [T(P.XC + u, z0 + f(u)) for u in np.linspace(-27, 26, 80)] + [T(P.XC + u, z0 - f(u)) for u in np.linspace(26, -27, 80)]
        d.polygon(pts, fill=cor)
    for s in segs: d.line([T(s[0], s[1]), T(s[2], s[3])], fill=(255, 90, 90), width=1)
    for x, z, r in obst: d.ellipse([x * S - r * S, z * S - r * S, x * S + r * S, z * S + r * S], outline=(120, 220, 255))
    for c in canhoes_mundo():
        d.ellipse([c['op'][0] * S - 4, c['op'][1] * S - 4, c['op'][0] * S + 4, c['op'][1] * S + 4], fill=(255, 220, 0))
        d.line([T(c['x'], c['z']), T(c['x'] + math.sin(c['ry']) * 3, c['z'] + math.cos(c['ry']) * 3)], fill=(255, 255, 0), width=2)
    for p in passagens_mundo():
        r = p['r'] * S; d.ellipse([p['x'] * S - r, p['z'] * S - r, p['x'] * S + r, p['z'] * S + r], outline=(80, 255, 80), width=2)
        q = p['para']; d.ellipse([q['x'] * S - 5, q['z'] * S - 5, q['x'] * S + 5, q['z'] * S + 5], fill=(80, 255, 80))
    for l in L: d.ellipse([l['x'] * S - 5, l['z'] * S - 5, l['x'] * S + 5, l['z'] * S + 5], fill=(255, 180, 60))
    img.crop((int(30 * S), int(30 * S), int(112 * S), int(128 * S))).save('/tmp/navio_planta.png')

if __name__ == '__main__':
    main()
