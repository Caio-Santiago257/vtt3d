"""Texturas do navio (galeão Albatroz Rubro), pintadas por código, no mesmo estilo das de Letarion
(luz e sombra das juntas assadas na cor, porque o material do jogo é de desenho; as principais com normal map).

Reaproveita as funções de fontes/mapas/letarion_texturas.py (madeira, metais, tecidos, livros, tapete, globo, mapa)
e acrescenta as do navio:
  conves      tábuas compridas do convés, calafeto de piche preto nas emendas e cavilhas de madeira
  casco       costado de tábuas corridas (fiadas), escuro e gasto pelo mar; casco_vermelho e casco_ocre (faixas pintadas)
  vela        lona das velas: panos costurados na vertical, remendos e manchas de sal
  corda       cabo torcido (cânhamo)
  grade       xadrez das escotilhas (ripas cruzadas com o escuro do porão)
  bandeira    vermelha com o albatroz branco e a borda dourada
  quadro_navio  pintura de um galeão no mar (cabine do capitão)
  mar_janela  o mar visto pelas janelas de popa (de dia; mar_janela_noite à noite, com luar)
  tijolo_forno, palha, cobre_panela, polvora (barril com marca), mapa_mesa (carta náutica)
Saída: public/assets/maps/navio/tex/
Rodar: python3 fontes/mapas/navio_texturas.py
"""
import math, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import letarion_texturas as LT
from letarion_texturas import pn, hexc, sstep, assa, normal_de

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'public', 'assets', 'maps', 'navio', 'tex')
os.makedirs(OUT, exist_ok=True)
LT.OUT = OUT
save, save_n = LT.save, LT.save_n

def tabuado(nome, n, m, tabuas, c0, c1, seed, piche='#15100c', junta_px=3.5, emenda=True, cavilhas=True, forca=4.0, gasto=0.0):
    """tábuas compridas ao longo de x (m colunas), 'tabuas' fiadas na altura; piche nas juntas"""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:m] / np.array([n, m])[:, None, None]
    g = np.sin((y * tabuas * 5 + pn(n, 0.5, seed, m=m) * 1.4 + pn(n, 0.1, seed + 1, m=m) * 0.2) * math.pi * 2) * 0.5 + 0.5
    fibra = ndimage.uniform_filter1d(pn(n, 0.02, seed + 2, m=m), 60, axis=1, mode='wrap')
    fibra = (fibra - fibra.min()) / (fibra.max() - fibra.min() + 1e-9)
    t = (0.3 + 0.45 * fibra + 0.25 * g ** 3)[..., None]
    col = hexc(c0)[None, None] * (1 - t) + hexc(c1)[None, None] * t
    pid = np.floor(y * tabuas).astype(int) % tabuas
    tom = r.uniform(0.82, 1.12, tabuas)[pid]
    col = col * tom[..., None]
    h = g * 0.3 + fibra * 0.5
    dy = np.abs((y * tabuas) - np.round(y * tabuas)) * n / tabuas
    junta = dy
    if emenda:
        cut = r.random(tabuas)[pid]; L = r.choice([0.5, 1.0], tabuas)[pid]
        cx = ((x - cut) % L) / L
        junta = np.minimum(dy, np.minimum(cx, 1 - cx) * m * L)
    gap = sstep(junta_px * 0.4, junta_px, junta)
    col = col * gap[..., None] + hexc(piche) * (1 - gap[..., None]); h = h * gap - (1 - gap) * 0.5
    if cavilhas and emenda:
        pr = np.zeros((n, m))
        for k in range(tabuas):
            c = r.random(); yc = (k + 0.5) / tabuas; Lk = r.choice([0.5, 1.0])
            for xc0 in np.arange(0, 1, Lk):
                for dx in (0.008, Lk - 0.008):
                    xc = (c + xc0 + dx) % 1
                    pr += np.exp(-((((x - xc + 0.5) % 1 - 0.5) * m) ** 2 + (((y - yc + 0.5) % 1 - 0.5) * n) ** 2) / (2.6 ** 2))
        pr = np.clip(pr, 0, 1)
        col = col * (1 - pr[..., None] * 0.35) + hexc('#c9a070') * pr[..., None] * 0.12
    if gasto:
        sal = np.clip((pn(n, 0.15, seed + 7, m=m) - 0.55) * 3, 0, 1) * gasto
        col = col * (1 - sal[..., None] * 0.25) + hexc('#cfc8b8') * sal[..., None] * 0.2
    manch = pn(n, 0.08, seed + 8, m=m)
    col = col * (0.88 + 0.18 * manch[..., None])
    col, nm = assa(col, h * forca, 1.0, luz=0.25)
    save(nome + '.jpg', col); save_n(nome + '_n.png', nm)

