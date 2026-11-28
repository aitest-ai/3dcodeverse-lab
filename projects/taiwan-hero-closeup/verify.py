"""Verify the unchanged neutral asset and separately exercise every new target."""
import hashlib
import sys
from copy import deepcopy
from pathlib import Path

import numpy as np

from build import SOURCE_SHA, unpack_glb, vec3


def verify(source, result):
    assert hashlib.sha256(source).hexdigest() == SOURCE_SHA
    old, old_bytes = unpack_glb(source)
    new, new_bytes = unpack_glb(result)
    assert new_bytes[:len(old_bytes)] == old_bytes
    eye = next(n["mesh"] for n in old["nodes"] if n["name"] == "TrueMPFBBody_you.high-poly")
    mesh = new["meshes"][eye]
    primitive, = mesh["primitives"]
    xyz = vec3(new, new_bytes, primitive["attributes"]["POSITION"])
    normals = vec3(new, new_bytes, primitive["attributes"]["NORMAL"])
    names = mesh["extras"]["targetNames"]
    expected = {f"eyeLook{direction}{side}" for direction in ("In", "Out", "Up", "Down")
                for side in ("Left", "Right")}
    assert len(names) == len(primitive["targets"]) == 8 and set(names) == expected
    assert mesh["weights"] == [0.] * 8
    for name, target in zip(names, primitive["targets"]):
        side = xyz[:, 0] > 0 if name.endswith("Left") else xyz[:, 0] < 0
        dp = vec3(new, new_bytes, target["POSITION"])
        dn = vec3(new, new_bytes, target["NORMAL"])
        assert not np.any(dp[~side]) and not np.any(dn[~side]), name
        assert np.max(np.linalg.norm(dp[side], axis=1)) > .001, name
        assert np.allclose(np.linalg.norm(normals + dn, axis=1), np.linalg.norm(normals, axis=1),
                           atol=1e-5), name
        # Every pairwise distance to one reference vertex is invariant under rigid rotation.
        original = xyz[side]
        rotated = (xyz + dp)[side]
        assert np.allclose(np.linalg.norm(original - original[0], axis=1),
                           np.linalg.norm(rotated - rotated[0], axis=1), atol=1e-6), name
        front = side & (xyz[:, 2] > np.quantile(xyz[side, 2], .95))
        delta = dp[front].mean(0)
        outward = 1 if name.endswith("Left") else -1
        if "Up" in name:
            assert delta[1] > 0
        elif "Down" in name:
            assert delta[1] < 0
        else:
            assert delta[0] * outward * (1 if "Out" in name else -1) > 0
    comparable = deepcopy(new)
    assert [a["name"] for a in comparable.pop("animations")] == ["NoticeAndSmile"]
    restored = comparable["meshes"][eye]
    restored.pop("weights")
    restored.pop("extras")
    restored["primitives"][0].pop("targets")
    comparable["buffers"][0]["byteLength"] = old["buffers"][0]["byteLength"]
    for key in ("accessors", "bufferViews"):
        comparable[key] = comparable[key][:len(old[key])]
    assert comparable == old, "Unexpected changes to the original asset"
    print("PASS: neutral bytes, meshes, skeleton, materials, textures, original face targets, eight gaze targets")


if __name__ == "__main__":
    verify(*(Path(arg).read_bytes() for arg in sys.argv[1:]))
