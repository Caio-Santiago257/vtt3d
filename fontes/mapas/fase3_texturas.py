"""Fase 3, piloto: texturas novas da praça do Poço da Lua e do convés principal do Navio (numpy + Pillow).

O Material Maker não roda neste servidor (precisa de placa de vídeo e tela, e o download do programa foi bloqueado aqui).
Os mesmos passos de um grafo do Material Maker foram feitos em código: ruídos e Voronoi -> altura -> normal e oclusão
tirados da altura -> cor com desgaste, sujeira, musgo, rachaduras e manchas. Os originais ficam intactos: tudo sai com
nome novo (_v2) e o jogo escolhe pelo dados.json (bloco "fase3").

Saídas (public/assets/maps/<mapa>/tex/):
  Poço:  lajes_v2.jpg + lajes_v2_n.jpg   lajes da praça: pedra com veios, lascas, rachaduras, polimento de passos, terra e musgo nas juntas
         pedra_v2.jpg + pedra_v2_n.jpg   pedra dos menires, do tablado e da borda: blocos lascados, musgo, líquen, escorridos
         terra_v2.jpg + chao_n.jpg       terra das trilhas com pedrinhas e raízes finas; normal de detalhe do chão
         macro.jpg                       variação de grande escala (R tom, G matiz, B manchas), lida pela posição no mundo
  Navio: conves_v2.jpg + conves_v2_n.jpg tábuas com tom próprio, veios, nós, pregos, piche nas emendas, arranhões, sal
         macro.jpg
Rodar: python3 fontes/mapas/fase3_texturas.py [poco|navio]
"""
import math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
import letarion_texturas as LT
from letarion_texturas import pn, hexc, sstep, voronoi, normal_de

ROOT = LT.ROOT
def pasta(mapa):
    o = os.path.join(ROOT, 'public', 'assets', 'maps', mapa, 'tex'); LT.OUT = o; return o

def save(nome, arr, q=88):
    img = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8))
    p = os.path.join(LT.OUT, nome)
    if nome.endswith('.png'): img.save(p, optimize=True)
    else: img.convert('RGB').save(p, quality=q, optimize=True, progressive=True)
def save_n(nome, nm): save(nome, nm * 0.5 + 0.5, q=92)

def cavidade(h, r=5, forca=1.0):
    """oclusão tirada da altura: fundo das juntas e rachaduras mais escuro"""
    c = np.clip(ndimage.gaussian_filter(h, r, mode='wrap') - h, 0, None)
    return 1 - np.clip(c * forca, 0, 0.75)

def luz_fraca(col, nm, k=0.18):
    """um pouco da luz do relevo na cor (o normal faz o resto no jogo): ajuda quem está em qualidade leve"""
    L = np.array([-0.4, 0.5, 0.77]); L /= np.linalg.norm(L)
    nl = np.clip(nm[..., 0] * L[0] - nm[..., 1] * L[1] + nm[..., 2] * L[2], 0, 1)
    return col * ((1 - k) + k * nl / L[2])[..., None]

def linhas_rachadura(n, seed, qtd=40, m=None):
    """rachaduras finas: caminhos aleatórios quebrados, periódicos"""
    m = m or n
    r = np.random.default_rng(seed); img = np.zeros((n, m))
    for _ in range(qtd):
        x, y = r.random() * m, r.random() * n; a = r.uniform(0, math.tau); L = int(r.integers(30, 140))
        for s in range(L):
            a += r.normal(0, 0.09); x = (x + math.cos(a) * 1.6) % m; y = (y + math.sin(a) * 1.6) % n
            img[int(y), int(x)] = 1
            if r.random() < 0.03:   # galhinho
                bx, by, ba = x, y, a + r.choice([-1, 1]) * r.uniform(0.6, 1.2)
                for _ in range(int(r.integers(6, 30))):
                    ba += r.normal(0, 0.1); bx = (bx + math.cos(ba) * 1.6) % m; by = (by + math.sin(ba) * 1.6) % n; img[int(by), int(bx)] = 0.7
    return np.clip(ndimage.gaussian_filter(img, 0.7, mode='wrap') * 2.2, 0, 1)

