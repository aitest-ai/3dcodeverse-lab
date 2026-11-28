"""Add editable eye targets and one close-up performance to the V26 hero GLB."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np

SOURCE_SHA = "f6a4e98ecdd4e36f93b353a74448ffb0d3d79437fc695bfed65596ffc7ea8c7b"
FLOAT = 5126
DIRECTIONS = (("Out", 18), ("In", -18), ("Up", -10), ("Down", 10))
# Seconds, gaze toward +X, head yaw degrees, blink, smile, brow raise.
BEATS = [
    (0, 0, 0, 0, 0, 0), (.40, 0, 0, 0, 0, 0),
    (.52, 1, 0, 0, 0, .10), (.68, 1, 4, 0, 0, .18),
    (.96, .43, 13, 0, .04, .18), (1.36, .43, 13, 0, .06, .13),
    (1.46, 0, 11, .84, .08, .08), (1.57, -.28, 8, 0, .13, .05),
    (1.87, 0, 0, 0, .55, .10), (2.42, 0, 0, 0, .55, .10),
    (2.90, 0, 0, 0, 0, 0),
]


def unpack_glb(raw):
    magic, version, length, size, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("Invalid GLB header")
    doc = json.loads(raw[20:20 + size])
    offset = 20 + size
    n, kind = struct.unpack_from("<I4s", raw, offset)
    if kind != b"BIN\0" or n != len(raw) - offset - 8:
        raise ValueError("Expected embedded GLB binary data")
    return doc, bytearray(raw[offset + 8:])


def pack_glb(doc, binary):
    doc["buffers"][0]["byteLength"] = len(binary)
    meta = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    payload = struct.pack("<I4s", len(meta), b"JSON") + meta
    payload += struct.pack("<I4s", len(binary), b"BIN\0") + binary
    return struct.pack("<4sII", b"glTF", 2, len(payload) + 12) + payload


def vec3(doc, binary, index):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    assert acc["componentType"] == FLOAT and acc["type"] == "VEC3"
    offset = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    return np.ndarray((acc["count"], 3), "<f4", binary, offset,
                      strides=(view.get("byteStride", 12), 4)).astype(float)


def append_floats(doc, binary, values, kind, target=None):
    values = np.asarray(values, dtype="<f4").reshape(-1, {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[kind])
    view = {"buffer": 0, "byteOffset": len(binary), "byteLength": values.nbytes}
    if target is not None:
        view["target"] = target
    binary.extend(values.tobytes())
    doc["bufferViews"].append(view)
    doc["accessors"].append({
        "bufferView": len(doc["bufferViews"]) - 1, "componentType": FLOAT,
        "count": len(values), "type": kind, "min": values.min(0).tolist(),
        "max": values.max(0).tolist(),
    })
    return len(doc["accessors"]) - 1


def add_eyes(doc, binary, mesh):
    primitive, = mesh["primitives"]
    positions = vec3(doc, binary, primitive["attributes"]["POSITION"])
    normals = vec3(doc, binary, primitive["attributes"]["NORMAL"])
    names, targets = [], []
    for side, sign in (("Left", 1), ("Right", -1)):
        mask = positions[:, 0] * sign > 0
        pts = np.unique(positions[mask], axis=0)
        # Fit the globe in local coordinates, including the hidden rear surface.
        system = np.column_stack((2 * pts, np.ones(len(pts))))
        center = np.linalg.lstsq(system, (pts * pts).sum(1), rcond=None)[0][:3]
        for direction, degrees in DIRECTIONS:
            horizontal = direction in ("In", "Out")
            angle = math.radians(degrees * (sign if horizontal else 1))
            c, s = math.cos(angle), math.sin(angle)
            matrix = np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)) if horizontal else
                              ((1, 0, 0), (0, c, -s), (0, s, c)))
            dp, dn = np.zeros_like(positions), np.zeros_like(normals)
            dp[mask] = (positions[mask] - center) @ matrix.T + center - positions[mask]
            dn[mask] = normals[mask] @ matrix.T - normals[mask]
            targets.append({k: append_floats(doc, binary, v, "VEC3", 34962)
                            for k, v in (("POSITION", dp), ("NORMAL", dn))})
            names.append("eyeLook" + direction + side)
    primitive["targets"] = targets
    mesh.setdefault("extras", {})["targetNames"] = names
    mesh["weights"] = [0.] * len(names)


def quat_mul(a, b):
    av, bv = a[:3], b[:3]
    return np.r_[a[3] * bv + b[3] * av + np.cross(av, bv), a[3] * b[3] - av @ bv]


def head_rotations(nodes, head):
    ancestors = []
    child = head
    parents = {c: i for i, node in enumerate(nodes) for c in node.get("children", [])}
    while child in parents:
        child = parents[child]
        ancestors.append(child)
    world = np.array([0., 0., 0., 1.])
    for i in reversed(ancestors):
        world = quat_mul(world, np.array(nodes[i].get("rotation", [0, 0, 0, 1])))
    inverse = world * [-1, -1, -1, 1]
    rest = np.array(nodes[head]["rotation"])
    for _, _, yaw, *_ in BEATS:
        half = math.radians(yaw) / 2
        turn = np.array([0., math.sin(half), 0., math.cos(half)])
        local = quat_mul(quat_mul(inverse, turn), world)
        q = quat_mul(local, rest)
        yield q / np.linalg.norm(q)


def build(source, output):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Expected the original V26 you.glb. See README.")
    if source.resolve() == output.resolve():
        raise ValueError("Choose a separate output file")
    doc, binary = unpack_glb(raw)
    nodes = doc["nodes"]
    eyes = next(n for n in nodes if n["name"] == "TrueMPFBBody_you.high-poly")
    add_eyes(doc, binary, doc["meshes"][eyes["mesh"]])
    clip = {"name": "NoticeAndSmile", "samplers": [], "channels": []}
    time = append_floats(doc, binary, [row[0] for row in BEATS], "SCALAR")

    def channel(index, path, values, kind):
        sampler = len(clip["samplers"])
        clip["samplers"].append({"input": time, "output": append_floats(doc, binary, values, kind),
                                 "interpolation": "LINEAR"})
        clip["channels"].append({"sampler": sampler, "target": {"node": index, "path": path}})

    head = next(i for i, n in enumerate(nodes) if n["name"] == "head")
    channel(head, "rotation", list(head_rotations(nodes, head)), "VEC4")
    for i, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        names = doc["meshes"][node["mesh"]].get("extras", {}).get("targetNames", [])
        rows = []
        for _, gaze, _, blink, smile, brow in BEATS:
            values = {"eyeLookOutLeft": max(0, gaze), "eyeLookInRight": max(0, gaze),
                      "eyeLookInLeft": max(0, -gaze), "eyeLookOutRight": max(0, -gaze),
                      "eyeBlinkLeft": blink, "eyeBlinkRight": blink, "browInnerUp": brow,
                      "mouthSmileLeft": smile, "mouthSmileRight": smile}
            rows.append([values.get(key, 0.) for key in names])
        if names and np.any(rows):
            channel(i, "weights", rows, "SCALAR")
    doc.setdefault("animations", []).append(clip)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(pack_glb(doc, binary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
