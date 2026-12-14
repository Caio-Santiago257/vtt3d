"""Retrato da tartaruga-dragão para a ordem de combate (256x256), renderizado do modelo 3D (EEVEE).
Saída: public/assets/retratos/tartaruga_dragao.webp. Rodar: DX=3.6 D=3.4 DZ=0.9 LENS=42 python3 fontes/blender/retrato_tartaruga.py"""
import os, math, bpy
from mathutils import Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'fontes', 'blender', 'tartaruga_rig.blend'))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for tr in arm.animation_data.nla_tracks: tr.mute = True
arm.animation_data.action = bpy.data.actions['cast']   # a boca aberta, soltando o vapor
sc = bpy.context.scene; sc.frame_set(int(os.environ.get('FR', '48')))
bpy.context.view_layer.update()
hb = arm.pose.bones['Head']
cab = arm.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.45)
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x = sc.render.resolution_y = 640
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.05, 0.08, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(os.environ.get('LENS', '42'))
d = float(os.environ.get('D', '3.4'))
cam.location = cab + Vector((float(os.environ.get('DX', '3.6')), -d, float(os.environ.get('DZ', '0.9'))))
alvo = cab + Vector((0.0, -0.7, -0.25))
cam.rotation_euler = (alvo - cam.location).to_track_quat('-Z', 'Y').to_euler()
def luz(nome, loc, en, cor, size=3.0):
    l = bpy.data.objects.new(nome, bpy.data.lights.new(nome, 'AREA')); l.data.energy = en; l.data.color = cor; l.data.size = size
    sc.collection.objects.link(l); l.location = cab + Vector(loc); l.rotation_euler = (cab - l.location).to_track_quat('-Z', 'Y').to_euler()
luz('key', (3.0, -3.5, 2.5), 700, (1.0, 0.93, 0.85))
luz('rim', (-3.0, 2.0, 2.5), 1400, (0.55, 0.85, 1.0))
luz('baixo', (1.0, -3.0, -2.5), 150, (0.3, 0.8, 0.7))
sc.render.filepath = '/tmp/retrato_tartaruga.png'
bpy.ops.render.render(write_still=True)
from PIL import Image, ImageEnhance
im = Image.open('/tmp/retrato_tartaruga.png').convert('RGB')
im = im.crop(tuple(int(v) for v in os.environ.get('CROP', '290,40,640,390').split(',')))   # a cabeça, enquadrada
im = ImageEnhance.Contrast(im).enhance(1.12).resize((256, 256), Image.LANCZOS)
im.save(os.path.join(ROOT, 'public', 'assets', 'retratos', 'tartaruga_dragao.webp'), quality=88)
print('ok', cab)
