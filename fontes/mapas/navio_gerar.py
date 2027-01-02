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

NODATA = -32768
def camadas():
    """todos os pisos de cada célula (de baixo para cima): o fundo do mar e, dentro do casco, porão, bateria, convés,
    tombadilho/castelo e as rampas das escadas. Devolve (lista de camadas K x NG x NG, topo)"""
    cel = [[None] * NG for _ in range(NG)]
    K = 1
    for j in range(NG):
        v = X0 + j * P.RES - P.ZA
        if abs(v) > 11.5: continue
        for i in range(NG):
            u = X0 + i * P.RES - P.XC
            if u < P.U_POPA - 0.5 or u > P.U_PROA + 0.5: continue
            ps = P.pisos(u, v)
            if ps: cel[j][i] = ps; K = max(K, len(ps) + 1)
    L = np.full((K, NG, NG), NODATA, np.int32)
    L[0] = int(round(P.FUNDO * 100))
    for j in range(NG):
        for i in range(NG):
            ps = cel[j][i]
            if ps:
                for k, h in enumerate(ps): L[k + 1, j, i] = int(round(h * 100))
    topo = np.where(L > NODATA, L, -10 ** 9).max(0) / 100.0
    return L, topo

def colisao():
    segs = []
    for u1, v1, u2, v2, bot, top in P.paredes():
        x1, z1 = P.W(u1, v1); x2, z2 = P.W(u2, v2)
        segs.append([round(x1, 3), round(z1, 3), round(x2, 3), round(z2, 3), round(top, 2), round(bot, 2)])
    obst = []
    for f in P.moveis():
        col = f.get('col')
        if not col: continue
        x, z = P.W(f['u'], f['v']); y0 = P.y_de(f['n'], f['u'], f['v'])
        if col[0] == 'c': obst.append([round(x, 2), round(z, 2), col[1], round(y0, 2), round(y0 + (col[2] if len(col) > 2 else 1.6), 2)]); continue
        _, hx, hz, h = col
        A = math.radians(f['a'] + 90)
        def L(dx, dz): return (x + math.cos(A) * dx + math.sin(A) * dz, z - math.sin(A) * dx + math.cos(A) * dz)
        cs = [L(-hx, -hz), L(hx, -hz), L(hx, hz), L(-hx, hz)]
        for a, b in zip(cs, cs[1:] + cs[:1]): segs.append([round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3), round(y0 + h, 2), round(y0, 2)])
    return segs, obst

def celulas():
    out = []
    for j in range(P.SQ):
        for i in range(P.SQ):
            u = (i + 0.5) * P.G - P.XC; v = (j + 0.5) * P.G - P.ZA
            out.append('p' if abs(v) < P.hw_agua(u) else 'a')
    return ''.join(out)

def canhoes_mundo():
    out = []
    for c in P.CANHOES:
        x, z = P.W(c['u'], c['v']); ox, oz = P.W(*c['operador'])
        out.append(dict(id=c['id'], nome=c['nome'], nivel=c['nivel'], y=c['y'], x=round(x, 2), z=round(z, 2), ry=round(c['ry'], 4), arco=c['arco'],
                        op=[round(ox, 2), round(oz, 2)], boca=[round(q, 2) for q in c['boca']],
                        alcance=P.CANHAO['alcance'], bonus=P.CANHAO['bonus'], dano=P.CANHAO['dano'], media=P.CANHAO['media'], tipo=P.CANHAO['tipo']))
    return out

def mistura():
    # o chão do relevo fica quase todo escondido (pisos de madeira por cima); onde aparecer, é madeira escura
    n = 512
    A = np.zeros((n, n, 3)); A[..., 2] = 1.0
    Bm = np.zeros((n, n, 3)); Bm[..., 1] = 0.35
    Image.fromarray((A * 255).astype(np.uint8)).save(os.path.join(OUT, 'mistura_a.png'))
    Image.fromarray((Bm * 255).astype(np.uint8)).save(os.path.join(OUT, 'mistura_b.png'))

