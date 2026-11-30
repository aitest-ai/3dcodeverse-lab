# V20 sources, licenses and changes

Vivi β2 and Vita β3 are **pixiv Inc. VRoid beta sample models, CC0**. Upstream mirror revision e16eb187100149a315ad92c3c9968f1d5baa6c7d, original VRM hashes, URLs and license evidence remain in THIRD_PARTY_V04.md and earlier notices. Original-resolution images, VRMs and imported editable Blender masters ship in Sources. Upstream .vroid projects are unavailable.

Fixed base: PR #172, V19 head b125f09acc71b5a1f32adbff2de7013854a4349f, containing unchanged V18 Vivi 0.6.0 and Vita 0.5.0. See docs/INPUTS_V20.json and bootstrap_inputs_v19.LOCK. Failed V19 subdivision models are not build inputs.

V20 code adds a native Body shape key, V20_CuffEase, fitted from the existing rig's posed skin planes with inverse skinning, seam averaging and a bounded neighborhood. The GLB appends position/normal deltas and expands Body morph-weight animation layout; original geometry/UVs/weights/bone/root channels and original binary data remain unchanged. Source textures retain bytes and resolution. First radial trial failed; the pose-conditioned Vivi trial modestly reduces total crossings but increases cloth self-crossings. Vita's nonzero trials failed the worst-frame gate and its selected fallback is zero. Neither is art approved or game ready.

Seven clips remain project-authored native-rig motion overlays from the earlier workflow; these are not human motion capture, a newly trained AI motion model, or newly licensed external animations. No new external model was acquired in this phase. Three.js/three-vrm vendor licenses and all earlier notices are retained. Project scripts and shape-key modifications follow repository terms, without expanding upstream rights.