def casco_pintado(nome, base, seed):
    """fiadas pintadas (faixas do costado): tinta gasta deixando a madeira aparecer"""
    n, m = 512, 1024
    y, x = np.mgrid[0:n, 0:m] / np.array([n, m])[:, None, None]
    tab = 4
    dy = np.abs((y * tab) - np.round(y * tab)) * n / tab
    gap = sstep(1.2, 3.0, dy)
    tinta = hexc(base)[None, None] * (0.85 + 0.2 * pn(n, 0.05, seed, m=m)[..., None])
    gasto = np.clip((pn(n, 0.06, seed + 1, m=m) * 0.7 + pn(n, 0.015, seed + 2, m=m) * 0.3 - 0.62) * 4, 0, 1)
    mad = hexc('#4a3020') * (0.8 + 0.3 * pn(n, 0.02, seed + 3, m=m)[..., None])
    col = tinta * (1 - gasto[..., None]) + mad * gasto[..., None]
    col = col * gap[..., None] + hexc('#120c08') * (1 - gap[..., None])
    col, nm = assa(col, gap * 1.0 - gasto * 0.2, 1.0, luz=0.22)
    save(nome + '.jpg', col)

def vela():
    """lona: panos verticais costurados, remendos, sal e sujeira nas bordas (a vela inteira usa a textura uma vez)"""
    W, H = 1024, 1024
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    panos = 9
    px = (x * panos) % 1
    cost = np.exp(-((np.minimum(px, 1 - px) * W / panos) / 2.2) ** 2)
    trama = (np.sin(x * W * math.pi / 1.5) * np.sin(y * H * math.pi / 1.5)) * 0.5 + 0.5
    base = hexc('#e9dfc6') * (0.9 + 0.08 * trama[..., None]) * (0.9 + 0.12 * pn(H, 0.2, 301, m=W)[..., None])
    pid = np.floor(x * panos)
    tom = 0.94 + 0.08 * ((np.sin(pid * 12.9898) * 43758.5453) % 1)
    col = base * tom[..., None]
    col = col * (1 - cost[..., None] * 0.28)
    # remendos
    r = np.random.default_rng(302)
    for _ in range(5):
        cx, cy, w, h = r.uniform(0.15, 0.85), r.uniform(0.2, 0.85), r.uniform(0.05, 0.1), r.uniform(0.05, 0.09)
        msk = (np.abs(x - cx) < w / 2) & (np.abs(y - cy) < h / 2)
        borda = msk & ((np.abs(np.abs(x - cx) - w / 2) < 0.003) | (np.abs(np.abs(y - cy) - h / 2) < 0.003))
        col = np.where(msk[..., None], col * np.array([0.93, 0.9, 0.84]), col)
        col = np.where(borda[..., None], col * 0.72, col)
    # tralha (bainha) nas bordas, mais escura, e sujeira embaixo
    b = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    col = col * (1 - 0.3 * (b < 0.018)[..., None]) * (0.86 + 0.14 * sstep(0.0, 0.25, 1 - y)[..., None] ** 0.2)
    sal = np.clip((pn(H, 0.1, 303, m=W) - 0.6) * 2, 0, 1) * (y > 0.5)
    col = col * (1 - sal[..., None] * 0.1)
    # ilhoses no alto (onde a vela amarra na verga)
    for k in range(16):
        cx = (k + 0.5) / 16
        d = np.hypot((x - cx) * W, (y - 0.03) * H)
        col = np.where((d < 5)[..., None], np.array([0.35, 0.3, 0.24]), col)
    save('vela.jpg', col)

