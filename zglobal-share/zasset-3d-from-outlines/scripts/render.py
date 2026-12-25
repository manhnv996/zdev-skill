"""Studio renders of a GLB in Blender, same cameras and light for every model.

  blender -b --factory-startup -t 4 -P render.py -- <model.glb> <out-prefix> [view ...]
Views: q (front 3/4), front, side, close (headlamp corner), rear, back, tail, cabin, flank, top, and cowl, plate, chin up close. Cycles on the CPU, small and denoised: about 4 s each.
"""
import math
import sys

import bpy
from mathutils import Vector

path, prefix, *views = sys.argv[sys.argv.index('--') + 1:]
# azimuth, elevation, width for a straight view (share of the car's length), target (x, metres from the anchor along the car, h), size, distance
CAM = dict(q=(50, 17, None, (0, 'mid', .07, .74), (760, 560), 8.2), front=(0, 0, .56, (0, 'mid', 0, .80), (760, 560), 9), side=(90, 0, 1.13, (0, 'mid', 0, .80), (760, 420), 9),
           close=(38, 14, None, (.42, 'nose', -.48, .62), (760, 560), 3.4), rear=(140, 17, None, (0, 'mid', -.05, .74), (760, 560), 8.2),
           back=(180, 0, .56, (0, 'mid', 0, .80), (760, 560), 9), tail=(142, 14, None, (.40, 'tail', .45, .78), (760, 560), 3.6), cabin=(52, 24, None, (.30, 'mid', .20, 1.22), (760, 560), 4.2),
           flank=(90, 0, .63, (0, 'mid', -.10, .95), (1040, 560), 9), top=(0, 89.9, 1.13, (0, 'mid', 0, .80), (560, 1040), 9),
           cowl=(24, 18, None, (.55, 'nose', -1.13, 1.08), (760, 560), 2.0), plate=(170, 4, None, (.12, 'tail', .10, .42), (760, 560), 2.6), chin=(28, 2, None, (.62, 'nose', -.18, .30), (760, 560), 1.6))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
bpy.context.view_layer.update()
along = [-(o.matrix_world @ Vector(c)).y for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
anchor = dict(nose=max(along), tail=min(along), mid=(max(along) + min(along)) / 2)
length = max(along) - min(along)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device, s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 'CPU', 10, True, 3
s.view_settings.view_transform = 'Standard'
s.render.film_transparent = False
w = bpy.data.worlds.new('w')
s.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .82, .84, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .50
for loc, size, power in (((3.5, -6, 5.5), 4, 300), ((-5, -3, 4), 4, 90), ((2, 5, 5), 4, 140)):
    l = bpy.data.lights.new('a', 'AREA')
    l.size, l.energy = size, power
    o = bpy.data.objects.new('a', l)
    o.location = loc
    o.rotation_euler = (Vector((0, -1.3, .6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    s.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
m = bpy.data.materials.new('floor')
m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.72, .73, .74, 1)
m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
bpy.context.object.data.materials.append(m)
for v in views or CAM:
    az, el, ortho, (x, end, f, h), res, dist = CAM[v]
    f += anchor[end]
    c = bpy.data.cameras.new(v)
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    if ortho:
        c.type, c.ortho_scale = 'ORTHO', ortho * length
    else:
        c.lens = 55
    o = bpy.data.objects.new(v, c)
    o.location = Vector((x, -f, h)) + d * dist
    o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    s.collection.objects.link(o)
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = f'{prefix}-{v}.png'
    bpy.ops.render.render(write_still=True)
