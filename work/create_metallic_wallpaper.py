import bpy
import math
import os
from mathutils import Vector


ROOT = r".\Documents\Codex\2026-12-01\referenced-chatgpt-conversation-this-is-an"
OUT = os.path.join(ROOT, "outputs", "original_metallic_crowned_sculpture_loop.mp4")
PREVIEW = os.path.join(ROOT, "outputs", "original_metallic_crowned_sculpture_preview.png")
FRAMES = os.path.join(ROOT, "work", "frames", "frame_")
os.makedirs(os.path.dirname(FRAMES), exist_ok=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.fps = 60
scene.frame_start = 1
scene.frame_end = 960
scene.render.filepath = FRAMES
scene.render.film_transparent = False
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.world = bpy.data.worlds.new("Pure black world")
scene.world.color = (0.0, 0.0, 0.0)
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
scene.view_settings.look = "AgX - Medium High Contrast"


def mat(name, base, metallic=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*base, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return m


metal = mat("Dark polished nickel", (0.17, 0.19, 0.22), 0.98, 0.19)
metal_dark = mat("Dark inset metal", (0.025, 0.03, 0.04), 0.9, 0.3)


def uv(name, loc, scale, material=metal, seg=64, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(material)
    return o


def cube(name, loc, scale, bevel=0.18, material=metal):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("Soft sculpted edges", "BEVEL")
    b.width = bevel
    b.segments = 4
    o.data.materials.append(material)
    return o


# Original stylized bust: deliberately different silhouette and crown construction
# from any existing album artwork.
uv("Shoulders", (0, 0, -2.2), (2.55, 1.05, 0.86))
uv("Chest", (0, 0.10, -1.55), (1.65, 0.84, 1.55))
uv("Neck", (0, 0.02, -0.58), (0.66, 0.58, 0.92))
uv("Head", (0, 0, 0.72), (1.20, 0.99, 1.48))
uv("Jaw", (0, -0.03, 0.10), (0.94, 0.86, 0.78))
uv("Ear.L", (-1.16, 0, 0.72), (0.22, 0.16, 0.42))
uv("Ear.R", (1.16, 0, 0.72), (0.22, 0.16, 0.42))

# Low-relief original facial geometry, still and neutral.
uv("Nose", (0, -0.93, 0.66), (0.18, 0.22, 0.38))
for x in (-0.43, 0.43):
    uv("Eye inset", (x, -0.914, 0.91), (0.28, 0.07, 0.12), metal_dark, 40, 20)
cube("Mouth", (0, -0.846, 0.10), (0.38, 0.055, 0.035), 0.03, metal_dark)

# Crown: a circular band with seven asymmetric-height tapered spires.
bpy.ops.mesh.primitive_torus_add(major_radius=1.03, minor_radius=0.105, major_segments=96,
                                minor_segments=16, location=(0, 0, 2.02))
crown_band = bpy.context.object
crown_band.name = "Crown band"
crown_band.scale.z = 1.55
crown_band.data.materials.append(metal)
bpy.ops.object.shade_smooth()
heights = [0.72, 1.03, 0.83, 1.16, 0.79, 0.98, 0.68]
for i, h in enumerate(heights):
    a = 2 * math.pi * i / len(heights) + 0.12
    r = 0.95
    x, y = r * math.cos(a), r * math.sin(a)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.035,
                                    depth=h, location=(x, y, 2.10 + h / 2))
    s = bpy.context.object
    s.name = f"Crown spire {i+1}"
    s.data.materials.append(metal)
    bpy.ops.object.shade_smooth()
    uv(f"Crown bead {i+1}", (x, y, 2.10 + h), (0.10, 0.10, 0.10))

# Matte-black pedestal disappearing into the background.
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=2.4, depth=0.30, location=(0, 0, -2.78))
ped = bpy.context.object
ped.data.materials.append(mat("Pedestal", (0.002, 0.002, 0.002), 0.0, 0.8))

# Camera is fixed for every frame.
bpy.ops.object.camera_add(location=(0, -16.0, 0.20), rotation=(math.radians(89), 0, 0))
cam = bpy.context.object
scene.camera = cam
cam.data.lens = 58

def point_at(obj, target=(0, 0, 0.25)):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

point_at(cam)

# Rotating rig creates a mathematically periodic light cycle. Sculpture and
# camera never move. Frame 961 matches frame 1; only frames 1..960 are encoded.
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0.35))
rig = bpy.context.object
rig.name = "Periodic studio light rig"
driver = rig.driver_add("rotation_euler", 2).driver
driver.expression = "2*pi*(frame-1)/960"

def area(name, loc, energy, size, color, parent=rig):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object
    l.name = name
    l.data.energy = energy
    l.data.shape = 'DISK'
    l.data.size = size
    l.data.color = color
    point_at(l)
    l.parent = parent
    return l

area("Key strip", (-4.8, -3.0, 4.8), 1450, 3.2, (0.78, 0.88, 1.0))
area("Warm rim", (4.2, 1.4, 3.0), 1100, 2.3, (1.0, 0.48, 0.22))
area("Cool rim", (-3.6, 2.8, 1.0), 1250, 2.0, (0.25, 0.52, 1.0))
area("Top softbox", (0.5, 0.5, 6.8), 900, 4.0, (1.0, 0.92, 0.78))

# A dim fixed frontal fill prevents a total silhouette while the highlights orbit.
area("Fixed front fill", (0, -5.5, 2.4), 260, 4.0, (0.72, 0.78, 1.0), None)

scene.render.image_settings.file_format = "PNG"
scene.render.filepath = PREVIEW
scene.frame_set(1)
bpy.ops.render.render(write_still=True)

if os.environ.get("WALLPAPER_PREVIEW_ONLY") == "1":
    raise SystemExit(0)

scene.render.image_settings.file_format = "PNG"
scene.render.filepath = FRAMES
bpy.ops.render.render(animation=True)

