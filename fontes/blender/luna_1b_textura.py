"""Etapa 1b da Luna: malha refeita, UVs novas e textura refeita a partir do modelo original.

Por que existe: o modelo recebido (Tripo) é feito de milhões de lascas soltas (pelo e placas da armadura) e tem a
textura espalhada em milhares de ilhas de UV pequenas. Reduzir isso direto (etapa 1) deixa buracos e cacos:
triângulos atravessam várias ilhas e a cor vira pedaços verdes e pixelados no pelo e na armadura.

Aqui a malha é refeita do zero a partir da original: remalha por voxels (3 mm, fecha as lascas numa superfície
contínua) e redução para 70 mil triângulos. Ela ganha UVs novas (projeção inteligente + empacotamento) e a cor é
"assada" de volta:
para cada pixel da textura nova acha-se o ponto 3D na malha reduzida, o ponto mais próximo na malha original
e a cor da textura original naquele ponto. O mapa de normais antigo é tirado (ele seguia as UVs antigas).

Entrada: fontes/blender/luna_reduzido.blend (etapa 1: o material e o objeto) e /tmp/luna_reduzir/malha.npz (a malha original,
gravada pela etapa 1; se não existir, rode a etapa 1 de novo).
Saída: o mesmo luna_reduzido.blend, com UVs e textura novas. Depois rode luna_2_rig.py.
Rodar: python3 fontes/blender/luna_1b_textura.py
"""
import math, os, time
import numpy as np
import bpy
from scipy.spatial import cKDTree
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BLEND = os.path.join(ROOT, 'fontes', 'blender', 'luna_reduzido.blend')
TMP = os.environ.get('TROLL_TMP', '/tmp/luna_reduzir')
R = int(os.environ.get('RES', '2048'))
K = 6
VOX = float(os.environ.get('VOXEL', '0.003'))   # tamanho do voxel (unidades do modelo recebido: 0,647 = 1 m)
TRIS = int(os.environ.get('TRIS', '70000'))

def novas_uvs(o):
    me = o.data
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    me.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.context.scene.tool_settings.use_uv_select_sync = True      # sem isso o empacotamento ignora as ilhas (modo sem janela)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0005, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=0.0005, margin_method='FRACTION')   # ~1 pixel entre ilhas em 2048
    bpy.ops.object.mode_set(mode='OBJECT')

def remalhar(o):
    """troca a malha de o por uma remalha por voxels da malha original, reduzida a TRIS triângulos."""
    d = np.load(os.path.join(TMP, 'malha.npz')); co, F = d['co'], d['lv']; nf = len(F)
    hm = bpy.data.meshes.new('alta'); hm.vertices.add(len(co)); hm.vertices.foreach_set('co', co.ravel())
    hm.loops.add(nf * 3); hm.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    hm.polygons.add(nf); hm.polygons.foreach_set('loop_start', np.arange(0, nf * 3, 3, dtype=np.int32))
    hm.polygons.foreach_set('loop_total', np.full(nf, 3, np.int32)); hm.update()
    del d, co, F
    h = bpy.data.objects.new('alta', hm); bpy.context.scene.collection.objects.link(h)
    for x in bpy.context.selected_objects: x.select_set(False)
    bpy.context.view_layer.objects.active = h; h.select_set(True)
    m = h.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = VOX; m.adaptivity = 0
    bpy.ops.object.modifier_apply(modifier='r')
    tris = sum(len(p.vertices) - 2 for p in h.data.polygons)
    m = h.modifiers.new('d', 'DECIMATE'); m.ratio = TRIS / tris; m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='d')
    h.data.polygons.foreach_set('use_smooth', [True] * len(h.data.polygons))
    old = o.data; nova = h.data; nova.materials.append(old.materials[0]); o.data = nova
    bpy.data.objects.remove(h); bpy.data.meshes.remove(old); nova.name = 'luna'
    o.select_set(True); bpy.context.view_layer.objects.active = o
    print('remalha: %d -> %d triângulos' % (tris, len(nova.polygons)))

