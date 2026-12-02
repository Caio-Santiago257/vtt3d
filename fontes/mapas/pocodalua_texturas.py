"""Texturas do Poço da Lua, pintadas por código (numpy + Pillow). Usa as ferramentas de letarion_texturas.py.

Clima: floresta densa e um pouco corrompida, à noite; o santuário em volta do poço guarda a luz da lua.
Paleta: verdes-azulados escuros na mata, roxo onde a corrupção avança, pedra cinza-azulada com musgo,
madeira laqueada vermelha nos arcos (como nos santuários das referências) e o brilho ciano do poço.

Chão (papéis do terreno): terra (lama), musgo, folhas (folhas mortas arroxeadas), lajes (piso do santuário), rocha.
Peças: pedra (+_n), casca, casca_antiga (a árvore-mãe), laca (arcos), madeira, corda,
       copa_azul, copa_escura, copa_roxa, galhos (espinhos secos), cipo (cipós pendurados), samambaia, capim,
       runa_pedra (entalhes que brilham), circulo (círculo de runas no chão), agua_lua e agua_brilho (o poço), feixe (raio de luar)
Céu: ceu_noite / ceu_tarde / ceu_dia (panoramas com a copa das árvores no horizonte e a lua cheia)
Saída: public/assets/maps/poco/  (tex/ e os céus)
Rodar: python3 fontes/mapas/pocodalua_texturas.py
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(__file__))
import letarion_texturas as LT
from letarion_texturas import pn, hexc, sstep, assa, voronoi, cursos

ROOT = LT.ROOT
PASTA = os.path.join(ROOT, 'public', 'assets', 'maps', 'poco')
OUT = os.path.join(PASTA, 'tex')
os.makedirs(OUT, exist_ok=True)
LT.OUT = OUT
save, save_n = LT.save, LT.save_n

def img(path): return np.asarray(Image.open(path).convert('RGB'), float) / 255
def grade(arr, mul, add=(0, 0, 0), gamma=1.0):
    return np.clip(arr ** gamma * np.array(mul) + np.array(add), 0, 1)

# ---------------------------------------------------------------- chão
def chao():
    est = os.path.join(ROOT, 'public', 'assets', 'maps', 'estrada', 'tex')
    # terra escura e fria (a mesma terra da Encruzilhada, mais úmida e azulada)
    import shutil; shutil.copy(os.path.join(est, 'agua_n.png'), os.path.join(OUT, 'agua_n.png'))   # o jogo sempre carrega
    save('terra.jpg', grade(img(os.path.join(est, 'terra.jpg')), (0.62, 0.6, 0.66), gamma=1.15))
    save('rocha.jpg', grade(img(os.path.join(est, 'rocha.jpg')), (0.66, 0.7, 0.78), gamma=1.1))
    # musgo: tufos densos, verde-azulado
    n = 1024
    a = pn(n, 0.05, 301) * 0.5 + pn(n, 0.015, 302) * 0.35 + pn(n, 0.006, 303) * 0.15
    tufo = sstep(0.35, 0.75, a)
    col = hexc('#1d3a30')[None, None] * (1 - tufo[..., None]) + hexc('#3f6b4a')[None, None] * tufo[..., None]
    col = col * (0.8 + 0.35 * pn(n, 0.12, 304)[..., None])
    pont = np.clip((pn(n, 0.004, 305) - 0.72) * 5, 0, 1)
    col = col + pont[..., None] * np.array([0.08, 0.12, 0.1])
    col, _ = assa(col, a * 6, 1.0, luz=0.3)
    save('musgo.jpg', col)
    # folhas mortas: camada de folhas pequenas, marrons e algumas arroxeadas (a corrupção)
    r = np.random.default_rng(311)
    im = Image.new('RGB', (n, n), (38, 30, 30)); d = ImageDraw.Draw(im)
    cores = [(92, 64, 44), (70, 48, 36), (110, 80, 50), (64, 44, 60), (84, 52, 78), (52, 40, 34), (120, 96, 62)]
    for _ in range(5200):
        cx, cy = r.random(2) * n; L = r.uniform(14, 30); ang = r.uniform(0, 6.283); w = L * r.uniform(0.32, 0.5)
        c = np.array(cores[int(r.integers(len(cores)))]) * r.uniform(0.7, 1.15)
        pts = [(cx, cy), (cx + math.cos(ang + 0.55) * w, cy + math.sin(ang + 0.55) * w), (cx + math.cos(ang) * L, cy + math.sin(ang) * L), (cx + math.cos(ang - 0.55) * w, cy + math.sin(ang - 0.55) * w)]
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if 0 <= cx + ox + 30 and cx + ox - 30 <= n and 0 <= cy + oy + 30 and cy + oy - 30 <= n:
                    q = [(x + ox, y + oy) for x, y in pts]
                    d.polygon(q, fill=tuple(int(v) for v in np.clip(c, 0, 255)))
                    d.line([q[0], q[2]], fill=tuple(int(v * 0.6) for v in np.clip(c, 0, 255)), width=1)
    col = np.asarray(im, float) / 255
    col = col * (0.75 + 0.35 * pn(n, 0.1, 312)[..., None])
    save('folhas.jpg', col)
    # lajes do santuário: pedras irregulares cinza-azuladas, musgo nas juntas
    idx, borda, d1, tom = voronoi(n, 40, 321)
    b = borda * n + (pn(n, 0.02, 322) - 0.5) * 7
    laje = sstep(2.0, 7.0, b)
    sup = pn(n, 0.12, 323) * 0.6 + pn(n, 0.04, 324) * 0.4
    t = tom[idx]
    col = hexc('#8d949a')[None, None] * (0.78 + 0.34 * t[..., None]) * (0.88 + 0.18 * sup[..., None])
    gasta = np.clip((pn(n, 0.08, 325) - 0.6) * 3, 0, 1)
    col = col * (1 - gasta[..., None] * 0.15)
    junta = hexc('#2c4634') * (0.7 + 0.5 * pn(n, 0.02, 326))[..., None]
    col = col * laje[..., None] + junta * (1 - laje[..., None])
    musgo = np.clip((pn(n, 0.06, 327) - 0.62) * 3, 0, 1) * (1 - laje * 0.6)
    col = col * (1 - musgo[..., None] * 0.5) + hexc('#3b6248') * musgo[..., None] * 0.5
    col, nm = assa(col, laje * (0.9 + 0.1 * sup) * 18, 1.0, luz=0.32)
    save('lajes.jpg', col)

# ---------------------------------------------------------------- pedra entalhada (poço, menires, altares)
def pedra():
    n = 1024
    ids, dist = cursos(n, (0.166, 0.25), (0.22, 0.45), 401)
    bord = dist + (pn(n, 0.04, 402) - 0.5) * 14 + (pn(n, 0.015, 403) - 0.5) * 5
    bloco = sstep(3.0, 20.0, bord)
    sup = pn(n, 0.15, 404) * 0.55 + pn(n, 0.05, 405) * 0.35 + pn(n, 0.02, 406) * 0.1
    tons = np.stack([ids, np.roll(ids, 1, 0), ids * 0.8 + 0.2], -1)
    col = hexc('#8a9096')[None, None] * (1 + (tons - 0.5) * 0.3)
    col = col * (0.75 + 0.35 * sup[..., None])
    musgo = np.clip((pn(n, 0.1, 407) - 0.55) * 3.2, 0, 1)
    musgo = np.maximum(musgo * (0.5 + 0.5 * (1 - bloco)), (1 - bloco) * 0.6)
    mcol = hexc('#35603f') * (0.7 + 0.5 * pn(n, 0.01, 408))[..., None]
    col = col * (1 - musgo[..., None] * 0.75) + mcol * musgo[..., None] * 0.75
    col = col * (0.55 + 0.45 * bloco[..., None])
    col, nm = assa(col, (bloco * (0.85 + 0.15 * sup) + musgo * 0.1) * 22, 1.0, luz=0.4)
    save('pedra.jpg', col); save_n('pedra_n.png', nm)

def runas_glifos(d, cx, cy, s, r, w=3, cor=255):
    """um glifo arcano: traços retos e arcos (inventados, nenhum alfabeto real)"""
    k = int(r.integers(3, 6))
    pts = [(cx + r.uniform(-1, 1) * s, cy + r.uniform(-1, 1) * s) for _ in range(k)]
    for i in range(k - 1): d.line([pts[i], pts[i + 1]], fill=cor, width=w)
    if r.random() < 0.6:
        rr = s * r.uniform(0.3, 0.7); d.arc([cx - rr, cy - rr, cx + rr, cy + rr], r.uniform(0, 180), r.uniform(200, 360), fill=cor, width=w)
    if r.random() < 0.5:
        q = pts[int(r.integers(k))]; d.ellipse([q[0] - w * 1.3, q[1] - w * 1.3, q[0] + w * 1.3, q[1] + w * 1.3], fill=cor)

def glow_de(im, raio=6, forca=1.0):
    a = np.asarray(im.convert('L'), float) / 255
    g = ndimage.gaussian_filter(a, raio) * 2.2 + ndimage.gaussian_filter(a, raio * 3) * 1.2
    return np.clip(a + g * forca, 0, 1)

def runa_pedra():
    """entalhe de espiral e runas que brilham (preto = transparente no modo aditivo)"""
    n = 512; r = np.random.default_rng(501)
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
    # espiral dupla no centro (como as pedras com espiral da referência)
    pts = []
    for k in range(260):
        t = k / 259; a = t * 4.2 * math.pi; rr = 14 + t * 150
        pts.append((n / 2 + math.cos(a) * rr, n * 0.42 + math.sin(a) * rr * 0.92))
    d.line(pts, fill=255, width=7)
    for k in range(4): runas_glifos(d, n / 2 + (k - 1.5) * 92, n * 0.86, 30, r, w=5)
    g = glow_de(im, 5, 0.8)
    col = np.stack([g * 0.55, g * 0.92, g * 1.0], -1)
    save('runa_pedra.png', col)

def circulo():
    """círculo de runas no chão em volta do poço (aditivo; o jogo faz girar)"""
    n = 1024; r = np.random.default_rng(511); c = n / 2
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
    for rr, w in ((500, 6), (462, 3), (330, 5), (300, 2), (150, 3)):
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=255, width=w)
    # faixa de runas entre os dois anéis de fora
    N = 28
    for k in range(N):
        a = k / N * 2 * math.pi; rr = 481
        gl = Image.new('L', (60, 60), 0); gd = ImageDraw.Draw(gl); runas_glifos(gd, 30, 30, 16, r, w=4)
        gl = gl.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        im.paste(255, (int(c + math.cos(a) * rr - 30), int(c + math.sin(a) * rr - 30)), gl)
    # estrela de oito pontas (dois quadrados) e crescentes nas pontas
    for off in (0, math.pi / 4):
        q = [(c + math.cos(off + k * math.pi / 2) * 330, c + math.sin(off + k * math.pi / 2) * 330) for k in range(4)]
        d.line(q + [q[0]], fill=255, width=4)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8; x, y = c + math.cos(a) * 395, c + math.sin(a) * 395
        d.ellipse([x - 26, y - 26, x + 26, y + 26], fill=255)
        ox, oy = math.cos(a) * 12, math.sin(a) * 12
        d.ellipse([x - 22 + ox, y - 22 + oy, x + 22 + ox, y + 22 + oy], fill=0)
    # glifos menores no anel de dentro
    for k in range(12):
        a = k / 12 * 2 * math.pi + 0.2; x, y = c + math.cos(a) * 225, c + math.sin(a) * 225
        runas_glifos(d, x, y, 18, r, w=3)
    g = glow_de(im, 4, 0.6)
    fora = np.hypot(*np.mgrid[0:n, 0:n] - c) > 512
    g[fora] = 0
    col = np.stack([g * 0.55, g * 0.88, g * 1.0], -1)
    save('circulo.png', col)

def agua():
    n = 512; y, x = (np.mgrid[0:n, 0:n] - n / 2) / (n / 2)
    rr = np.hypot(x, y); a = np.arctan2(y, x)
    sw = np.sin(a * 3 + rr * 9 + pn(n, 0.2, 601) * 3) * 0.5 + 0.5
    sw2 = np.sin(a * 5 - rr * 14 + pn(n, 0.1, 602) * 4) * 0.5 + 0.5
    k = sw * 0.6 + sw2 * 0.4
    centro = np.clip(1 - rr, 0, 1) ** 1.6
    col = hexc('#0c3a6a')[None, None] * (1 - k[..., None]) + hexc('#3fb6e8')[None, None] * k[..., None]
    col = col + centro[..., None] * np.array([0.55, 0.75, 0.8])
    save('agua_lua.jpg', np.clip(col, 0, 1))
    # brilho em espiral por cima (aditivo, gira ao contrário)
    br = np.clip((np.sin(a * 4 + rr * 12) * 0.5 + 0.5) ** 6 * np.clip(1.1 - rr, 0, 1) * 1.3, 0, 1)
    br = br + np.clip((pn(n, 0.03, 603) - 0.8) * 5, 0, 1) * (rr < 1) * 0.8
    save('agua_brilho.png', np.stack([br * 0.6, br * 0.9, br], -1))
    # raio de luar: degradê vertical com faixas suaves
    W, H = 128, 512
    yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    lado = np.sin(xx * math.pi) ** 2
    fx = 0.7 + 0.3 * np.sin(xx * 6 * math.pi + 1.3)
    v = lado * fx * (yy ** 1.4)      # mais forte embaixo (v = 1 no fundo da imagem)
    save('feixe.png', np.stack([v * 0.55, v * 0.85, v], -1))

# ---------------------------------------------------------------- madeira, corda, cascas
def madeiras():
    LT.madeira('laca', '#5a1010', '#9a2a1e', seed=701, nos=False, forca=2.5)
    m = img(os.path.join(OUT, 'laca.jpg'))
    gasto = np.clip((pn(m.shape[0], 0.05, 702) - 0.62) * 3, 0, 1)[..., None]
    m = m * (1 - gasto) + gasto * hexc('#3a2418') * (0.8 + 0.3 * m)
    save('laca.jpg', m)
    try: os.remove(os.path.join(OUT, 'laca_n.png'))
    except OSError: pass
    LT.madeira('madeira', '#1e1410', '#4a3624', seed=703, forca=5)
    try: os.remove(os.path.join(OUT, 'madeira_n.png'))
    except OSError: pass
    # corda trançada (shimenawa)
    n = 256; y, x = np.mgrid[0:n, 0:n] / n
    s = np.abs(np.sin((x * 6 + y * 3) * math.pi)) ** 0.6
    col = hexc('#b89a62')[None, None] * (0.55 + 0.5 * s[..., None]) * (0.9 + 0.15 * pn(n, 0.03, 711)[..., None])
    save('corda.jpg', col)

def cascas():
    for nome, c0, c1, sulcos, seed, roxo in (('casca.jpg', '#1d1a1e', '#4a4448', 12, 801, 0.0), ('casca_antiga.jpg', '#18141c', '#3e3446', 8, 802, 1.0)):
        n = 512; y, x = np.mgrid[0:n, 0:n] / n
        su = ndimage.uniform_filter1d(pn(n, 0.06, seed), 40, axis=0, mode='wrap')
        s = np.abs(np.sin((x * sulcos + su * 3.2) * math.pi)) ** 0.7
        placa = pn(n, 0.03, seed + 1)
        t = (0.25 + 0.55 * s + 0.2 * placa)[..., None]
        col = hexc(c0)[None, None] * (1 - t) + hexc(c1)[None, None] * t
        lique = np.clip((pn(n, 0.12, seed + 2, beta=2.6) - 0.6) * 3.0, 0, 1)[..., None]
        col = col * (1 - lique * 0.6) + hexc('#4f6e5a') * lique * 0.6
        if roxo:   # veios de corrupção: rachaduras finas arroxeadas
            q = pn(128, 0.3, seed + 3, beta=3.0, m=n)
            q = np.asarray(Image.fromarray((q * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255   # esticado na vertical: segue os sulcos
            v = ndimage.gaussian_filter((np.abs(q - 0.5) < 0.01).astype(float), 1.0) * 1.6
            col = col + np.clip(v, 0, 1)[..., None] * np.array([0.3, 0.08, 0.42])
        col, _ = assa(col, s * 4, 1.0, luz=0.32)
        save(nome, col)

# ---------------------------------------------------------------- folhagem (cartões com transparência)
def folhas_card(nome, cores, seed, n=512, folhas=1500, forma='oval', escuro=0.0, borda=0.0):
    r = np.random.default_rng(seed)
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cs = [hexc(c) for c in cores]
    for i in range(folhas):
        # massa arredondada: mais folhas no meio, contorno recortado nas bordas
        while True:
            px, py = r.random(2)
            if (px - 0.5) ** 2 + ((py - 0.55) * 1.15) ** 2 < 0.2: break
        cx, cy = px * n, py * n
        L = r.uniform(20, 38) * n / 512; a = r.uniform(0, 6.283); w = L * (0.42 if forma == 'oval' else 0.22)
        dark = 1 - escuro * (1 - (1 - py) * 0.9) * (i / folhas < 0.5)
        c = cs[int(r.integers(len(cs)))] * r.uniform(0.7, 1.15) * dark
        cc = tuple(int(v * 255) for v in np.clip(c, 0, 1)) + (255,)
        p = [(cx, cy), (cx + math.cos(a + 0.5) * w, cy + math.sin(a + 0.5) * w), (cx + math.cos(a) * L, cy + math.sin(a) * L), (cx + math.cos(a - 0.5) * w, cy + math.sin(a - 0.5) * w)]
        d.polygon(p, fill=cc)
    # luz de cima (topo mais claro) e borda de luar
    a = np.asarray(im, float) / 255
    yy = np.linspace(1.15, 0.7, n)[:, None]
    a[..., :3] *= yy[..., None]
    if borda:
        al = a[..., 3]; ed = np.clip(al - ndimage.uniform_filter(al, 9), 0, 1) * borda
        a[..., :3] += ed[..., None] * np.array([0.35, 0.55, 0.7])
    save(nome, np.clip(a, 0, 1))

def galhos():
    """galhos secos com espinhos (a corrupção): traços escuros com transparência"""
    n = 512; r = np.random.default_rng(901)
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def ramo(x, y, a, L, w, prof):
        x2, y2 = x + math.cos(a) * L, y + math.sin(a) * L
        d.line([(x, y), (x2, y2)], fill=(34, 26, 36, 255), width=max(1, int(w)))
        for k in range(int(L / 9)):
            t = r.random(); sx, sy = x + (x2 - x) * t, y + (y2 - y) * t; sa = a + r.choice([-1, 1]) * r.uniform(0.6, 1.2)
            d.line([(sx, sy), (sx + math.cos(sa) * 6, sy + math.sin(sa) * 6)], fill=(60, 30, 70, 255), width=1)
        if prof > 0:
            for _ in range(2): ramo(x2, y2, a + r.uniform(-0.7, 0.7), L * 0.68, w * 0.65, prof - 1)
    for _ in range(4): ramo(n / 2 + r.uniform(-40, 40), n - 4, -math.pi / 2 + r.uniform(-0.6, 0.6), 150, 7, 4)
    save('galhos.png', np.asarray(im, float) / 255)

def cipo():
    """cipós pendurados (salgueiro corrompido): fios verticais com folhinhas; as pontas brilham roxo"""
    W, H = 256, 512; r = np.random.default_rng(911)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(26):
        x = r.uniform(6, W - 6); L = r.uniform(0.5, 1.0) * H; ph = r.uniform(0, 6)
        pts = [(x + math.sin(y / 60 + ph) * 5, y) for y in np.linspace(0, L, 40)]
        d.line(pts, fill=(52, 34, 70, 255), width=2)
        for (px, py) in pts[2::2]:
            t = py / H
            c = np.array([0.26, 0.2, 0.34]) * (1 - t) + np.array([0.62, 0.32, 0.86]) * t
            s = r.uniform(3, 6)
            d.ellipse([px - s, py - s * 0.6, px + s, py + s * 0.6], fill=tuple(int(v * 255) for v in c) + (255,))
    save('cipo.png', np.asarray(im, float) / 255)

def plantas():
    est = os.path.join(ROOT, 'public', 'assets', 'maps', 'estrada', 'tex')
    for src, dst, mul in (('samambaia.png', 'samambaia.png', (0.45, 0.62, 0.6)), ('capim.png', 'capim.png', (0.4, 0.55, 0.52))):
        a = np.asarray(Image.open(os.path.join(est, src)).convert('RGBA'), float) / 255
        a[..., :3] = np.clip(a[..., :3] * np.array(mul), 0, 1)
        save(dst, a)

# ---------------------------------------------------------------- céu: panorama com a lua cheia e a copa da floresta em volta
def ceu():
    W, H = 4096, 2048
    lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi      # +90 no alto
    lon = (np.arange(W) + 0.5) / W * 2 * math.pi
    LA, LO = np.meshgrid(lat, lon, indexing='ij')
    alt = LA / (math.pi / 2)
    rng = np.random.default_rng(1001)
    # silhueta da floresta no horizonte: copas recortadas (ruído de várias escalas)
    def perfil(seed, base, amp):
        x = np.arange(W) / W
        p = np.zeros(W)
        for k, (f, a) in enumerate(((5, 1.0), (19, 0.5), (61, 0.35), (170, 0.22))):
            ph = np.random.default_rng(seed + k).random(64) * 6.283
            p += a * sum(np.sin(x * 2 * math.pi * f * (1 + j * 0.013) + ph[j]) for j in range(3)) / 3
        return base + p * amp
    for nome, topo, meio, hor, luz_lua, est in (('noite', '#02040c', '#0a1430', '#1c2a4a', 1.0, 1.0),
                                                 ('tarde', '#1c2448', '#7a5a78', '#e8a070', 0.25, 0.0),
                                                 ('dia', '#3b6fb8', '#8db6e0', '#d8e6ee', 0.0, 0.0)):
        t1 = np.clip(alt, 0, 1) ** 0.55
        c = hexc(hor)[None, None] * (1 - t1[..., None]) + hexc(meio)[None, None] * t1[..., None]
        t2 = np.clip((alt - 0.35) / 0.65, 0, 1)[..., None]
        c = c * (1 - t2) + hexc(topo) * t2
        if est:
            s = rng.random((H, W)); est_m = (s > 0.9993) * rng.uniform(0.4, 1.0, (H, W))
            est_m += (s > 0.99993) * 1.0
            est_m = ndimage.gaussian_filter(est_m, 0.7) * 3
            via = np.exp(-((LA - 0.35 * np.sin(LO * 1.0 + 0.4)) / 0.16) ** 2) * (0.5 + 0.5 * pn(512, 0.08, 1002, m=1024)[np.minimum(np.arange(H) * 512 // H, 511)][:, np.arange(W) * 1024 // W])
            c = c + (est_m[..., None] * np.array([0.9, 0.95, 1.0]) + via[..., None] * np.array([0.05, 0.06, 0.1])) * (alt > 0.02)[..., None]
            # nuvens finas iluminadas pela lua
            nv = np.clip((pn(512, 0.15, 1003, m=1024) - 0.58) * 2.5, 0, 1)
            nv = np.asarray(Image.fromarray((nv * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), float) / 255
            c = c * (1 - nv[..., None] * 0.35 * (alt > 0)[..., None]) + nv[..., None] * np.array([0.12, 0.15, 0.24]) * (alt > 0)[..., None]
        # a lua: cheia, alta a sudeste, com halo
        lx, la = math.radians(120), math.radians(38)
        dd = np.arccos(np.clip(np.sin(LA) * math.sin(la) + np.cos(LA) * math.cos(la) * np.cos(LO - lx), -1, 1))
        rl = math.radians(2.6)
        disco = sstep(rl, rl * 0.92, dd)
        mares = 0.82 + 0.18 * pn(256, 0.2, 1004)[np.clip(((LA - la) / rl * 128 + 128).astype(int), 0, 255), np.clip(((LO - lx) / rl * 128 + 128).astype(int), 0, 255)]
        halo = np.exp(-(dd / math.radians(9)) ** 2) * 0.35 + np.exp(-(dd / math.radians(30)) ** 2) * 0.12
        if luz_lua:
            c = c + halo[..., None] * np.array([0.45, 0.6, 0.85]) * luz_lua
            c = c * (1 - disco[..., None]) + disco[..., None] * np.array([0.92, 0.95, 1.0]) * mares[..., None] * (0.4 + 0.6 * luz_lua)
        # copas no horizonte (duas camadas: perto mais alta e mais escura)
        for seed, base, amp, cor in ((1101, 0.07, 0.05, '#0e1a22'), (1102, 0.03, 0.08, '#050a0e')):
            p = perfil(seed, base, amp)
            alt_px = np.clip(p, -0.2, 0.5)[None, :]
            m = sstep(alt_px + 0.004, alt_px - 0.004, alt)
            cc = hexc(cor) * (1.0 if nome == 'noite' else 2.2 if nome == 'tarde' else 4.0)
            c = c * (1 - m[..., None]) + cc * m[..., None]
        c = np.where((alt < -0.02)[..., None], hexc('#03060a') * (1.0 if nome == 'noite' else 3.0), c)
        im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
        im.save(os.path.join(PASTA, 'ceu_%s.webp' % nome), quality=82)

def main():
    chao(); pedra(); runa_pedra(); circulo(); agua(); madeiras(); cascas()
    folhas_card('copa_azul.png', ['#1f4c5c', '#2e6e78', '#5aa4b0', '#9ad0d6'], 1201, borda=0.6)
    folhas_card('copa_escura.png', ['#0f2a26', '#16382f', '#22493a', '#1b3d44'], 1202, escuro=0.4, borda=0.25)
    folhas_card('copa_roxa.png', ['#2a1438', '#46205a', '#6a2e84', '#9a52b8', '#1c2a30'], 1203, borda=0.3)
    galhos(); cipo(); plantas()
    ceu()
    # mais leves: normal map menor; as aditivas (fundo preto) viram jpg
    Image.open(os.path.join(OUT, 'pedra_n.png')).resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'pedra_n.png'), optimize=True)
    for f in ('circulo', 'runa_pedra', 'agua_brilho', 'feixe'):
        Image.open(os.path.join(OUT, f + '.png')).convert('RGB').save(os.path.join(OUT, f + '.jpg'), quality=90); os.remove(os.path.join(OUT, f + '.png'))
    print('texturas:', sorted(os.listdir(OUT)))

if __name__ == '__main__':
    main()
