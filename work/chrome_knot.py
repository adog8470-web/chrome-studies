"""Model a twisted metal trefoil and render three wallpaper review frames."""
import math as m
import os
from pathlib import Path

import bpy
from mathutils import Euler, Vector

root = Path(__file__).resolve().parents[1]
work = root / "work"
out = root / "outputs"
mode = os.environ.get("CHROME_KNOT_RENDER","")
duet = mode in {"duet-preview","duet-video"}
gyro = mode in {"gyro-preview","gyro-video"}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 64
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.render.fps = 60
scene.frame_start, scene.frame_end = 1, 960
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.dither_intensity = 0
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Unlit studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0

def metal(name, color, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = 1
    shader.inputs["Roughness"].default_value = roughness
    return material

chrome = metal("Smoked titanium", (.225,.268,.310), .155)
gold = metal("Satin brass inlay", (.74,.407,.10), .212)

orientation = Euler((m.radians(9),m.radians(-18),m.radians(-7))).to_matrix()
def center(t):
    radius = 1.57+.655*m.cos(3*t)
    return Vector((radius*m.cos(2*t),.635*m.sin(3*t),radius*m.sin(2*t)))

def section(t):
    axis = (center(t+.0001)-center(t-.0001)).normalized()
    depth = Vector((0,1,0))
    u = axis.cross(depth).normalized()
    v = axis.cross(u).normalized()
    twist = t+.42*m.sin(3*t)+.28
    return (u*m.cos(twist)+v*m.sin(twist), -u*m.sin(twist)+v*m.cos(twist))

curve_steps, cross_steps = 480, 96
verts = []
for i in range(curve_steps):
    t = m.tau*i/curve_steps
    p = center(t)
    u, v = section(t)
    for j in range(cross_steps):
        a = m.tau*j/cross_steps
        # A softened, polished rectangular band rather than a circular tube.
        c, sn = m.cos(a), m.sin(a)
        x = .348*m.copysign(abs(c)**.52,c)
        y = .098*m.copysign(abs(sn)**.52,sn)
        verts.append(orientation @ (p+x*u+y*v))

faces = []
for i in range(curve_steps):
    nxt = (i+1)%curve_steps
    for j in range(cross_steps):
        side = (j+1)%cross_steps
        faces.append((i*cross_steps+j,i*cross_steps+side,
                      nxt*cross_steps+side,nxt*cross_steps+j))
mesh = bpy.data.meshes.new("Continuous beveled ribbon")
mesh.from_pydata(verts,[],faces)
mesh.update()
mesh.materials.append(chrome)
mesh.materials.append(gold)
obj = bpy.data.objects.new("Twisted chrome trefoil",mesh)
scene.collection.objects.link(obj)
for poly in mesh.polygons:
    poly.use_smooth = True
    j = poly.index%cross_steps
    edge = min(abs(j+.5),abs(j+.5-cross_steps/2),abs(j+.5-cross_steps))
    poly.material_index = int(edge < .75)

if duet:
    second = obj.copy()
    second.data = obj.data.copy()
    scene.collection.objects.link(second)
    obj.name = "Smoked chrome knot"
    second.name = "Bright chrome knot"
    second.data.materials[0] = metal("Bright silver chrome",(.50,.535,.59),.157)
    period = "2*pi*((frame-1)%960)/960"
    name_phase = ((obj,0.0),(second,m.pi))
    scale = .555
    orbit_width, orbit_depth, orbit_height = 2.42,1.82,.98
    bounding_radius = scale*max(v.co.length for v in mesh.vertices)
    separation = 2*min(orbit_width,m.hypot(orbit_depth,orbit_height))-2*bounding_radius
    assert separation > .6, "The object bounds intersect on the orbit"
    print(f"Minimum bounding-sphere clearance: {separation:.3f}",flush=True)
    for knot, offset in name_phase:
        angle = f"({period}+0.43+{offset})"
        knot.scale = (scale,scale,scale)
        for i, expr in enumerate((f"{orbit_width}*cos{angle}",f"{orbit_depth}*sin{angle}",
                                  f"{orbit_height}*sin{angle}")):
            knot.driver_add("location",i).driver.expression = expr
        for i, expr in enumerate((f".20*sin({angle}+.42)",f".21*cos({angle}-.72)",
                                  f".15*sin({angle}-.68)")):
            knot.driver_add("rotation_euler",i).driver.expression = expr

if gyro:
    bpy.data.objects.remove(obj,do_unlink=True)
    bright = metal("Polished silver chrome",(.46,.50,.55),.145)
    gyro_angle = "2*pi*((frame-1)%960)/960"

    def ribbon(name,radius,ripple,width,thickness,phase,surface):
        count, section_count = 384, 88
        vertices = []
        for i in range(count):
            t = m.tau*i/count
            radial = Vector((m.cos(t),0,m.sin(t)))
            normal = Vector((0,-1,0))
            centerline = radial*(radius+ripple*m.cos(3*t+phase))
            centerline.y = .071*m.sin(3*t+phase)
            tilt = .48*m.sin(3*t+phase)+.12
            u = radial*m.cos(tilt)+normal*m.sin(tilt)
            v = -radial*m.sin(tilt)+normal*m.cos(tilt)
            for j in range(section_count):
                a = m.tau*j/section_count
                c, s = m.cos(a), m.sin(a)
                vertices.append(centerline+u*(width*m.copysign(abs(c)**.56,c))
                                +v*(thickness*m.copysign(abs(s)**.56,s)))
        polys = [(i*section_count+j,((i+1)%count)*section_count+j,
                  ((i+1)%count)*section_count+(j+1)%section_count,
                  i*section_count+(j+1)%section_count)
                 for i in range(count) for j in range(section_count)]
        data = bpy.data.meshes.new(name+" continuous ribbon")
        data.from_pydata(vertices,[],polys)
        data.update()
        data.materials.append(surface)
        data.materials.append(gold)
        for p in data.polygons:
            p.use_smooth = True
            j = p.index%section_count+.5
            p.material_index = int(min(j,abs(j-section_count/2),section_count-j)<.75)
        ring = bpy.data.objects.new(name,data)
        scene.collection.objects.link(ring)
        return ring

    outer = ribbon("Outer dark-chrome ring",2.105,.095,.274,.096,.56,chrome)
    inner = ribbon("Inner silver-chrome ring",1.235,.072,.239,.088,2.12,bright)
    clearance = min(v.co.length for v in outer.data.vertices)-max(v.co.length for v in inner.data.vertices)
    assert clearance > .10, "The nested rings require clearance through the whole rotation"
    print(f"Guaranteed spherical clearance: {clearance:.3f}",flush=True)

    def axis_empty(name,parent=None):
        o=bpy.data.objects.new(name,None)
        scene.collection.objects.link(o)
        o.parent=parent
        return o

    assembly = axis_empty("Whole assembly rotation")
    assembly.rotation_mode = "AXIS_ANGLE"
    assembly.rotation_axis_angle = (.27,.22,.41,.884)
    assembly.driver_add("rotation_axis_angle",0).driver.expression = gyro_angle+"+.27"
    mount = axis_empty("Outer ring fixed tilt",assembly)
    mount.rotation_euler = (.245,.13,-.25)
    outer.parent = mount
    outer.driver_add("rotation_euler",1).driver.expression = f"-({gyro_angle})+.17"

    inner_spin = axis_empty("Inner ring flips within the outer ring",mount)
    inner_spin.rotation_mode = "AXIS_ANGLE"
    inner_spin.rotation_axis_angle = (.47,.956,.11,.273)
    inner_spin.driver_add("rotation_axis_angle",0).driver.expression = f"2*({gyro_angle})+.47"
    inner.parent = inner_spin
    inner.driver_add("rotation_euler",1).driver.expression = f"({gyro_angle})+.40"

def aim(obj,target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

bpy.ops.object.camera_add(location=(0,-13.5,.22) if duet or gyro else (.205,-13.5,.06))
camera = bpy.context.object
camera.data.type = "ORTHO"
camera.data.ortho_scale = 10.10 if gyro else 10.65
aim(camera,(0,0,0) if duet or gyro else (.185,0,-.16))
scene.camera = camera

# A visible white backdrop sits behind the studio lights. The rest of the
# world is dark so the light boxes remain legible in the metal.
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,9,0),rotation=(m.pi/2,0,0))
backdrop = bpy.context.object
backdrop.name = "Pure white backdrop"
white = bpy.data.materials.new("White backdrop emission")
white.use_nodes = True
nodes = white.node_tree.nodes
output_node = nodes.get("Material Output")
emission = nodes.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = (1,1,1,1)
emission.inputs["Strength"].default_value = 40
white.node_tree.links.new(emission.outputs["Emission"],output_node.inputs["Surface"])
backdrop.data.materials.append(white)

