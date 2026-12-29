"""Etapa 3 da Kaira com asas (passo 1.3 das magias): iguala a pele, o cabelo e o vestido à Kaira normal, para a
Revelação Celestial não parecer outra personagem. Na v46 a pele com asas saía esverdeada e pálida e o cabelo,
desbotado.

O .blend reduzido da etapa 1 não está neste PC e a redução dos 5,4 milhões de triângulos não cabe na memória daqui,
então esta etapa não reexporta o modelo: ela lê o GLB do jogo, corrige só a textura de cor (por região: os ossos
de asa e auréola ficam como estão) e troca a imagem dentro do GLB. Malha, ossos, pesos e animações ficam idênticos.

Entrada: o GLB da v46 (git: public/assets/characters/kaira/char_kaira_asas.glb no commit da v46) e o GLB da Kaira
normal já acabado (char_kaira_modelo.glb), de onde saem as cores-alvo.
Rodar:   python3 fontes/blender/kaira_asas_3_cor.py ENTRADA.glb SAIDA.glb
"""
import io, json, os, struct, sys
import bpy
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acabamento as A

ROOT = A.ROOT
NORMAL = os.path.join(ROOT, 'public', 'assets', 'characters', 'kaira', 'char_kaira_modelo.glb')


def glb_ler(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n])
    o = 20 + n; bl = struct.unpack('<I', d[o:o + 4])[0]
    return j, bytes(d[o + 8:o + 8 + bl])


def glb_gravar(path, j, binario):
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4); binario += b'\0' * ((4 - len(binario) % 4) % 4)
    tot = 12 + 8 + len(js) + 8 + len(binario)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, tot)); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binario), 0x004E4942)); f.write(binario)


def glb_trocar_imagem(j, binario, idx, novos):
    """troca os bytes da imagem idx e refaz os deslocamentos das bufferViews (alinhados a 4)."""
    bvi = j['images'][idx]['bufferView']
    partes = []; cur = 0; out = bytearray()
    ordem = sorted(range(len(j['bufferViews'])), key=lambda i: j['bufferViews'][i].get('byteOffset', 0))
    for i in ordem:
        bv = j['bufferViews'][i]; o = bv.get('byteOffset', 0)
        dado = novos if i == bvi else binario[o:o + bv['byteLength']]
        while len(out) % 4: out.append(0)
        bv['byteOffset'] = len(out); bv['byteLength'] = len(dado); out += dado
    j['buffers'][0]['byteLength'] = len(out)
    return bytes(out)


def textura_cor(j, binario):
    m = j['materials'][0]; ti = m['pbrMetallicRoughness']['baseColorTexture']['index']
    ii = j['textures'][ti]['source']; bv = j['bufferViews'][j['images'][ii]['bufferView']]; o = bv.get('byteOffset', 0)
    return ii, Image.open(io.BytesIO(binario[o:o + bv['byteLength']])).convert('RGB')


