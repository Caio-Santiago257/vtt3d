"""Etapa 1 da tartaruga-dragão (modelo recebido do Tripo, 4,9 milhões de triângulos): importa, reduz para jogo e salva um .blend.
Rodar: python3 fontes/blender/tartaruga_1_reduzir.py   (TRIS=40000 por padrão)"""
import bpy, os, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'fontes', 'recebidos', 'tartaruga_dragao_recebido.glb')
OUT = os.path.join(ROOT, 'fontes', 'blender', 'tartaruga_reduzida.blend')
TARGET = int(os.environ.get('TRIS', '40000'))
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
bpy.ops.import_scene.gltf(filepath=SRC)
obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
obj.name = 'tartaruga_src'
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
print('importado em %.0fs, tris %d' % (time.time() - t0, tris))
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
obj.parent = None
t0 = time.time()
dec = obj.modifiers.new('dec', 'DECIMATE'); dec.decimate_type = 'COLLAPSE'; dec.ratio = TARGET / tris; dec.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='dec')
print('reduzido em %.0fs, tris %d' % (time.time() - t0, sum(len(p.vertices) - 2 for p in obj.data.polygons)))
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o is not obj: bpy.data.objects.remove(o, do_unlink=True)
import numpy as np
co = np.array([v.co[:] for v in obj.data.vertices])
print('min', co.min(0).round(3), 'max', co.max(0).round(3))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