# ----------------------------------------------------------------------------- Poço
def lajes_v2():
    n = 1024
    idx, borda, d1, tom = voronoi(n, 34, 921)
    b = borda * n + (pn(n, 0.03, 922) - 0.5) * 9 + (pn(n, 0.008, 923) - 0.5) * 3      # borda irregular, lascada
    laje = sstep(3.0, 11.0, b)
    quina = sstep(3.0, 6.5, b)
    bisel = sstep(3.0, 9.0, b) * (1 - sstep(9.0, 16.0, b))
    grao = pn(n, 0.2, 924) * 0.45 + pn(n, 0.05, 925) * 0.35 + pn(n, 0.012, 926) * 0.2
    veio = np.abs(np.sin((np.mgrid[0:n, 0:n][1] / n * 7 + pn(n, 0.3, 927) * 3 + idx * 0.37) * math.pi)) ** 18  # veios claros por laje
    t = tom[idx]; t2 = np.random.default_rng(928).random(len(tom))[idx]
    frio, quente = hexc('#7f8a92'), hexc('#9a8f82')
    base = frio * (1 - t2[..., None]) * 1.0 + quente * t2[..., None]
    col = base * (0.62 + 0.55 * t[..., None]) * (0.78 + 0.34 * grao[..., None])
    col = col * (1 + bisel[..., None] * 0.14)
    col = col + veio[..., None] * 0.025 * laje[..., None]
    rach = linhas_rachadura(n, 929, 46) * laje
    polido = np.clip((pn(n, 0.18, 930) - 0.55) * 2.2, 0, 1) * laje          # onde se pisa mais: mais claro e liso
    col = col * (1 + polido[..., None] * 0.12)
    suj = (1 - quina) * 0.6 + np.clip((pn(n, 0.05, 931) - 0.62) * 2.5, 0, 1) * 0.35
    terra = hexc('#3a2f26') * (0.7 + 0.5 * pn(n, 0.01, 932))[..., None]
    col = col * (1 - suj[..., None] * 0.55) + terra * suj[..., None] * 0.55
    # musgo: nas juntas e subindo pela borda das lajes, e manchas de limo
    mz = np.clip((pn(n, 0.07, 933) - 0.45) * 2.6, 0, 1)
    musgo = np.clip((1 - laje) * (0.5 + 0.8 * mz) + mz * (1 - sstep(2, 20, b)) * 0.6, 0, 1)
    mcol = (hexc('#2f5a42') * (1 - pn(n, 0.02, 934)[..., None]) + hexc('#4d7a4e') * pn(n, 0.02, 934)[..., None]) * (0.75 + 0.4 * pn(n, 0.004, 935))[..., None]
    col = col * (1 - musgo[..., None] * 0.8) + mcol * musgo[..., None] * 0.8
    liq = np.clip((pn(n, 0.02, 936) - 0.7) * 5, 0, 1) * laje * (1 - musgo)   # líquen claro em pintas
    col = col * (1 - liq[..., None] * 0.35) + hexc('#b9bfa4') * liq[..., None] * 0.35
    col = col * (1 - rach[..., None] * 0.75)
    h = laje * (0.8 + 0.2 * grao) + 0.06 * grao - rach * 0.35 - (1 - quina) * 0.15 + musgo * 0.12 * (1 - laje)
    nm = normal_de(ndimage.gaussian_filter(h, 0.8, mode='wrap') * 20, 1.0)
    col = col * cavidade(h, 6, 3.0)[..., None]
    col = luz_fraca(col, nm, 0.16)
    save('lajes_v2.jpg', col); save_n('lajes_v2_n.jpg', nm)

def pedra_v2():
    n = 1024
    ids, dist = LT.cursos(n, (0.166, 0.25), (0.22, 0.45), 941)
    bord = dist + (pn(n, 0.04, 942) - 0.5) * 16 + (pn(n, 0.012, 943) - 0.5) * 6
    bloco = sstep(3.0, 16.0, bord)
    grao = pn(n, 0.15, 944) * 0.5 + pn(n, 0.05, 945) * 0.3 + pn(n, 0.015, 946) * 0.2
    lasca = np.clip((pn(n, 0.03, 947) - 0.7) * 4, 0, 1) * bloco                # buracos e lascas na face
    tons = np.stack([ids, np.roll(ids, 3, 0), ids * 0.7 + 0.3], -1)
    col = (hexc('#8a8f93')[None, None] * (1 - tons[..., :1]) + hexc('#978c80')[None, None] * tons[..., :1]) * (1 + (tons - 0.5) * 0.2) * (0.72 + 0.38 * grao[..., None])
    yv = np.mgrid[0:n, 0:n][0] / n
    escorre = ndimage.uniform_filter1d(np.clip((pn(n, 0.02, 948) - 0.5) * 3, 0, 1), 90, axis=0, mode='wrap')   # escorridos verticais de limo
    col = col * (1 - escorre[..., None] * 0.22)
    musgo = np.clip((pn(n, 0.09, 949) - 0.5) * 3.0, 0, 1)
    musgo = np.clip(np.maximum(musgo * (0.3 + 0.5 * (1 - bloco)), (1 - bloco) * 0.45), 0, 1)
    mcol = hexc('#33603f') * (0.7 + 0.5 * pn(n, 0.008, 950))[..., None]
    col = col * (1 - musgo[..., None] * 0.8) + mcol * musgo[..., None] * 0.8
    liq = np.clip((pn(n, 0.025, 951) - 0.72) * 5, 0, 1) * bloco
    col = col * (1 - liq[..., None] * 0.3) + hexc('#aab59a') * liq[..., None] * 0.3
    rach = linhas_rachadura(n, 952, 26) * bloco
    col = col * (1 - rach[..., None] * 0.5) * (1 - lasca[..., None] * 0.3)
    h = bloco * (0.85 + 0.15 * grao) - lasca * 0.25 - rach * 0.3 + musgo * 0.1
    nm = normal_de(ndimage.gaussian_filter(h, 0.8, mode='wrap') * 18, 1.0)
    col = col * cavidade(h, 7, 2.0)[..., None] * (0.72 + 0.28 * bloco[..., None])
    col = luz_fraca(col, nm, 0.2)
    save('pedra_v2.jpg', col); save_n('pedra_v2_n.jpg', nm)

