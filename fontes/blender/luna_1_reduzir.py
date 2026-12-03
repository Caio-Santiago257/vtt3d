"""Etapa 1 da Luna (golden retriever guerreira, mascote do grupo): importa o GLB recebido (Tripo, golden_retriever_warrior,
4,75 milhões de triângulos), reduz para jogo e salva fontes/blender/luna_reduzido.blend.

O modelo é grande demais para reduzir de uma vez com pouca memória (o Decimate de 4,4 mi passa de 7 GB).
Por isso a redução é feita em fatias:
  1. importa o GLB e grava a malha em arrays numpy (posições, triângulos e UVs);
  2. corta em 8 fatias na altura; cada fatia é reduzida num processo separado. Os vértices da borda entre as fatias
     ficam protegidos (grupo de vértices com peso 0), para as fatias encaixarem sem frestas;
  3. junta as fatias, solda as bordas e faz uma última redução leve até a meta (acerta as faixas densas das bordas).
Rodar: python3 fontes/blender/luna_1_reduzir.py   (TRIS=70000 para a Luna)
"""
import os, subprocess, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'fontes', 'recebidos', 'luna_recebido.glb')
OUT = os.path.join(ROOT, 'fontes', 'blender', 'luna_reduzido.blend')
TMP = os.environ.get('TROLL_TMP', '/tmp/luna_reduzir'); os.makedirs(TMP, exist_ok=True)
TARGET = int(os.environ.get('TRIS', '100000'))
N = 8

def importar():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; me = o.data
    nv, nl = len(me.vertices), len(me.loops)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    uv = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv)
    np.savez(os.path.join(TMP, 'malha.npz'), co=co.reshape(-1, 3), lv=lv.reshape(-1, 3), uv=uv.reshape(-1, 3, 2))
    # guarda o material e as imagens (sem a malha pesada) para a etapa final
    for im in bpy.data.images:
        if not im.packed_file: im.pack()
    for m in bpy.data.materials: m.use_fake_user = True   # sem malha, o material sumiria ao salvar
    o.data = bpy.data.meshes.new('vazia'); bpy.data.meshes.remove(me)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, 'material.blend'))
    print('importado: %d triângulos' % (nl // 3))

def fatias(F, co):
    cz = co[F].mean(1)[:, 2]
    ed = np.quantile(cz, np.linspace(0, 1, N + 1)); ed[0] -= 1; ed[-1] += 1
    return np.clip(np.searchsorted(ed, cz, side='right') - 1, 0, N - 1)

def reduzir_fatia(k, ratio):
    import bpy
    d = np.load(os.path.join(TMP, 'malha.npz')); co, F, UV = d['co'], d['lv'], d['uv']
    lab = fatias(F, co); sel = lab == k
    vin = np.zeros(len(co), bool); vin[F[sel].ravel()] = True
    vout = np.zeros(len(co), bool); vout[F[~sel].ravel()] = True
    used = np.nonzero(vin)[0]; remap = -np.ones(len(co), np.int64); remap[used] = np.arange(len(used))
    f = remap[F[sel]]; uv = UV[sel]; nf = len(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new('fatia'); me.vertices.add(len(used)); me.vertices.foreach_set('co', co[used].ravel())
    me.loops.add(nf * 3); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32))
    me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.arange(0, nf * 3, 3, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(nf, 3, np.int32))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel()); me.update(); me.validate()
    o = bpy.data.objects.new('fatia', me); bpy.context.scene.collection.objects.link(o)
    o.vertex_groups.new(name='livre').add(np.nonzero(~vout[used])[0].tolist(), 1.0, 'REPLACE')   # a borda fica com peso 0
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True; m.vertex_group = 'livre'
    bpy.ops.object.modifier_apply(modifier='d')
    me = o.data; nv, nl = len(me.vertices), len(me.loops)
    c2 = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', c2)
    l2 = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', l2)
    u2 = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', u2)
    np.savez(os.path.join(TMP, 'fatia%d.npz' % k), co=c2.reshape(-1, 3), lv=l2.reshape(-1, 3), uv=u2.reshape(-1, 3, 2))
    print('fatia %d: %d -> %d triângulos' % (k, nf, nl // 3))

def juntar():
    import bpy, bmesh
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, 'material.blend'))
    o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; mat = bpy.data.materials[0]
    C, Fs, U = [], [], []; base = 0
    for k in range(N):
        d = np.load(os.path.join(TMP, 'fatia%d.npz' % k)); C.append(d['co']); Fs.append(d['lv'] + base); U.append(d['uv']); base += len(d['co'])
    co, F, uv = np.concatenate(C), np.concatenate(Fs), np.concatenate(U); nf = len(F)
    me = bpy.data.meshes.new('luna'); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(nf * 3); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.arange(0, nf * 3, 3, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(nf, 3, np.int32))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel()); me.update(); me.validate()
    me.materials.append(mat)
    old = o.data; o.data = me; bpy.data.meshes.remove(old); o.name = 'luna_src'
    # solda só os vértices duplicados das bordas entre fatias (mesma posição e mesma UV: as costuras de UV continuam)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bm.to_mesh(me); bm.free(); me.update()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    if tris > TARGET:
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = TARGET / tris; m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    co = np.array([v.co[:] for v in o.data.vertices])
    print('final: %d triângulos | min %s max %s' % (sum(len(p.vertices) - 2 for p in o.data.polygons), co.min(0).round(3), co.max(0).round(3)))
    bpy.ops.wm.save_as_mainfile(filepath=OUT)

if __name__ == '__main__':
    passo = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not passo:          # orquestra: cada passo num processo novo (a memória é liberada entre eles)
        t0 = time.time(); me = os.path.abspath(__file__)
        subprocess.check_call([sys.executable, me, '--', 'importar'])
        tot = len(np.load(os.path.join(TMP, 'malha.npz'))['lv'])
        ratio = TARGET * 1.1 / tot
        for k in range(N): subprocess.check_call([sys.executable, me, '--', 'fatia', str(k), str(ratio)])
        subprocess.check_call([sys.executable, me, '--', 'juntar'])
        print('pronto em %.0fs: %s' % (time.time() - t0, OUT))
    elif passo[0] == 'importar': importar()
    elif passo[0] == 'fatia': reduzir_fatia(int(passo[1]), float(passo[2]))
    elif passo[0] == 'juntar': juntar()