def corda():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n
    s = np.sin((x * 3 + y * 6) * math.pi * 2) * 0.5 + 0.5
    col = hexc('#8a7048') * (0.55 + 0.55 * s[..., None] ** 0.7) * (0.9 + 0.15 * pn(n, 0.05, 311)[..., None])
    save('corda.jpg', col)

def grade():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n
    k = 6
    gx = np.abs((x * k) % 1 - 0.5); gy = np.abs((y * k) % 1 - 0.5)
    ripa_x = gy > 0.3; ripa_y = gx > 0.3
    fundo = hexc('#0c0907')
    mad = hexc('#7a5634') * (0.85 + 0.25 * pn(n, 0.05, 321)[..., None])
    col = np.where((ripa_x | ripa_y)[..., None], mad, fundo)
    col = np.where((ripa_x & ripa_y)[..., None], mad * 1.12, col)
    save('grade.jpg', col)

def bandeira():
    W, H = 768, 512
    img = Image.new('RGB', (W, H), (150, 26, 30)); d = ImageDraw.Draw(img)
    ouro = (222, 180, 80)
    d.rectangle([0, 0, W - 1, H - 1], outline=ouro, width=18)
    # albatroz estilizado de asas abertas
    cx, cy = W // 2, H // 2 + 10
    asa = [(cx, cy), (cx - 90, cy - 70), (cx - 200, cy - 90), (cx - 300, cy - 60), (cx - 210, cy - 40), (cx - 120, cy + 5), (cx - 40, cy + 25)]
    d.polygon(asa, fill=(245, 240, 230)); d.polygon([(2 * cx - a, b) for a, b in asa], fill=(245, 240, 230))
    d.ellipse([cx - 38, cy - 30, cx + 38, cy + 50], fill=(245, 240, 230))
    d.ellipse([cx - 26, cy - 72, cx + 26, cy - 22], fill=(245, 240, 230))
    d.polygon([(cx - 6, cy - 50), (cx + 60, cy - 42), (cx - 4, cy - 32)], fill=ouro)
    d.ellipse([cx + 4, cy - 56, cx + 12, cy - 48], fill=(30, 20, 20))
    d.polygon([(cx - 30, cy + 45), (cx, cy + 110), (cx + 30, cy + 45)], fill=(245, 240, 230))
    for k in range(5):   # estrelas
        x = 90 + k * 147; y = 70 if k % 2 == 0 else 440
        d.regular_polygon((x, y, 16), 5, fill=ouro) if hasattr(d, 'regular_polygon') else d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=ouro)
    arr = np.asarray(img, float) / 255
    tr = (np.sin(np.arange(W) * math.pi / 2) * 0.5 + 0.5)[None, :, None] * 0.06
    arr = arr * (0.94 + tr) * (0.9 + 0.12 * pn(H, 0.2, 331, m=W)[..., None])
    save('bandeira.jpg', arr)

