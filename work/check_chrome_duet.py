"""Check the saved Blender scene's transforms at key points in the orbit."""
import bpy

scene = bpy.context.scene
knots = [bpy.data.objects[name] for name in ("Smoked chrome knot","Bright chrome knot")]
rig = bpy.data.objects["Periodic studio light orbit"]
camera = scene.camera

def positions(frame):
    scene.frame_set(frame)
    return [o.matrix_world.copy() for o in (*knots,rig,camera)]

def max_delta(a,b):
    return max(abs(x-y) for row_a,row_b in zip(a,b) for x,y in zip(row_a,row_b))

start = positions(1)
opposite = positions(481)
restart = positions(961)
assert all(max_delta(a,b) < 1e-6 for a,b in zip(start,restart))
assert max_delta(start[-1],opposite[-1]) == 0
for i in range(2):
    assert (start[i].translation - opposite[1-i].translation).length < 1e-5
    assert (start[i].translation - opposite[i].translation).length > 4
print("The knots swap positions halfway, the camera is fixed, and every transform closes at frame 961.")