def terra_v2():
    n = 1024
    base = pn(n, 0.2, 961) * 0.5 + pn(n, 0.05, 962) * 0.3 + pn(n, 0.012, 963) * 0.2
    col = hexc('#3e3834')[None, None] * (0.7 + 0.5 * base[..., None])
    col = col * (1 + (pn(n, 0.3, 964)[..., None] - 0.5) * np.array([0.1, 0.05, -0.05]))
    # pedrinhas
    r = np.random.default_rng(965); pe = np.zeros((n, n)); yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(420):
        cx, cy, rr = r.random() * n, r.random() * n, r.uniform(2, 7)
        x0, x1, y0, y1 = int(cx - rr - 1), int(cx + rr + 2), int(cy - rr - 1), int(cy + rr + 2)
        sx = np.arange(x0, x1) % n; sy = np.arange(y0, y1) % n
        gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        v = np.clip(1 - ((gx - cx) ** 2 + (gy - cy) ** 2) / rr ** 2, 0, 1) ** 0.6
        pe[np.ix_(sy, sx)] = np.maximum(pe[np.ix_(sy, sx)], v)
    pe = pe * (0.6 + 0.4 * (np.roll(pe, 2, 0) < pe))
    col = col * (1 - np.clip(pe * 3, 0, 1)[..., None] * 0.35) + np.clip(pe * 3, 0, 1)[..., None] * hexc('#5f5b57') * (0.55 + 0.5 * pe[..., None]) * 0.35
    raiz = linhas_rachadura(n, 966, 18)
    col = col * (1 - raiz[..., None] * 0.25) + hexc('#4a3426') * raiz[..., None] * 0.2
    folha = np.clip((pn(n, 0.015, 967) - 0.74) * 4, 0, 1)
    col = col * (1 - folha[..., None] * 0.5) + hexc('#5c3e4a') * folha[..., None] * 0.5
    h = base * 0.4 + pe * 0.8 + raiz * 0.25 + folha * 0.1
    nm = normal_de(ndimage.gaussian_filter(h, 0.7, mode='wrap') * 10, 1.0)
    col = col * cavidade(h, 4, 2.0)[..., None]
    col = luz_fraca(col, nm, 0.15)
    save('terra_v2.jpg', col); save_n('chao_n.jpg', nm)

def macro(seed):
    """variação de grande escala, lida pela posição no mundo (~1 imagem a cada 40 unidades): R tom, G matiz, B manchas"""
    n = 256
    R = 0.5 + (pn(n, 0.5, seed) - 0.5) * 0.9 + (pn(n, 0.15, seed + 1) - 0.5) * 0.4
    G = pn(n, 0.4, seed + 2)
    B = np.clip((pn(n, 0.12, seed + 3) - 0.6) * 3.5, 0, 1)
    save('macro.jpg', np.stack([np.clip(R, 0, 1), G, B], -1), q=92)