def ceu_mar(W, H, noite=False, seed=340):
    """faixa de céu e mar (a vista das janelas e o fundo do quadro)"""
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    hz = 0.52
    if noite:
        ceu = hexc('#0a1430') * (1 - y[..., None] / hz * 0.4) + hexc('#1c2c5a') * (y[..., None] / hz) * 0.6
        mar = hexc('#06101e') * (1 + 0.5 * pn(H, 0.05, seed, m=W)[..., None])
    else:
        ceu = hexc('#5f9ad8') * (1 - y[..., None] / hz) + hexc('#cfe2f0') * (y[..., None] / hz)
        mar = hexc('#1f4f78') * (0.85 + 0.3 * pn(H, 0.05, seed, m=W)[..., None])
    onda = np.sin(x * 60 + pn(H, 0.2, seed + 1, m=W) * 9) * np.exp(-((y - hz) * 6))
    mar = mar + np.clip(onda, 0, 1)[..., None] * (0.12 if not noite else 0.05)
    col = np.where((y < hz)[..., None], ceu, mar)
    if noite:
        r = np.random.default_rng(seed)
        for _ in range(140):
            sx, sy = r.random(), r.random() * hz * 0.95
            col = np.where((np.hypot((x - sx) * W, (y - sy) * H) < 1.2)[..., None], np.array([0.9, 0.92, 1.0]), col)
        lx = 0.7; brilho = np.exp(-((x - lx) * 18) ** 2) * (y > hz) * (0.5 + 0.5 * np.sin(y * 300)) * 0.5
        col = col + brilho[..., None] * np.array([0.7, 0.75, 0.9])
        col = np.where((np.hypot((x - lx) * W, (y - 0.2) * H) < 18)[..., None], np.array([0.95, 0.95, 0.88]), col)
    else:
        nuv = np.clip((pn(H, 0.12, seed + 3, m=W) - 0.55) * 3, 0, 1) * (y < hz * 0.85) * sstep(0, 0.3, y)
        col = col * (1 - nuv[..., None] * 0.6) + nuv[..., None] * 0.6
    return col

def mar_janela():
    save('mar_janela.jpg', ceu_mar(1024, 512))
    save('mar_janela_noite.jpg', ceu_mar(1024, 512, noite=True))

def quadro_navio():
    W, H = 768, 560
    col = ceu_mar(W, H, seed=350)
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    hz = int(H * 0.52)
    # galeão de perfil
    cx, cy = W // 2, hz + 30
    d.polygon([(cx - 230, cy - 40), (cx + 190, cy - 30), (cx + 240, cy - 70), (cx + 150, cy + 30), (cx - 180, cy + 30), (cx - 240, cy - 80)], fill=(70, 40, 24))
    d.rectangle([cx - 236, cy - 120, cx - 160, cy - 40], fill=(80, 46, 28))
    d.line([(cx - 225, cy - 55), (cx + 200, cy - 45)], fill=(170, 40, 40), width=8)
    for k, (mx, mh) in enumerate([(-120, 260), (20, 300), (140, 230)]):
        d.line([(cx + mx, cy - 40), (cx + mx, cy - 40 - mh)], fill=(60, 36, 20), width=7)
        for j, (vy, vw) in enumerate([(0.25, 70), (0.6, 56)]):
            top = cy - 40 - mh + int(mh * vy) - 40
            d.polygon([(cx + mx - vw, top), (cx + mx + vw, top), (cx + mx + vw + 10, top + 90), (cx + mx - vw - 10, top + 90)], fill=(236, 226, 200), outline=(140, 120, 90))
    d.polygon([(cx + 240, cy - 70), (cx + 330, cy - 130), (cx + 236, cy - 64)], fill=(60, 36, 20))
    arr = np.asarray(img, float) / 255
    arr = ndimage.gaussian_filter(arr, (1.2, 1.2, 0))
    pincel = pn(H, 0.01, 351, m=W)
    arr = arr * (0.88 + 0.2 * pincel[..., None])
    # moldura dourada
    y, x = np.mgrid[0:H, 0:W]
    b = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y))
    arr = np.where((b < 30)[..., None], hexc('#b48a3a') * (0.75 + 0.35 * np.sin(b / 30 * math.pi))[..., None], arr)
    save('quadro_navio.jpg', arr)