def regioes(glb, T):
    """importa o GLB e pinta na UV a região de cada vértice pelo osso que mais pesa nele."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    obj = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.vertex_groups][0]
    vg = [g.name for g in obj.vertex_groups]
    cls = []
    for v in obj.data.vertices:
        n = vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else 'Hips'
        cls.append('asa' if ('Wing' in n or n == 'Halo') else 'cabelo' if 'Hair' in n else 'saia' if n.startswith('Skirt') else 'corpo')
    return {r: A.mascara_faces(obj, A.faces_de(obj, cls, {r}), T) for r in ('asa', 'cabelo', 'saia', 'corpo')}


def mediana(H, m):
    h, s, v = (x[m] for x in H)
    hh = np.where(h > 180, h - 360, h)
    return float(np.median(hh)), float(np.median(s)), float(np.median(v))


def main(entrada, saida):
    j, b = glb_ler(entrada); ii, img = textura_cor(j, b); T = img.size[0]
    px = np.asarray(img, np.float32) / 255.0
    px = np.flipud(px)                                    # linha 0 = v=0, como as máscaras
    R = regioes(entrada, T)
    H = A.hsv(px); h, s, v = H
    # cores-alvo: pele e cabelo da Kaira normal (textura já acabada)
    jn, bn = glb_ler(NORMAL); _, imn = textura_cor(jn, bn)
    pn = np.asarray(imn, np.float32) / 255.0; Hn = A.hsv(pn); hn, sn, vn = Hn
    pele_n = (hn < 24) & (sn > 0.12) & (sn < 0.36) & (vn > 0.78)
    cab_n = ((hn > 300) | (hn < 4)) & (sn > 0.36) & (vn > 0.6)
    veu_n = ((hn > 330) | (hn < 4)) & (sn > 0.12) & (sn < 0.34) & (vn > 0.75)
    alvo = {'pele': mediana(Hn, pele_n), 'cabelo': mediana(Hn, cab_n), 'veu': mediana(Hn, veu_n)}
    # pele: medida pelos ossos (antebraço, mão, pescoço e coxa da Kaira normal, 2026-12-29): h 18-27, s 0,27-0,39,
    # v 0,74-0,81, com a sombra de contato já gravada. Com asas não há essa sombra, então o brilho fica um pouco acima.
    alvo['pele'] = (22.0, 0.30, 0.82)
    # o que é cada coisa na textura com asas
    corpo = (R['corpo'] | R['saia'] | R['cabelo']) & ~R['asa']
    pele = R['corpo'] & ~R['asa'] & ~R['cabelo'] & ~R['saia'] & (h < 56) & (s > 0.08) & (s < 0.4) & (v > 0.5)
    cabelo = (R['cabelo'] | R['corpo']) & ~R['asa'] & ((h > 295) | (h < 8)) & (s > 0.3)
    veu = (R['saia'] | R['corpo']) & ~R['asa'] & ~pele & ~cabelo & ((h > 300) | (h < 12)) & (s < 0.3)
    atual = {'pele': mediana(H, pele), 'cabelo': mediana(H, cabelo), 'veu': mediana(H, veu)}
    print('alvo', {k: tuple(round(x, 3) for x in v_) for k, v_ in alvo.items()})
    print('atual', {k: tuple(round(x, 3) for x in v_) for k, v_ in atual.items()}, 'frações', {k: round(float(m.mean()), 3) for k, m in (('pele', pele), ('cabelo', cabelo), ('veu', veu))})
    hh = np.where(h > 180, h - 360, h); h2 = hh.copy(); s2 = s.copy(); v2 = v.copy()
    for nome, m, forca in (('pele', pele, 1.0), ('cabelo', cabelo, 0.9), ('veu', veu, 0.4)):
        w = A.borrar(m.astype(np.float32), 2) * forca
        ha, sa, va = atual[nome]; ht, st, vt = alvo[nome]
        if nome == 'pele':      # a pele puxa cada texel para o tom-alvo (com deslocamento fixo, o amarelado ficava pior)
            h2 = h2 + (ht - h2) * 0.75 * w; s2 = s2 + (st - s2) * 0.6 * w; v2 = v2 + (vt - v2) * 0.5 * w
            continue
        h2 = h2 + (ht - ha) * w
        s2 = s2 * (1 + (st / max(sa, 1e-3) - 1) * w)
        v2 = v2 * (1 + (vt / max(va, 1e-3) - 1) * w)
    out = A.de_hsv(h2 % 360, np.clip(s2, 0, 1), np.clip(v2, 0, 1))
    out = np.flipud(np.clip(out, 0, 1))
    bv = j['bufferViews'][j['images'][ii]['bufferView']]; limite = bv['byteLength']    # o arquivo não pode crescer
    im8 = Image.fromarray((out * 255 + 0.5).astype(np.uint8))
    for q in range(90, 60, -2):
        buf = io.BytesIO(); im8.save(buf, 'JPEG', quality=q, optimize=True)
        if buf.tell() <= limite: break
    print('JPEG qualidade', q, buf.tell(), 'bytes (antes', limite, ')')
    novo = glb_trocar_imagem(j, b, ii, buf.getvalue())
    glb_gravar(saida, j, novo)
    print('pronto:', saida, os.path.getsize(saida), 'bytes (antes', os.path.getsize(entrada), ')')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1])
