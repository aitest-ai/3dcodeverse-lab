"""Build the V26 hero's manual posing scene from the checked close-up scene."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Names are also the labels Blender shows in Object Data > Shape Keys.
HEIGHT = "01 身高比例"
WAIST = "02 腰身寬窄"
JAW = "03 下臉寬窄"
HORIZONTAL = "04 視線左右"
VERTICAL = "05 視線上下"
BLINK = "06 眨眼"
SMILE = "07 微笑"
CONTROLS = (HEIGHT, WAIST, JAW, HORIZONTAL, VERTICAL, BLINK, SMILE)


def drive(fcurve, controller, name, expression):
    driver = fcurve.driver
    driver.type = 'SCRIPTED'
    var = driver.variables.new()
    var.name = "v"
    var.type = 'SINGLE_PROP'
    target = var.targets[0]
    target.id_type = 'KEY'
    target.id = controller
    target.data_path = controller.key_blocks[name].path_from_id("value")
    driver.expression = expression


def taper(value, center, radius):
    ratio = min(1.0, abs(value-center) / radius)
    return (1.0 - ratio*ratio) ** 2


def local_shapes(obj, controller):
    world = obj.matrix_world
    convert = world.to_3x3().inverted()
    keys = {}
    for vert in obj.data.vertices:
        x, y, z = world @ vert.co
        # Apply one continuous spatial deformation to the body and layered clothes.
        # Fade to zero before the arms; the resting skeleton stays in place.
        waist = taper(z, .99, .116 if z > .99 else .19) * (1 - min(1., max(0., (abs(x)-.18)/.055))**2)**2
        jaw = taper(z, 1.462, .055) if obj.name in ("base", "short01") else 0.
        for label, delta in ((WAIST, Vector((.13*x*waist, .13*(y+.013)*waist, 0))),
                             (JAW, Vector((.14*x*jaw, 0, 0)))):
            if delta.length < 1e-8:
                continue
            if label not in keys:
                if not obj.data.shape_keys:
                    obj.shape_key_add(name="Basis")
                key = obj.shape_key_add(name=label, from_mix=False)
                key.slider_min = -1.
                keys[label] = key
                drive(key.driver_add("value"), controller, label, "v")
            keys[label].data[vert.index].co = vert.co + convert @ delta


def build(output):
    scene = bpy.context.scene
    rig = bpy.data.objects["RootRig_you"]
    body = bpy.data.objects["base"]
    assert len(rig.data.bones) == 53 and len(body.data.shape_keys.key_blocks) == 11
    meshes = [o for o in rig.children_recursive if o.type == 'MESH']
    scene.frame_set(0)
    for data in [rig] + [o.data.shape_keys for o in meshes if o.data.shape_keys]:
        data.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    for obj in meshes:
        if obj.data.shape_keys:
            for k in list(obj.data.shape_keys.key_blocks)[1:]:
                k.value = 0.
    data = bpy.data.meshes.new("主角控制")
    data.from_pydata([(0., 0., 0.)], [], [])
    panel = bpy.data.objects.new("人物滑桿", data)
    scene.collection.objects.link(panel)
    panel.hide_render = True
    panel.shape_key_add(name="Basis")
    for label in CONTROLS:
        k = panel.shape_key_add(name=label, from_mix=False)
        k.slider_min = 0. if label in (BLINK, SMILE) else -1.
    controller = panel.data.shape_keys
    # Zoom from a fixed floor level, including the small shoe sole below origin.
    for axis in range(3):
        drive(rig.driver_add("scale", axis), controller, HEIGHT, "1+0.10*v")
    floor = min((obj.matrix_world @ v.co).z for obj in meshes for v in obj.data.vertices)
    drive(rig.driver_add("location", 2), controller, HEIGHT, f"{-floor*.10:.12g}*v")
    for obj in meshes:
        if obj.data.shape_keys:
            for k in obj.data.shape_keys.key_blocks:
                if k.name.startswith("eyeLook"):
                    horizontal = "In" in k.name or "Out" in k.name
                    positive = k.name in ("eyeLookOutLeft", "eyeLookInRight") or "Up" in k.name
                    drive(k.driver_add("value"), controller, HORIZONTAL if horizontal else VERTICAL,
                          "max(v,0)" if positive else "max(-v,0)")
                if k.name.startswith("mouthSmile") or k.name.startswith("eyeBlink"):
                    drive(k.driver_add("value"), controller,
                          SMILE if k.name.startswith("mouthSmile") else BLINK, "v")
        local_shapes(obj, controller)
    bpy.ops.object.select_all(action='DESELECT')
    panel.select_set(True)
    bpy.context.view_layer.objects.active = panel
    panel.active_shape_key_index = 1
    # Start in a front-facing full-body view. The original portrait camera remains available.
    from mathutils import Quaternion
    for area in bpy.context.screen.areas:
        if area.type == 'PROPERTIES':
            area.spaces.active.context = 'DATA'
        elif area.type == 'VIEW_3D':
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.color_type = 'TEXTURE'
            view.region_3d.view_perspective = 'ORTHO'
            view.region_3d.view_rotation = Quaternion((1, 0, 0), math.radians(90))
            view.region_3d.view_distance = 3.4
            view.region_3d.view_location = (0, 0, .87)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    if out == Path(bpy.data.filepath).resolve():
        raise ValueError("Choose a separate output scene")
    build(out)