def mapa_mesa():
    """carta náutica: costas, rosa dos ventos e linhas de rumo"""
    W, H = 1024, 768
    img = Image.new('RGB', (W, H), (226, 206, 160)); d = ImageDraw.Draw(img)
    r = np.random.default_rng(361)
    tinta = (70, 50, 30)
    # costas: contornos irregulares
    for _ in range(4):
        cx, cy, R = r.uniform(100, W - 100), r.uniform(100, H - 100), r.uniform(60, 160)
        pts = []
        for k in range(40):
            a = k / 40 * math.pi * 2; rr = R * (0.7 + 0.5 * r.random())
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8))
        d.polygon(pts, fill=(200, 178, 120), outline=tinta)
    cx, cy = W * 0.62, H * 0.55
    for k in range(32):
        a = k / 32 * math.pi * 2
        d.line([(cx, cy), (cx + math.cos(a) * 900, cy + math.sin(a) * 900)], fill=(160, 120, 90) if k % 4 else (150, 50, 40), width=1)
    for k in range(8):
        a = k / 8 * math.pi * 2; R = 90 if k % 2 == 0 else 50
        d.polygon([(cx + math.cos(a) * R, cy + math.sin(a) * R), (cx + math.cos(a + 0.4) * 16, cy + math.sin(a + 0.4) * 16), (cx, cy), (cx + math.cos(a - 0.4) * 16, cy + math.sin(a - 0.4) * 16)], fill=tinta if k % 2 == 0 else (150, 50, 40))
    d.ellipse([cx - 100, cy - 100, cx + 100, cy + 100], outline=tinta, width=2)
    # rota tracejada e um X
    px, py = 120, 640
    for k in range(18):
        nx, ny = px + 40, py - 18 + 10 * math.sin(k)
        if k % 2 == 0: d.line([(px, py), (nx, ny)], fill=(150, 40, 30), width=3)
        px, py = nx, ny
    d.line([(px - 14, py - 14), (px + 14, py + 14)], fill=(150, 40, 30), width=5); d.line([(px - 14, py + 14), (px + 14, py - 14)], fill=(150, 40, 30), width=5)
    arr = np.asarray(img, float) / 255
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    borda = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    arr = arr * (0.75 + 0.25 * sstep(0, 0.12, borda))[..., None] * (0.9 + 0.12 * pn(H, 0.1, 362, m=W)[..., None])
    save('mapa_mesa.jpg', arr)

def tijolo_forno():
    n = 512
    ids, dist = LT.cursos(n, (0.125,), (0.22, 0.26), 371)
    bloco = sstep(1.5, 6.0, dist)
    col = hexc('#8a3a24')[None, None] * (0.8 + 0.4 * ids[..., None]) * (0.9 + 0.15 * pn(n, 0.05, 372)[..., None])
    fuligem = sstep(0.4, 0.9, np.mgrid[0:n, 0:n][0] / n * -1 + 1) * 0.0
    arg = hexc('#9a9080')
    col = col * bloco[..., None] + arg * (1 - bloco[..., None])
    col, nm = assa(col, bloco * 3, 1.0, luz=0.35)
    save('tijolo_forno.jpg', col)

def palha():
    n = 512; r = np.random.default_rng(381)
    img = Image.new('RGB', (n, n), (150, 120, 60)); d = ImageDraw.Draw(img)
    for _ in range(2600):
        x, y = r.uniform(0, n), r.uniform(0, n); a = r.uniform(0, math.pi); L = r.uniform(20, 70)
        c = tuple(int(v) for v in (r.uniform(170, 230), r.uniform(140, 190), r.uniform(60, 100)))
        d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=c, width=2)
    save('palha.jpg', np.asarray(img, float) / 255)