def main():
    L, topo = camadas()
    segs, obst = colisao()
    mistura()
    enc = lambda a: base64.b64encode(np.clip(a, -32768, 32767).astype('<i2').tobytes()).decode()
    hq = np.clip(np.round(topo * 100), -32000, 32000)
    sx, sz = P.W(P.SPAWN['u'], P.SPAWN['v'])
    spawn = dict(x=sx, z=sz, fy=P.SPAWN['y'])
    casco = [[round(u, 2), round(P.hw_agua(u), 3), round(P.quilha(u), 3)] for u in np.linspace(P.U_POPA, P.U_PROA, 71)]   # u, meia boca na linha d'água, fundo (quilha)
    tex_dir = os.path.join(OUT, 'tex')
    tex_glb = sorted(f for f in os.listdir(tex_dir) if f not in ('agua_n.png', 'espuma.png')) if os.path.isdir(tex_dir) else []
    conveses = [dict(id='T', nome='Topo (tudo)', piso=P.QD, corte=None),
                dict(id='A', nome='Convés principal e cabines', piso=P.DK, corte=round(P.QD - P.ESP - 0.05, 2)),
                dict(id='B', nome='Bateria', piso=P.YB, corte=round(P.DK - P.ESP - 0.05, 2)),
                dict(id='C', nome='Porão', piso=P.YC, corte=round(P.YB - P.ESP - 0.05, 2))]
    dados = dict(
        versao=3, nome=NOME, quadrados=P.SQ, ext=P.EXT, res=P.RES, n=NG, x0=X0,
        relevo=enc(hq), camadas=[enc(L[k]) for k in range(L.shape[0])],
        agua=dict(rio=0.0, lab=-999, cor=[0.05, 0.19, 0.29], fundo=[0.01, 0.06, 0.12]),
        texturas=dict(lama='tabuas.jpg', musgo='tabuas.jpg', caverna='tabuas.jpg', piso='tabuas.jpg', rocha='tabuas.jpg',
                      escalas=[4.0, 4.0, 4.0, 4.0], limo=[0.1, 0.08, 0.06], sombra=0.5, molhado=False),
        glb='navio.glb',
        fundo=dict(chao=[0.02, 0.1, 0.17], chao_y=-0.6),
        ceu=dict(dia='ceu_dia.webp', noite='ceu_noite.webp', tarde='ceu_tarde.webp', raio=1300, y=5.6, luar=0.07),
        tex_glb=tex_glb,
        vida='vida.json', npcs='npcs.json',
        colisao=segs, obstaculos=obst, vegetacao=[], bioma='mar', spawn=spawn,
        # o navio: uma estrutura só, com os conveses empilhados; o mestre escolhe até que convés vê (corte)
        navio=dict(pivo=[P.XC, 0.0, P.ZA], casco=casco, u0=P.U_POPA, u1=P.U_PROA, conveses=conveses,
                   balanco=dict(rolagem=2.1, arfagem=0.75, subida=0.14), velocidade=1.4,
                   ondas=[[0.32, 26.0, 0.35, 1.0], [0.2, 15.0, -0.5, 1.15], [0.12, 8.5, 1.2, 1.3], [0.07, 4.6, 2.2, 1.6]]),
    )
    dados['fase3'] = 'fase3.json'   # fase 3: texturas novas, relevo e sombra de contato (public/js/cenario-detalhe.js)
    with open(os.path.join(OUT, 'dados.json'), 'w') as f: json.dump(dados, f, separators=(',', ':'))
    vida = dict(gaivotas=dict(n=7, c=[P.XC + 2, P.ZA], r=[20, 46], y=[26.0, 46.0]),
                fumaca=[[round(P.XC + 26.5, 2), round(P.FC + 2.35, 2), round(P.ZA + 3.0, 2), 'chamine']])
    json.dump(vida, open(os.path.join(OUT, 'vida.json'), 'w'))
    for k in ('dia', 'tarde', 'noite'):
        src = os.path.join(ROOT, 'public', 'assets', 'maps', 'letarion', f'ceu_{k}.webp')
        dst = os.path.join(OUT, f'ceu_{k}.webp')
        if not os.path.exists(dst): shutil.copy(src, dst)
    Lz = P.luzes()
    pronto = dict(map=dict(name=NOME, w=P.SQ, h=P.SQ, walls=[], doors=[], lights=[], hasImage=False, floorMode='tiles',
                           terrain=dict(biome='mar', cells=celulas()), spawn=spawn, cenario='navio',
                           canhoes=canhoes_mundo(), passagens=[]), ents=Lz)
    with open(os.path.join(ROOT, 'mapas', 'prontos', 'navio.json'), 'w') as f: json.dump(pronto, f, ensure_ascii=False)
    print('camadas %d x %dx%d | colisão %d | obstáculos %d | canhões %d | luzes %d'
          % (L.shape[0], NG, NG, len(segs), len(obst), len(P.CANHOES), len(Lz)))
    print('dados.json %.0f KB' % (os.path.getsize(os.path.join(OUT, 'dados.json')) / 1024))
    previa(segs, obst, Lz)

