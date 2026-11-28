"""Cold-open checks for the manual scene, including evaluated world-space geometry."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

scene = bpy.context.scene
panel = bpy.data.objects["人物滑桿"]
controls = list(panel.data.shape_keys.key_blocks)[1:]
assert panel == bpy.context.view_layer.objects.active and len(controls) == 7
assert all(not k.value for k in controls)
rig = bpy.data.objects["RootRig_you"]
assert len(rig.data.bones) == 53
assert all(i.packed_file for i in bpy.data.images if i.type == 'IMAGE')


def set_value(i, value):
    controls[i].value = value
    bpy.context.view_layer.update()


def points(name):
    obj = bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts = np.empty(len(obj.data.vertices)*3, np.float32)
    obj.data.vertices.foreach_get("co", pts)
    mat = np.array(obj.matrix_world)
    return pts.reshape(-1,3) @ mat[:3,:3].T + mat[:3,3]


def layer_width(name, region, i):
    pts = points(name)
    mask = region(pts.T)
    xs = np.flatnonzero(mask)
    original = np.ptp(pts[xs,0])
    set_value(i,-1.)
    low = np.ptp(points(name)[xs,0])
    set_value(i,1.)
    high = np.ptp(points(name)[xs,0])
    set_value(i,0.)
    assert low < original*.96 < original*1.04 < high and np.allclose(pts,points(name)), name
    return [round(w*100, 2) for w in (low, original, high)]


report = {}
for val in (-1.,0.,1.):
    set_value(0,val)
    floor = points("TrueMPFBBody_you.shoes03")[:,2].min()
    top = points("short01")[:,2].max()
    report[str(val)] = [float(floor),float(top-floor)]
set_value(0,0.)
assert np.ptp([v[0] for v in report.values()]) < 1e-5
assert abs(report["1.0"][1]/report["0.0"][1]-1.1)<1e-5
assert abs(report["-1.0"][1]/report["0.0"][1]-.9)<1e-5
waist = lambda xyz: (abs(xyz[2]-.99)<.025) & (abs(xyz[0])<.20)
lower_face = lambda xyz: (abs(xyz[2]-1.462)<.015) & (xyz[1]<-.058)
report["waist_width_cm"] = {n: layer_width(n,waist,1) for n in
                           ("base","V26_you_HoodedLayer_Base","OpenSourceCloth_you_namuhekam_male_polo_shirt")}
report["face_width_cm"] = layer_width("base",lower_face,2)
for i, mesh in ((3, "high-poly"), (4, "high-poly"), (5, "base"), (6, "base")):
    neutral = points(mesh)
    for value in ([1., -1.] if i in (3,4) else [1.]):
        set_value(i, value)
        assert np.max(np.linalg.norm(points(mesh)-neutral,axis=1)) > .001, controls[i].name
    set_value(i,0.)
    assert np.allclose(points(mesh),neutral)
for i in range(7):
    set_value(i, .65)
scene.frame_set(43)
assert all(abs(k.value-.65)<1e-5 for k in controls)
for keys in bpy.data.shape_keys:
    if keys.animation_data:
        assert all(f.driver.is_valid for f in keys.animation_data.drivers)
assert all(f.driver.is_valid for f in rig.animation_data.drivers)
print(json.dumps(report, indent=2))
