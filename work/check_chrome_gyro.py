"""Verify relative motion and loop closure in the exported Blender scene."""
import bpy
from mathutils import Vector

scene = bpy.context.scene
outer = bpy.data.objects["Outer dark-chrome ring"]
inner = bpy.data.objects["Inner silver-chrome ring"]
whole = bpy.data.objects["Whole assembly rotation"]
mount = bpy.data.objects["Outer ring fixed tilt"]
lights = bpy.data.objects["Periodic studio light orbit"]
cam = scene.camera
animated = (outer, inner, whole, mount, lights, cam)

def transforms(frame):
    scene.frame_set(frame)
    return [o.matrix_world.copy() for o in animated]

def delta(a,b):
    return max(abs(x-y) for row_a,row_b in zip(a,b) for x,y in zip(row_a,row_b))

initial = transforms(1)
mid = transforms(117)
end = transforms(961)
assert all(delta(a,b)<1e-6 for a,b in zip(initial,end))
assert delta(initial[2],mid[2]) > .3
assert delta(initial[3].inverted() @ initial[0],mid[3].inverted() @ mid[0]) > .3
assert delta(initial[3].inverted() @ initial[1],mid[3].inverted() @ mid[1]) > .3
assert (initial[0].to_3x3() @ Vector((0,1,0))).dot(
    initial[1].to_3x3() @ Vector((0,1,0))) != (
    (mid[0].to_3x3() @ Vector((0,1,0))).dot(mid[1].to_3x3() @ Vector((0,1,0))))
assert delta(initial[-1],mid[-1])==0
for frame in range(1,961,8):
    state = transforms(frame)
    assert (state[0].translation-state[1].translation).length < 1e-6
print("The rings share one stationary center, both rotate, and the whole assembly and lights close the loop.")