# ----------------------------------------------------------------------------- Navio
def conves_v2():
    n = m = 1024; tab = 8; seed = 971
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:m] / np.array([n, m])[:, None, None]
    pid = np.floor(y * tab).astype(int) % tab
    cut = r.random(tab)[pid]; L = r.choice([0.5, 1.0], tab)[pid]
    seg = np.floor(((x - cut) % 1) / L).astype(int)
    peca = (pid * 7 + seg * 3) % 29                                          # cada pedaço de tábua tem tom e veio próprios
    ptom = r.uniform(0.68, 1.24, 29)[peca]; pquente = r.uniform(-1, 1, 29)[peca]
    fase = r.random(29)[peca] * 10
    fibra = ndimage.uniform_filter1d(pn(n, 0.02, seed + 2, m=m), 70, axis=1, mode='wrap'); fibra = (fibra - fibra.min()) / (np.ptp(fibra) + 1e-9)
    anel = np.sin((y * tab * 6 + fase + pn(n, 0.5, seed + 3, m=m) * 1.6 + pn(n, 0.08, seed + 4, m=m) * 0.25) * math.pi * 2) * 0.5 + 0.5
    t = (0.28 + 0.42 * fibra + 0.3 * anel ** 4)[..., None]
    c0, c1 = hexc('#5e4228'), hexc('#b48a58')
    col = (c0 * (1 - t) + c1 * t) * ptom[..., None]
    col = col * (1 + pquente[..., None] * np.array([0.06, 0.0, -0.08]))
    # nós da madeira
    nos = np.zeros((n, m))
    for _ in range(26):
        cx, cy = r.random(), (int(r.integers(tab)) + r.uniform(0.3, 0.7)) / tab
        d = np.sqrt(((((x - cx + 0.5) % 1) - 0.5) * m / 1.8) ** 2 + ((((y - cy + 0.5) % 1) - 0.5) * n) ** 2)
        nos = np.maximum(nos, np.clip(1 - d / r.uniform(7, 14), 0, 1))
    col = col * (1 - nos[..., None] ** 1.5 * 0.55)
    # juntas com piche (ao comprido e nas emendas)
    dy = np.abs((y * tab) - np.round(y * tab)) * n / tab
    cx_ = ((x - cut) % L) / L
    junta = np.minimum(dy, np.minimum(cx_, 1 - cx_) * m * L)
    gap = sstep(2.2, 5.5, junta)
    piche = hexc('#130e0a') * (0.8 + 0.5 * pn(n, 0.01, seed + 5, m=m))[..., None]
    col = col * gap[..., None] + piche * (1 - gap[..., None])
    # pregos/cavilhas nas pontas de cada pedaço
    pr = np.zeros((n, m))
    for k in range(tab):
        yc = (k + 0.5) / tab
        c = np.random.default_rng(seed + 10 + k).random(); Lk = [0.5, 1.0][k % 2]
        for xc0 in np.arange(0, 1, Lk):
            for dx in (0.01, Lk - 0.01):
                for oy in (-0.27, 0.27):
                    xc = (c + xc0 + dx) % 1
                    pr += np.exp(-((((x - xc + 0.5) % 1 - 0.5) * m) ** 2 + (((y - yc - oy / tab + 0.5) % 1 - 0.5) * n) ** 2) / (2.2 ** 2))
    pr = np.clip(pr, 0, 1)
    col = col * (1 - pr[..., None] * 0.55) + hexc('#2a2a2e') * pr[..., None] * 0.3
    ferrugem = ndimage.gaussian_filter(pr, 5, mode='wrap'); ferrugem = ferrugem / (ferrugem.max() + 1e-9)
    col = col * (1 - ferrugem[..., None] * 0.15) + hexc('#6a3a1e') * ferrugem[..., None] * 0.08
    # arranhões finos ao comprido, manchas de água e sal
    arr = np.zeros((n, m))
    for _ in range(260):
        x0, y0 = r.random() * m, r.random() * n; Ls = r.uniform(20, 120); ang = r.normal(0, 0.15)
        for s in np.linspace(0, Ls, int(Ls)):
            arr[int(y0 + math.sin(ang) * s) % n, int(x0 + math.cos(ang) * s) % m] = r.uniform(0.4, 1)
    arr = ndimage.gaussian_filter(arr, 0.6, mode='wrap')
    col = col * (1 + arr[..., None] * 0.35)
    sal = np.clip((pn(n, 0.12, seed + 6, m=m) - 0.58) * 3, 0, 1)
    borda_sal = np.clip(ndimage.gaussian_filter(sal, 2, mode='wrap') - sal, 0, None) * 6
    col = col * (1 - sal[..., None] * 0.14) + hexc('#d8d2c2') * (sal * 0.1)[..., None]
    agua = np.clip((pn(n, 0.2, seed + 7, m=m) - 0.62) * 2.5, 0, 1)
    col = col * (1 - agua[..., None] * 0.2)
    col = col * (0.9 + 0.16 * pn(n, 0.06, seed + 8, m=m)[..., None])
    h = fibra * 0.35 + anel * 0.15 + gap * 0.6 - (1 - gap) * 0.4 - arr * 0.15 + pr * 0.2 - nos * 0.1
    nm = normal_de(ndimage.gaussian_filter(h, 0.6, mode='wrap') * 11, 1.0)
    col = col * cavidade(h, 3, 2.4)[..., None]
    col = luz_fraca(col, nm, 0.16)
    save('conves_v2.jpg', col); save_n('conves_v2_n.jpg', nm)

if __name__ == '__main__':
    qual = sys.argv[1:] or ['poco', 'navio']
    if 'poco' in qual:
        pasta('poco'); lajes_v2(); pedra_v2(); terra_v2(); macro(991)
    if 'navio' in qual:
        pasta('navio'); conves_v2(); macro(992)
    print('ok')
