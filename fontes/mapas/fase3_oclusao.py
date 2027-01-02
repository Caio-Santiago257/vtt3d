"""Fase 3: sombra de contato e oclusão no chão, vistas de cima (o "bake" de oclusão do chão, feito a partir do próprio GLB).

Para cada triângulo do cenário que fica um pouco acima do chão (de 5 cm a ~2 m), desenha a sua pegada no plano XZ;
depois desfoca: perto dos pés dos objetos, dos cantos e da base das paredes, o chão fica mais escuro. O jogo lê a imagem
pela posição no mundo (um texel a cada 12,5 cm) e só escurece o que é chão (normal para cima, rente ao piso).

Saída: R = oclusão (0 livre, 1 bem escondido); G = altura do chão naquele ponto (0..1 entre y0 e y1 do dados.json).
Poço: public/assets/maps/poco/tex/oclusao.png   Navio (convés principal): public/assets/maps/navio/tex/oclusao.png
Rodar: python3 fontes/mapas/fase3_oclusao.py [poco|navio]
"""
import json, os, struct, sys, base64
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

PULA = ('glow', 'aditivo', 'recorte', 'cascata', 'glass')
CFG = {
  # área coberta, tamanho do texel, faixa de altura acima do chão que faz sombra, altura do piso para o canal G
  'poco': dict(glb='poco.glb', x0=14.0, z0=14.0, x1=66.0, z1=66.0, px=0.125, faixa=(0.05, 2.2), y0=-1.0, y1=3.0, sigma=0.55, nomes_fora=('GIRA_', 'TELHADO', 'BALANCA')),
  'navio': dict(glb='navio.glb', x0=40.0, z0=66.0, x1=114.0, z1=94.0, px=0.125, faixa=(0.05, 2.2), y0=0.0, y1=10.0, sigma=0.5, chao_fixo=4.4, nomes_fora=('TELHADO', 'PENDULO')),
}

def le_glb(p):
    b = open(p, 'rb').read(); l = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + l]); off = 20 + l; bl = struct.unpack('<I', b[off:off + 4])[0]; binc = b[off + 8: off + 8 + bl]
    return g, binc

def acessor(g, binc, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    tipo = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0)
    if st and st != k * np.dtype(tipo).itemsize:
        raw = np.frombuffer(binc, np.uint8, count=st * a['count'], offset=o).reshape(a['count'], st)
        return raw[:, :k * np.dtype(tipo).itemsize].copy().view(tipo).reshape(a['count'], k)
    return np.frombuffer(binc, tipo, count=a['count'] * k, offset=o).reshape(a['count'], k) if k > 1 else np.frombuffer(binc, tipo, count=a['count'], offset=o)

def chao_relevo(D):
    H = np.frombuffer(base64.b64decode(D['relevo']), np.int16).astype(np.float32) / 100
    n = D['n']; H = H.reshape(n, n); x0 = D['x0']; res = D['res']
    def f(x, z):
        i = np.clip((x - x0) / res, 0, n - 1.001); j = np.clip((z - x0) / res, 0, n - 1.001)
        i0, j0 = i.astype(int), j.astype(int); fi, fj = i - i0, j - j0
        return (H[j0, i0] * (1 - fi) * (1 - fj) + H[j0, i0 + 1] * fi * (1 - fj) + H[j0 + 1, i0] * (1 - fi) * fj + H[j0 + 1, i0 + 1] * fi * fj)
    return f

def main(mapa):
    C = CFG[mapa]; pasta = os.path.join(ROOT, 'public', 'assets', 'maps', mapa)
    D = json.load(open(os.path.join(pasta, 'dados.json')))
    g, binc = le_glb(os.path.join(pasta, C['glb']))
    chao = (lambda x, z: np.full_like(x, C['chao_fixo'])) if 'chao_fixo' in C else chao_relevo(D)
    W = int(round((C['x1'] - C['x0']) / C['px'])); Hh = int(round((C['z1'] - C['z0']) / C['px']))
    occ = Image.new('L', (W, Hh), 0); dr = ImageDraw.Draw(occ)
    mats = g['materials']; tri_usados = 0
    for nd in g['nodes']:
        if 'mesh' not in nd or any(nd.get('name', '').startswith(p) for p in C['nomes_fora']): continue
        T = np.array(nd.get('translation', [0, 0, 0]), np.float32)
        for pr in g['meshes'][nd['mesh']]['primitives']:
            ex = mats[pr['material']].get('extras', {}) if 'material' in pr else {}
            if any(ex.get(k) for k in PULA): continue
            P = acessor(g, binc, pr['attributes']['POSITION']).astype(np.float32) + T
            I = acessor(g, binc, pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
            tri = P[I]                                     # (t, 3, 3)
            cx, cz = tri[:, :, 0].mean(1), tri[:, :, 2].mean(1)
            f = chao(cx, cz); ymin = tri[:, :, 1].min(1); ymax = tri[:, :, 1].max(1)
            ok = (ymin > f + C['faixa'][0]) & (ymin < f + C['faixa'][1]) | ((ymin <= f + C['faixa'][0]) & (ymax > f + 0.25) & (ymax < f + 6))  # objetos e o pé das paredes
            ok &= (cx > C['x0'] - 2) & (cx < C['x1'] + 2) & (cz > C['z0'] - 2) & (cz < C['z1'] + 2)
            for t in tri[ok]:
                pts = [((v[0] - C['x0']) / C['px'], (v[2] - C['z0']) / C['px']) for v in t]
                dr.polygon(pts, fill=255)
            tri_usados += int(ok.sum())
    o = np.asarray(occ, np.float32) / 255
    s = C['sigma'] / C['px']
    ao = np.clip(ndimage.gaussian_filter(o, s) * 1.25 + ndimage.gaussian_filter(o, s * 3) * 0.35, 0, 1)
    xs = C['x0'] + (np.arange(W) + 0.5) * C['px']; zs = C['z0'] + (np.arange(Hh) + 0.5) * C['px']
    X, Z = np.meshgrid(xs, zs); alt = np.clip((chao(X, Z) - C['y0']) / (C['y1'] - C['y0']), 0, 1)
    img = np.stack([ao, alt, np.zeros_like(ao)], -1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(pasta, 'tex', 'oclusao.png'), optimize=True)
    print(mapa, W, Hh, 'triângulos', tri_usados, 'cobertura', round(float((ao > 0.1).mean()), 3))

if __name__ == '__main__':
    for m in (sys.argv[1:] or ['poco', 'navio']): main(m)