def previa(segs, obst, L):
    """quatro plantas (porão, bateria, convés com cabines, topo): pisos, paredes e objetos de cada altura"""
    S = 9; box = (P.XC - 40, P.ZA - 13, P.XC + 40, P.ZA + 13)
    W_, H_ = int((box[2] - box[0]) * S), int((box[3] - box[1]) * S)
    img = Image.new('RGB', (W_, H_ * 4), (18, 40, 60)); d = ImageDraw.Draw(img)
    for k, (nome, y) in enumerate((('C', P.YC), ('B', P.YB), ('A', P.DK), ('T', P.QD))):
        oy = k * H_
        T = lambda x, z: ((x - box[0]) * S, (z - box[1]) * S + oy)
        for j in range(int(box[1] * 2), int(box[3] * 2)):
            for i in range(int(box[0] * 2), int(box[2] * 2)):
                x, z = i / 2, j / 2; ps = P.pisos(x - P.XC, z - P.ZA)
                ok = [h for h in ps if y - 0.3 <= h <= y + 0.3]
                ram = [h for h in ps if abs(h - y) > 0.3 and (y - 4.1 < h < y + 4.1) and h not in (P.YC, P.YB, P.DK, P.QD)]
                cor = (140, 100, 60) if ok else (200, 160, 60) if ram else None
                if cor: d.rectangle([T(x, z), T(x + 0.5, z + 0.5)], fill=cor)
        for s_ in segs:
            top, bot = s_[4], s_[5]
            if bot - 0.05 <= y + 0.5 <= top + 0.05 or (bot <= y + 1.0 < top):
                d.line([T(s_[0], s_[1]), T(s_[2], s_[3])], fill=(255, 80, 80), width=2)
        for x, z, r, bot, top in obst:
            if bot - 0.05 <= y + 0.5 <= top: d.ellipse([T(x - r, z - r), T(x + r, z + r)], outline=(120, 220, 255), width=2)
        for c in canhoes_mundo():
            if abs(c['y'] - y) < 0.3:
                ox, oz = c['op']; d.ellipse([T(ox - 0.4, oz - 0.4), T(ox + 0.4, oz + 0.4)], fill=(255, 220, 0))
        for l in L:
            if abs(l['fy'] - y) < 0.3 or (k == 3 and l['fy'] == P.QD): d.ellipse([T(l['x'] - 0.5, l['z'] - 0.5), T(l['x'] + 0.5, l['z'] + 0.5)], fill=(255, 180, 60))
        d.text((6, oy + 4), {'C': 'PORÃO', 'B': 'BATERIA', 'A': 'CONVÉS + CABINES (DK)', 'T': 'TOMBADILHO / CASTELO'}[nome], fill=(255, 255, 255))
        if k: d.line([(0, oy), (W_, oy)], fill=(255, 255, 255))
    img.save('/tmp/navio_planta.png')

if __name__ == '__main__':
    main()
