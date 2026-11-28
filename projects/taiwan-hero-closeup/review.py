"""Open the delivered GLB in a clean Blender scene, sample its animation and render it."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

glb, output = map(lambda v: Path(v).resolve(), sys.argv[sys.argv.index("--") + 1:])
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
scene.frame_start = 0
scene.frame_end = 87
bpy.ops.import_scene.gltf(filepath=str(glb))
def mesh_with_key(key):
    return next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys
                and key in obj.data.shape_keys.key_blocks)


eyes = mesh_with_key("eyeLookOutLeft")
body = next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys
            and len(obj.data.shape_keys.key_blocks) == 11)
rig = bpy.data.objects["RootRig_you"]
assert len(rig.data.bones) == 53
assert len(body.data.shape_keys.key_blocks) == 11
assert len(eyes.data.shape_keys.key_blocks) == 9
for image in bpy.data.images:
    if image.type == 'IMAGE':
        assert image.packed_file and min(image.size) > 0, image.name


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


focus = (0, -.045, 1.495)
bpy.ops.object.camera_add(location=(0, -1.25, 1.513))
camera = bpy.context.object
aim(camera, focus)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = .335
scene.camera = camera
for name, location, power, size, color in [
    ("Window", (-.75, -.95, 2.2), 38, .85, (1, .87, .78)),
    ("Fill", (.7, -.7, 1.70), 23, .75, (.77, .87, 1)),
    ("Rim", (.35, .7, 2.1), 18, .6, (1, .90, .79)),
]:
    bpy.ops.object.light_add(type='AREA', location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.shape = 'DISK'
    light.data.size = size
    light.data.color = color
    aim(light, focus)
scene.world = bpy.data.worlds.new("Portrait background")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.21, .25, .28, 1)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 80
scene.cycles.use_denoising = False
scene.cycles.use_animated_seed = False
scene.render.resolution_x = 440
scene.render.resolution_y = 460
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
report = {}
for frame in (0, 16, 29, 44, 58, 87):
    scene.frame_set(frame)
    report[frame] = {
        "gaze": eyes.data.shape_keys.key_blocks["eyeLookOutLeft"].value,
        "blink": body.data.shape_keys.key_blocks["eyeBlinkLeft"].value,
        "smile": body.data.shape_keys.key_blocks["mouthSmileLeft"].value,
        "head": list(rig.pose.bones["head"].matrix.to_quaternion()),
    }
assert report[16]["gaze"] > .85 and report[29]["gaze"] < .55, report
assert report[44]["blink"] > .65 and report[58]["smile"] > .50, report
assert abs(sum(x*y for x,y in zip(report[0]["head"], report[29]["head"]))) < .997, report
assert report[87]["gaze"] < .001 and report[87]["smile"] < .001, report
(output / "reimport-check.json").write_text(json.dumps(report, indent=2))
scene.frame_set(0)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.object.select_all(action='DESELECT')
eyes.select_set(True)
bpy.context.view_layer.objects.active = eyes
scene.render.filepath = "//renders/"
bpy.ops.wm.save_as_mainfile(filepath=str(output / "hero-closeup.blend"))
for frame in (0, 16, 29, 44, 58):
    scene.frame_set(frame)
    scene.render.filepath = str(output / f"portrait-{frame:02d}.png")
    bpy.ops.render.render(write_still=True)
