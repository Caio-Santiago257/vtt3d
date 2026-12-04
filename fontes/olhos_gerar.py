"""Faixas dos olhos dos monstros para o corte da ação lendária (estilo S-Break de Trails).
Recorta a faixa dos olhos da arte original em alta (fontes/recebidos/retratos) e salva 1400x380 em
public/assets/olhos/<modelo>.webp. Rodar: python3 fontes/olhos_gerar.py
O do Troll vem de um render do modelo 3D (fontes/blender/olhos_troll.py)."""
import os
from PIL import Image, ImageEnhance
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# modelo: (arte, centro x, centro y, largura) em frações da imagem
FAIXAS = {
    'Dragao_Negro': ('dragao_veu.png', 0.555, 0.515, 0.74),
    'Skeleton_Warrior': ('esqueleto.png', 0.575, 0.375, 0.62),
    'Kobold': ('kobold.png', 0.64, 0.40, 0.56),
}
W, H = 1400, 380
for mod, (arq, cx, cy, lw) in FAIXAS.items():
    im = Image.open(os.path.join(ROOT, 'fontes', 'recebidos', 'retratos', arq)).convert('RGB')
    s = im.size[0]; w = lw * s; h = w * H / W
    box = (int(cx * s - w / 2), int(cy * s - h / 2), int(cx * s + w / 2), int(cy * s + h / 2))
    f = im.crop(box).resize((W, H), Image.LANCZOS)
    f = ImageEnhance.Contrast(f).enhance(1.08)
    f.save(os.path.join(ROOT, 'public', 'assets', 'olhos', mod + '.webp'), quality=86)
    print(mod, box)
