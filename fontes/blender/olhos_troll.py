"""Faixa dos olhos do Troll Corrompido (corte da ação lendária), renderizada do modelo 3D.
Saída: public/assets/olhos/Troll.webp (1400x380). Rodar: LENS=70 D=1.8 DZ=0.15 python3 fontes/blender/olhos_troll.py"""
import os, math, bpy
from mathutils import Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'fontes', 'blender', 'troll_rig.blend'))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
if arm.animation_data: arm.animation_data.action = None
for tr in (arm.animation_data.nla_tracks if arm.animation_data else []): tr.mute = True
bpy.context.scene.frame_set(1)
hb = arm.data.bones['Head']
cab = arm.matrix_world @ (hb.head_local + (hb.tail_local - hb.head_local) * float(os.environ.get('K', '0.45')))
cab = cab + Vector((0, 0, float(os.environ.get('DZ', '0.15'))))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 380
sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.02, 0.06, 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(os.environ.get('LENS', '70'))
d = float(os.environ.get('D', '1.8'))
cam.location = cab + Vector((0.0, -d, 0.05))
cam.rotation_euler = (cab - cam.location).to_track_quat('-Z', 'Y').to_euler()
def luz(nome, loc, en, cor):
    l = bpy.data.objects.new(nome, bpy.data.lights.new(nome, 'AREA')); l.data.energy = en; l.data.color = cor; l.data.size = 1.2
    sc.collection.objects.link(l); l.location = cab + Vector(loc); l.rotation_euler = (cab - l.location).to_track_quat('-Z', 'Y').to_euler()
luz('key', (-0.8, -1.4, 0.6), 120, (1.0, 0.92, 0.85))
luz('rim', (1.0, 0.6, 0.4), 140, (0.85, 0.45, 1.0))
luz('baixo', (0.0, -1.0, -0.8), 40, (0.5, 1.0, 0.4))
sc.render.filepath = '/tmp/olhos_troll.png'
bpy.ops.render.render(write_still=True)
from PIL import Image, ImageEnhance
im = ImageEnhance.Contrast(Image.open('/tmp/olhos_troll.png').convert('RGB')).enhance(1.1)
im.save(os.path.join(ROOT, 'public', 'assets', 'olhos', 'Troll.webp'), quality=86)
print('cabeca', cab)
# brilho nos olhos (os do modelo são pequenos sob o musgo): acha os dois pontos amarelos mais fortes e acende
import numpy as np
from PIL import ImageFilter
pts = [(610, 170), (836, 184)]   # onde ficam os olhos neste enquadramento (LENS=70 D=1.8 DZ=0.15)
glow = Image.new('RGB', im.size, (0, 0, 0)); from PIL import ImageDraw
d = ImageDraw.Draw(glow)
for x, y in pts:
    for r, c in ((20, (90, 150, 20)), (9, (190, 255, 80)), (4, (255, 255, 210))): d.ellipse([x - r * 1.6, y - r, x + r * 1.6, y + r], fill=c)
glow = glow.filter(ImageFilter.GaussianBlur(7))
out = Image.fromarray(np.clip(np.asarray(im, float) + np.asarray(glow, float) * 1.2, 0, 255).astype('uint8'))
out.save(os.path.join(ROOT, 'public', 'assets', 'olhos', 'Troll.webp'), quality=86)
print('olhos', pts)