rig = bpy.data.objects.new("Periodic studio light orbit",None)
scene.collection.objects.link(rig)
rig.driver_add("rotation_euler",2).driver.expression = "2*pi*((frame-1)%960)/960"

def box(name,position,energy,w,h,color,orbit=True):
    data=bpy.data.lights.new(name,"AREA")
    light=bpy.data.objects.new(name,data)
    scene.collection.objects.link(light)
    light.location=position
    data.shape="RECTANGLE"
    data.size=w
    data.size_y=h
    data.energy=energy
    data.color=color
    aim(light,(0,0,0))
    if orbit:
        light.parent=rig

box("Long white softbox",(-3.9,-4.8,4.8),2030,5.4,1.55,(1,.984,.953))
box("Cool side strip",(4.7,-2.85,1.8),1620,1.35,5.4,(.63,.79,1))
box("Warm low reflector",(2.6,2.9,-2.2),1110,2.5,5.4,(1,.77,.47))
box("Low silver reflector",(-3.0,.8,-4.75),1230,4.2,1.6,(.88,.95,1))
box("Fixed overhead fill",(.3,-2.2,6.1),660,4.4,2.1,(1,1,1),False)

if mode in {"duet-video","gyro-video"}:
    scene.eevee.taa_render_samples = 20 if gyro else 28
    scene.render.image_settings.compression = 18
    base = "chrome_gyro" if gyro else "chrome_duet"
    folder = work/f"{base}_frames"
    folder.mkdir(exist_ok=True)
    scene.frame_set(1)
    scene.render.filepath = f"//../work/{base}_frames/frame_"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/f"{base}.blend"))
    scene.render.filepath = str(folder/"frame_")
    bpy.ops.render.render(animation=True)
    scene.frame_set(961)
    scene.render.filepath = str(work/f"{base}_wrap.png")
    bpy.ops.render.render(write_still=True)
elif mode in {"duet-preview","gyro-preview"}:
    scene.render.resolution_percentage = 40
    for frame in (1,117,220,356,481,597,700,836):
        scene.frame_set(frame)
        scene.render.filepath = str(work/f"{'gyro' if gyro else 'duet'}_phase_{frame:04}.png")
        bpy.ops.render.render(write_still=True)
elif mode == "video":
    scene.eevee.taa_render_samples = 24
    folder = work / "chrome_knot_frames"
    folder.mkdir(exist_ok=True)
    scene.render.filepath = str(folder/"frame_")
    bpy.ops.render.render(animation=True)
    scene.frame_set(961)
    scene.render.filepath = str(work/"chrome_knot_wrap.png")
    bpy.ops.render.render(write_still=True)
else:
    scene.frame_set(1)
    scene.render.filepath = "//../work/chrome_knot_frames/frame_"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"chrome_knot.blend"))
    scene.render.resolution_percentage = 40
    for frame in (1,241,481):
        scene.frame_set(frame)
        scene.render.filepath = str(work/f"knot_phase_{frame:04}.png")
        bpy.ops.render.render(write_still=True)