def polvora():
    """barril de pólvora: aduelas e a marca em brasa"""
    W, H = 512, 512
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    ad = 10; px = (x * ad) % 1
    junta = np.minimum(px, 1 - px) * W / ad
    col = hexc('#6a4428') * (0.8 + 0.3 * ((np.sin(np.floor(x * ad) * 9.1) * 437.5) % 1)[..., None]) * (0.9 + 0.15 * pn(H, 0.05, 391, m=W)[..., None])
    col = col * sstep(0.5, 2.5, junta)[..., None] * 0.9 + 0.1 * col
    aro = (np.abs(y - 0.12) < 0.04) | (np.abs(y - 0.88) < 0.04) | (np.abs(y - 0.3) < 0.025) | (np.abs(y - 0.7) < 0.025)
    col = np.where(aro[..., None], hexc('#2a2626') * (0.8 + 0.3 * pn(H, 0.03, 392, m=W)[..., None]), col)
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for cx in (W * 0.25, W * 0.75):
        d.ellipse([cx - 46, H * 0.5 - 46, cx + 46, H * 0.5 + 46], outline=(30, 20, 14), width=6)
        d.text((cx - 10, H * 0.5 - 14), 'P', fill=(30, 20, 14))
        d.line([(cx - 20, H * 0.5 + 24), (cx + 20, H * 0.5 - 24)], fill=(30, 20, 14), width=6)
    save('polvora.jpg', np.asarray(img, float) / 255)

def cobre_panela():
    n = 256
    m = pn(n, 0.08, 401)
    col = hexc('#b8643a') * (0.75 + 0.4 * m[..., None])
    col = col + np.clip(pn(n, 0.02, 402) - 0.7, 0, 1)[..., None] * 0.6
    save('cobre_panela.jpg', col)

def main():
    for src, dst in [('letarion/tex/agua_n.png', 'agua_n.png'), ('letarion/tex/espuma.png', 'espuma.png')]:
        shutil.copy(os.path.join(ROOT, 'public', 'assets', 'maps', src), os.path.join(OUT, dst))
    LT.madeira('madeira', '#2a1a0e', '#62401f', seed=21, forca=5)                 # vigas, cavernas, mastros
    LT.madeira('moveis', '#3a1c0e', '#8a4a26', seed=23, nos=False, forca=3)        # móveis polidos (cabine do capitão)
    LT.madeira('madeira_clara', '#6a4a2c', '#b08a5a', seed=24, forca=4)           # tábuas novas, escaler, caixotes
    tabuado('conves', 1024, 1024, 8, '#6a4a2c', '#b08656', 501, gasto=0.7)        # convés: madeira lavada pelo mar
    tabuado('tabuas', 1024, 1024, 8, '#4a2e18', '#8a5a32', 502, gasto=0.2)        # pisos de baixo, mais escuros
    tabuado('casco', 512, 1024, 4, '#2a1a10', '#5a3a22', 503, piche='#0a0705', cavilhas=False, gasto=0.5, forca=5)
    tabuado('forro', 512, 1024, 6, '#3a2616', '#6a4628', 504, cavilhas=False, forca=3)   # forro de dentro do costado
    casco_pintado('casco_vermelho', '#7a1c18', 511); casco_pintado('casco_ocre', '#b08a2e', 512); casco_pintado('casco_preto', '#1a1614', 513)
    vela(); corda(); grade(); bandeira(); mar_janela(); quadro_navio(); mapa_mesa(); tijolo_forno(); palha(); polvora(); cobre_panela()
    LT.latao(); LT.ferro(); LT.couro(); LT.saco()
    LT.tecido('tecido_azul.jpg', '#2a3a7a'); LT.tecido('tecido_vermelho.jpg', '#8a2228', seed=102); LT.tecido('tecido_creme.jpg', '#e6d8b8', seed=103)
    LT.tecido('lona_rede.jpg', '#c8b894', seed=104)
    LT.lombadas(); LT.globo(); LT.pergaminho()
    LT.tapete('tapete_vermelho.jpg', '#7a1c1c', '#3a1010', '#d0aa52', 81)
    LT.janela()
    print('texturas:', sorted(os.listdir(OUT)))

if __name__ == '__main__':
    main()