def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    o = bpy.data.objects['luna_src']
    remalhar(o); me = o.data
    mat = o.active_material; nt = mat.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src_img = bsdf.inputs['Base Color'].links[0].from_node.image
    w, h = src_img.size
    SRC = np.array(src_img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]   # linha 0 = baixo (v = 0)
    print('textura original %dx%d' % (w, h))
    # a malha precisa ser de triângulos (a etapa 1 já deixa assim)
    assert all(len(p.vertices) == 3 for p in me.polygons)
    # UVs antigas (para comparar) e novas
    novas_uvs(o)
    nv, nf = len(me.vertices), len(me.polygons)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lv = np.empty(nf * 3, np.int32); me.loops.foreach_get('vertex_index', lv); lv = lv.reshape(-1, 3)
    uv = np.empty(nf * 6, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2)
    print('UVs novas: %d triângulos (%.0fs)' % (nf, time.time() - t0))

    # ---- texels cobertos por cada triângulo (no espaço da textura nova)
    TI, BA = [], []
    P = uv * R - 0.5   # centro do texel (i, j) fica em (i, j)
    for f in range(nf):
        a, b, c = P[f]
        x0, x1 = int(math.floor(min(a[0], b[0], c[0]))), int(math.ceil(max(a[0], b[0], c[0])))
        y0, y1 = int(math.floor(min(a[1], b[1], c[1]))), int(math.ceil(max(a[1], b[1], c[1])))
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        px, py = xs.ravel().astype(np.float32), ys.ravel().astype(np.float32)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den
        l2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den
        l3 = 1 - l1 - l2
        e = -0.6 / max(1.0, math.sqrt(abs(den)))   # um pouco além da borda: cobre as costuras
        ok = (l1 >= e) & (l2 >= e) & (l3 >= e) & (px >= 0) & (py >= 0) & (px < R) & (py < R)
        if not ok.any(): continue
        TI.append(np.stack([py[ok], px[ok]], 1).astype(np.int32))
        BA.append(np.stack([np.full(ok.sum(), f, np.float32), l1[ok], l2[ok], l3[ok]], 1))
    TI = np.concatenate(TI); BA = np.concatenate(BA)
    tri = BA[:, 0].astype(np.int64); bc = np.clip(BA[:, 1:], 0, 1); bc /= bc.sum(1, keepdims=True)
    pts = (co[lv[tri]] * bc[:, :, None]).sum(1)
    print('texels: %d (%.0f%% da textura) (%.0fs)' % (len(TI), 100 * len(TI) / R / R, time.time() - t0))

    # ---- ponto mais próximo na malha original
    d = np.load(os.path.join(TMP, 'malha.npz')); HC, HF, HU = d['co'].astype(np.float32), d['lv'], d['uv']
    cen = HC[HF].mean(1)
    tree = cKDTree(cen)
    out = np.zeros((len(pts), 3), np.float32)
    CH = 200000
    for s in range(0, len(pts), CH):
        p = pts[s:s + CH]
        _, ids = tree.query(p, k=K)
        A, B, C = HC[HF[ids, 0]], HC[HF[ids, 1]], HC[HF[ids, 2]]          # (n, K, 3)
        n = np.cross(B - A, C - A); nn = np.linalg.norm(n, axis=2, keepdims=True) + 1e-12; n /= nn
        q = p[:, None, :] - ((p[:, None, :] - A) * n).sum(2, keepdims=True) * n   # projeção no plano
        v0, v1, v2 = B - A, C - A, q - A
        d00 = (v0 * v0).sum(2); d01 = (v0 * v1).sum(2); d11 = (v1 * v1).sum(2); d20 = (v2 * v0).sum(2); d21 = (v2 * v1).sum(2)
        den = d00 * d11 - d01 * d01 + 1e-20
        bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
        bb = np.clip(np.stack([bu, bv, bw], 2), 0, None); bb /= bb.sum(2, keepdims=True) + 1e-12
        cp = bb[..., 0:1] * A + bb[..., 1:2] * B + bb[..., 2:3] * C
        dist = np.linalg.norm(cp - p[:, None, :], axis=2)
        best = dist.argmin(1); r = np.arange(len(p))
        U = HU[ids[r, best]]; w3 = bb[r, best]                            # (n, 3, 2), (n, 3)
        suv = (U * w3[:, :, None]).sum(1)
        # cor bilinear na textura original
        x = suv[:, 0] % 1.0 * w - 0.5; y = suv[:, 1] % 1.0 * h - 0.5
        xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64); fx = (x - xi)[:, None]; fy = (y - yi)[:, None]
        x0, x1 = np.clip(xi, 0, w - 1), np.clip(xi + 1, 0, w - 1); y0, y1 = np.clip(yi, 0, h - 1), np.clip(yi + 1, 0, h - 1)
        out[s:s + CH] = (SRC[y0, x0] * (1 - fx) * (1 - fy) + SRC[y0, x1] * fx * (1 - fy) + SRC[y1, x0] * (1 - fx) * fy + SRC[y1, x1] * fx * fy)
    print('cores lidas (%.0fs)' % (time.time() - t0))

    # ---- imagem nova, com as ilhas "vazadas" para fora (sem costura escura nos mipmaps)
    img = np.zeros((R, R, 3), np.float32); cov = np.zeros((R, R), bool)
    img[TI[:, 0], TI[:, 1]] = out; cov[TI[:, 0], TI[:, 1]] = True
    dist, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True)
    img = img[iy, ix]
    px = np.concatenate([img, np.ones((R, R, 1), np.float32)], 2)
    nova = bpy.data.images.new('luna_cor', R, R, alpha=False)
    nova.colorspace_settings.name = 'sRGB'
    nova.pixels.foreach_set(px.ravel())
    nova.file_format = 'PNG'; nova.filepath_raw = '/tmp/luna_cor.png'; nova.save(); nova.pack()
    # material: só a cor nova (o mapa de normais e o de rugosidade seguiam as UVs antigas)
    texn = bsdf.inputs['Base Color'].links[0].from_node; texn.image = nova; nt.nodes.active = texn
    for nd in list(nt.nodes):
        if nd.type in ('NORMAL_MAP', 'SEPARATE_COLOR') or (nd.type == 'TEX_IMAGE' and nd.name != texn.name): nt.nodes.remove(nd)
    for im in list(bpy.data.images):
        if im.name != nova.name and im.users == 0: bpy.data.images.remove(im)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print('pronto em %.0fs' % (time.time() - t0))

if __name__ == '__main__':
    main()
