"""Builds the cast as finished skeletal meshes (v0.44): every marine role and every war-frame model is ONE welded,
skinned mesh on the UE5 mannequin skeleton, not a body with boxes bolted to its bones.

  /Game/Characters/Cast/SKM_DV_Marine_<Role>   rifleman, medic, radio, gunner
  /Game/Characters/Cast/SKM_DV_Frame_<Model>   trooper, hunter, breacher, sentinel
  /Game/Characters/Cast/MI_DV_*                the material slots (M_DVGear_v2 instances)

How: the mannequin's mesh is copied (with its skin weights) as the body; the kit is modelled around it in its rest
pose from rounded and sculpted primitives (superellipsoids reshaped per piece), every piece tagged with its material
slot; the whole thing is merged and its weights transferred from the mannequin (closest point on the surface, then
smoothed), and saved as a skeletal mesh on SK_Mannequin with the mannequin's physics asset, so every animation,
the ragdoll and the first-person view work unchanged.

Run headless (path without spaces):
  UnrealEditor-Cmd.exe DeltaVDominion.uproject -ExecutePythonScript="<path>/build_characters.py -quit" -nullrhi -unattended
"""

import math
import sys

import unreal

lib = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
gs = unreal
CAST = "/Game/Characters/Cast"
GEAR_MAT = "/Game/Characters/Gear/M_DVGear_v2"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"


def log(msg):
    unreal.log("CAST " + msg)


# --------------------------------------------------------------------------------------------
# Small vector maths (tuples)
# --------------------------------------------------------------------------------------------

def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a):
    l = length(a) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)
def lerp(a, b, t): return add(a, mul(sub(b, a), t))


def set_slot(dm, slot):
    """Every triangle of dm onto material slot `slot`."""
    sel = gs.GeometryScript_MeshSelection.create_select_all_mesh_selection(dm, unreal.GeometryScriptMeshSelectionType.TRIANGLES)
    sel = sel[1] if isinstance(sel, tuple) else sel
    gs.GeometryScript_Materials.set_material_id_for_mesh_selection(dm, sel, slot)


def frame(x_axis, z_hint):
    """An orthonormal frame with X along x_axis and Z as close to z_hint as it can be."""
    x = norm(x_axis)
    y = norm(cross(z_hint, x))
    if length(y) < 1e-3:
        y = norm(cross((0, 0, 1) if abs(x[2]) < 0.9 else (1, 0, 0), x))
    z = cross(x, y)
    return x, y, z


# --------------------------------------------------------------------------------------------
# Shapes: superellipsoids of radius 50, reshaped
# --------------------------------------------------------------------------------------------

def spow(v, e):
    return math.copysign(abs(v) ** e, v)


SHAPES = {
    "box": (0.14, 0.14, None),
    "slab": (0.08, 0.12, None),
    "pouch": (0.4, 0.22, None),
    "ball": (1.0, 1.0, None),
    "cyl": (0.12, 1.0, None),
    "plate": (0.12, 0.12, lambda x, y, z: (x - 0.018 * y * y + 22.0, y, z)),
    "visor": (0.3, 0.2, lambda x, y, z: (x - 0.03 * y * y + 35.0, y, z)),
    "torso": (0.35, 0.32, lambda x, y, z: (x * (0.78 + 0.22 * (z + 50) / 100), y * (0.7 + 0.3 * (z + 50) / 100), z)),
    "limb": (0.45, 0.6, lambda x, y, z: (x, y * (1 - 0.28 * (x + 50) / 100), z * (1 - 0.28 * (x + 50) / 100))),
    "dome": (0.6, 0.7, lambda x, y, z: (x, y, max(z * 0.8, -6.0))),
    "wedge": (0.16, 0.16, lambda x, y, z: (x * (1 - 0.35 * (z + 50) / 100), y * (1 - 0.15 * (z + 50) / 100), z)),
}


def _helmet(x, y, z):
    rim = -14.0 if x < 10 else -14.0 + (x - 10) * 0.45
    if abs(y) > 30 and x > -10:
        rim = max(rim, -2.0)
    return x, y, max(z, rim)


def _helm(x, y, z):
    if z < 0:
        y *= 1.0 + z / 160.0
        x *= 1.0 + z / 260.0
    if z > 5 and x > 0:
        x *= 1.06
    return x, y, z


SHAPES["helmet"] = (0.75, 0.85, _helmet)
SHAPES["helm"] = (0.55, 0.5, _helm)

_UNIT = {}


def unit_points(shape, steps=(28, 40)):
    """The shape's vertices (radius-50 space) and a template mesh, cached per shape."""
    if shape in _UNIT:
        return _UNIT[shape]
    e1, e2, post = SHAPES[shape]
    dm = unreal.DynamicMesh()
    gs.GeometryScript_Primitives.append_sphere_lat_long(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 50.0, steps[0], steps[1])
    _, positions, _ = gs.GeometryScript_MeshQueries.get_all_vertex_positions(dm, False)
    pts = []
    for p in gs.GeometryScript_List.convert_vector_list_to_array(positions):
        l = math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z) or 1.0
        nx, ny, nz = p.x / l, p.y / l, p.z / l
        th, ph = math.atan2(ny, nx), math.asin(max(-1.0, min(1.0, nz)))
        x = 50.0 * spow(math.cos(ph), e1) * spow(math.cos(th), e2)
        y = 50.0 * spow(math.cos(ph), e1) * spow(math.sin(th), e2)
        z = 50.0 * spow(math.sin(ph), e1)
        if post:
            x, y, z = post(x, y, z)
        pts.append((x, y, z))
    # Normalise to a unit bounding box centred on the origin, so a piece's size is exactly its bounds.
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    d = [max(hi[i] - lo[i], 1e-3) for i in range(3)]
    pts = [((p[0] - c[0]) / d[0], (p[1] - c[1]) / d[1], (p[2] - c[2]) / d[2]) for p in pts]
    _UNIT[shape] = (pts, dm)
    return _UNIT[shape]


class Build:
    """Collects pieces into one mesh, each piece on a material slot."""

    def __init__(self, bones):
        self.bones = bones
        self.mesh = unreal.DynamicMesh()
        gs.GeometryScript_Materials.enable_material_i_ds(self.mesh)
        f = norm(sub(bones["spine_05"], bones["pelvis"]))  # not used directly
        self.up = (0.0, 0.0, 1.0)
        self.fwd = (0.0, 1.0, 0.0)          # the mannequin faces +Y in its own mesh space
        self.right = norm(sub(bones["upperarm_r"], bones["upperarm_l"]))

    def B(self, name):
        return self.bones[name]

    def piece(self, shape, centre, size, slot, x_axis=None, z_hint=None):
        """A shape sized size=(X, Y, Z) cm in a frame whose X is x_axis (default: forward) and Z near z_hint (up)."""
        pts, template = unit_points(shape)
        x, y, z = frame(x_axis or self.fwd, z_hint or self.up)
        out = []
        for p in pts:
            q = add(add(mul(x, p[0] * size[0]), mul(y, p[1] * size[1])), mul(z, p[2] * size[2]))
            v = add(centre, q)
            out.append(unreal.Vector(v[0], v[1], v[2]))
        dm = unreal.DynamicMesh()
        gs.GeometryScript_MeshEdits.append_mesh(dm, template, unreal.Transform())
        gs.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, gs.GeometryScript_List.convert_array_to_vector_list(out))
        gs.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
        gs.GeometryScript_UVs.set_mesh_u_vs_from_box_projection(dm, 0, unreal.Transform(), unreal.GeometryScriptMeshSelection())
        gs.GeometryScript_Materials.enable_material_i_ds(dm)
        set_slot(dm, slot)
        gs.GeometryScript_MeshEdits.append_mesh(self.mesh, dm, unreal.Transform())

    def rod(self, a, b, dia, slot):
        d = norm(sub(b, a))
        other = self.fwd if abs(dot(d, self.fwd)) < 0.9 else self.right
        x = norm(cross(d, other))       # perpendicular to the rod, so the shape's Z (the cylinder axis) lands on it
        self.piece("cyl", lerp(a, b, 0.5), (dia, dia, length(sub(b, a))), slot, x_axis=x, z_hint=d)

    def limb(self, shape, a, b, t, length_cm, width, thick, offset, slot):
        A, Bp = self.B(a), self.B(b)
        self.piece(shape, add(lerp(A, Bp, t), offset), (length_cm, thick, width), slot, x_axis=sub(Bp, A), z_hint=self.fwd)


# --------------------------------------------------------------------------------------------
# The cast
# --------------------------------------------------------------------------------------------

# Material slots. Each entry: name, parameters for M_DVGear_v2.
MARINE_SLOTS = [
    ("Uniform", dict(Color=(0.16, 0.17, 0.09), Fabric=1, Camo=1, UVScale=6.0, Roughness=0.6)),
    ("KitCamo", dict(Color=(0.15, 0.155, 0.085), Fabric=1, Camo=1, UVScale=0.05, Roughness=0.6)),
    ("Polymer", dict(Color=(0.035, 0.037, 0.036), Fabric=0, Metal=0, Wear=0.15, UVScale=0.05, Roughness=0.5)),
    ("Lens", dict(Color=(0.02, 0.03, 0.035), Fabric=0, Metal=0.2, Wear=0, UVScale=0.05, Roughness=0.06)),
    ("GlowCyan", dict(Color=(0.15, 0.75, 1.0), Emissive=(0.9, 4.5, 6.0), Wear=0, UVScale=0.05, Roughness=0.3)),
    ("Black", dict(Color=(0.03, 0.031, 0.03), Fabric=1, UVScale=0.05, Roughness=0.7)),
    ("Leather", dict(Color=(0.075, 0.055, 0.035), Fabric=1, UVScale=0.05, Roughness=0.65)),
    ("Red", dict(Color=(0.55, 0.03, 0.02), Fabric=1, UVScale=0.05)),
    ("White", dict(Color=(0.75, 0.74, 0.7), Fabric=1, UVScale=0.05)),
    ("Steel", dict(Color=(0.09, 0.1, 0.06), Fabric=0, Metal=0, Wear=0.8, UVScale=0.05, Roughness=0.55)),
    ("Skin", dict(Color=(0.42, 0.28, 0.21), Fabric=0, Metal=0, Wear=0, UVScale=0.05, Roughness=0.48)),
    ("Eyes", dict(Color=(0.06, 0.04, 0.03), Fabric=0, Metal=0, Wear=0, UVScale=0.05, Roughness=0.08)),
    ("Vest", dict(Roughness=0.75, Metallic=0.0)),     # v0.46: the TRELLIS plate carrier, textured (see TEXTURED)
]
# Skin tones per marine (the MPFB heads are different people; the material follows them).
SKIN = {"rifleman": (0.46, 0.3, 0.22), "medic": (0.42, 0.29, 0.2), "radio": (0.16, 0.09, 0.06), "gunner": (0.44, 0.29, 0.21)}
FRAME_SLOTS = [
    ("Endo", dict(Color=(0.045, 0.047, 0.05), Fabric=0, Metal=1, Wear=0.5, UVScale=6.0, Roughness=0.42)),
    ("Armour", dict(Color=(0.032, 0.036, 0.04), Fabric=0, Metal=0, Wear=0.7, UVScale=0.05, Roughness=0.5)),
    ("Frame", dict(Color=(0.05, 0.05, 0.055), Fabric=0, Metal=1, Wear=0.2, UVScale=0.05, Roughness=0.45)),
    ("Chrome", dict(Color=(0.55, 0.56, 0.58), Fabric=0, Metal=1, Wear=0.2, UVScale=0.05, Roughness=0.18)),
    ("GlowRed", dict(Color=(1.0, 0.06, 0.02), Emissive=(30.0, 1.8, 0.6), Wear=0, UVScale=0.05, Roughness=0.3)),
    ("Hazard", dict(Color=(0.85, 0.28, 0.03), Fabric=0, Wear=0.85, UVScale=0.05, Roughness=0.5)),
    ("GlowAmber", dict(Color=(1.0, 0.45, 0.05), Emissive=(18.0, 8.0, 0.9), Wear=0, UVScale=0.05, Roughness=0.3)),
    ("Helm", dict(Roughness=0.4, Metallic=0.6)),      # v0.46: the TRELLIS robot helmet, textured
    ("Chest", dict(Roughness=0.45, Metallic=0.5)),    # v0.47: the TRELLIS chest plate (sentinel), textured
]


def marine(b, role):
    U, K, P, L, C, BK, LE, RD, WH, ST = range(10)
    head, neck = b.B("head"), b.B("neck_01")
    chest, belly, pelvis = b.B("spine_05"), b.B("spine_03"), b.B("pelvis")
    F, R, Up = b.fwd, b.right, b.up
    top = add(head, mul(Up, 6))
    # Head: balaclava, covered high-cut helmet, rails, NVG mount, ear defenders, boom mic, AR visor and readout.
    b.piece("ball", add(add(head, mul(Up, 3)), mul(F, 1)), (21, 18, 25), BK)
    b.piece("helmet", add(add(top, mul(Up, 1)), mul(F, -0.5)), (24.5, 22, 16.5), K)
    for s in (-1, 1):
        b.piece("slab", add(top, mul(R, 11.2 * s)), (11, 1.4, 2.2), P)
        b.piece("cyl", add(add(top, mul(R, 10.2 * s)), mul(Up, -5.5)), (6.5, 6.5, 3.5), P, x_axis=F, z_hint=R)
    b.piece("box", add(add(top, mul(F, 11)), mul(Up, 4.5)), (2.5, 5, 3), P)
    b.piece("visor", add(add(top, mul(F, 9.5)), mul(Up, -4.5)), (5, 17, 6), L)
    b.piece("slab", add(add(top, mul(F, 11)), mul(Up, -7)), (0.5, 12, 0.4), C)
    b.rod(add(add(top, mul(R, 10)), mul(Up, -6)), add(add(add(head, mul(F, 9)), mul(R, 4)), mul(Up, -4)), 0.7, P)
    # Plate carrier, cummerbund, shoulder straps, magazines, admin pouch, light, radio, IFF strobe.
    core = lerp(chest, belly, 0.35)
    b.piece("plate", add(core, mul(F, 11.5)), (9, 33, 33), K)
    b.piece("plate", add(core, mul(F, -11.5)), (9, 32, 32), K, x_axis=mul(F, -1))
    for s in (-1, 1):
        b.piece("box", add(lerp(chest, belly, 0.6), mul(R, 15.5 * s)), (22, 4, 15), K)
        b.piece("slab", add(add(chest, mul(Up, 7)), mul(R, 9 * s)), (26, 6, 3), K)
    for i in (-1, 0, 1):
        p = add(add(add(belly, mul(F, 17.5)), mul(R, 8.5 * i)), mul(Up, 1))
        b.piece("pouch", p, (6.5, 8, 12), K)
        b.piece("box", add(add(p, mul(Up, 7)), mul(F, -0.5)), (3, 6.5, 3), P)
        b.piece("slab", add(add(p, mul(Up, 3.5)), mul(F, 3.4)), (0.6, 4, 2), BK)   # pouch flap buckle
    b.piece("pouch", add(add(chest, mul(F, 16.5)), mul(Up, -2)), (4.5, 18, 9), K)
    b.piece("box", add(add(add(chest, mul(F, 18)), mul(R, 10.5)), mul(Up, 4)), (2, 3, 3), C)
    b.piece("pouch", add(add(add(belly, mul(R, -18)), mul(F, -3)), mul(Up, 4)), (7, 6, 15), K)
    b.rod(add(add(add(belly, mul(R, -18)), mul(F, -4)), mul(Up, 12)), add(add(add(belly, mul(R, -19)), mul(F, -6)), mul(Up, 30)), 0.8, P)
    b.piece("box", add(add(add(chest, mul(F, -17)), mul(R, -8)), mul(Up, 6)), (3, 3, 2), C)
    # A name tape and unit patch: small details that sell it.
    b.piece("slab", add(add(chest, mul(F, 16.6)), mul(Up, 5)), (0.4, 12, 2.4), BK)
    # Pack by role.
    pack = add(add(belly, mul(Up, 9)), mul(F, -24))
    if role == "medic":
        b.piece("pouch", pack, (15, 27, 32), K)
        b.piece("slab", add(add(pack, mul(F, -7.8)), mul(Up, 4)), (0.6, 12, 12), WH)
        b.piece("slab", add(add(pack, mul(F, -8.2)), mul(Up, 4)), (0.6, 9, 2.8), RD)
        b.piece("slab", add(add(pack, mul(F, -8.2)), mul(Up, 4)), (0.6, 2.8, 9), RD)
    elif role == "radio":
        b.piece("box", pack, (15, 26, 34), ST)
        b.rod(add(add(pack, mul(Up, 16)), mul(R, 9)), add(add(add(pack, mul(Up, 85)), mul(R, 11)), mul(F, -4)), 0.7, P)
        b.rod(add(add(pack, mul(Up, 16)), mul(R, -9)), add(add(pack, mul(Up, 34)), mul(R, -10)), 1.5, P)
        b.piece("box", add(add(add(pack, mul(F, -7.6)), mul(Up, 12)), mul(R, 8)), (0.8, 2, 2), C)
    elif role == "gunner":
        b.piece("pouch", add(pack, mul(F, -1)), (18, 30, 37), K)
        b.piece("box", add(add(add(belly, mul(R, 19)), mul(F, -2)), mul(Up, -6)), (12, 7, 10), ST)
    else:
        b.piece("pouch", pack, (14, 26, 31), K)
        b.rod(add(add(pack, mul(Up, 14)), mul(R, 10)), add(add(add(chest, mul(F, 12)), mul(R, 11)), mul(Up, 2)), 1.2, BK)
    # Belt, dump pouch; per side: gloves, elbow and knee pads, sleeve and cargo pockets, boots, holster.
    b.piece("box", add(pelvis, mul(Up, 7)), (28, 34, 6), LE)
    b.piece("pouch", add(add(pelvis, mul(F, -14)), mul(Up, 2)), (8, 16, 10), K)
    for side in ("_l", "_r"):
        out = 1.0 if side == "_r" else -1.0
        hand, low, up_, thigh, calf, foot = (b.B(n + side) for n in ("hand", "lowerarm", "upperarm", "thigh", "calf", "foot"))
        b.piece("ball", add(hand, mul(R, out)), (10, 8, 10), BK)
        b.piece("ball", add(low, mul(F, -2)), (8, 8, 8), P)
        b.limb("pouch", "upperarm" + side, "lowerarm" + side, 0.35, 7, 6, 1.2, mul(R, out * 6), K)
        b.piece("plate", add(add(calf, mul(F, 7)), mul(Up, 1)), (5, 11, 12), P)
        b.limb("pouch", "thigh" + side, "calf" + side, 0.5, 14, 11, 4, mul(R, out * 8), K)
        b.piece("box", add(add(foot, mul(F, 5)), mul(Up, -3)), (12, 28, 13), LE, x_axis=R)
        if side == "_r":
            b.limb("box", "thigh" + side, "calf" + side, 0.3, 18, 9, 5, mul(R, 11), P)
        if side == "_l" and role == "medic":
            b.limb("box", "upperarm" + side, "lowerarm" + side, 0.4, 7, 13, 13.5, (0, 0, 0), WH)


def frame_model(b, model):
    EN, AR, FR, CH, GR, HZ, GA = range(7)
    head = b.B("head")
    chest, belly, pelvis = b.B("spine_05"), b.B("spine_03"), b.B("pelvis")
    F, R, Up = b.fwd, b.right, b.up
    top = add(head, mul(Up, 6))
    b.piece("helm", add(add(top, mul(Up, 0.5)), mul(F, -0.5)), (21, 18, 23), AR)
    b.piece("visor", add(add(top, mul(F, 8)), mul(Up, -1)), (4, 15, 9), FR)
    b.piece("slab", add(add(top, mul(Up, 11.5)), mul(F, -1)), (14, 2, 2), HZ)
    if model == "hunter":
        b.piece("ball", add(top, mul(F, 10.5)), (4, 6, 6), GR)
        for s in (-1, 1):
            b.piece("ball", add(add(add(top, mul(F, 10)), mul(R, 5.5 * s)), mul(Up, -3)), (2, 2.4, 2.4), GA)
    elif model == "breacher":
        b.piece("slab", add(add(top, mul(F, 10.2)), mul(Up, 1.5)), (1, 12, 1.4), GR)
        b.piece("slab", add(add(top, mul(F, 10.2)), mul(Up, -2)), (1, 9, 1.4), GR)
        for i in range(-2, 3):
            b.piece("slab", add(add(top, mul(F, 11.4)), mul(R, 3 * i)), (0.8, 0.6, 9), CH)
    elif model == "sentinel":
        for i in range(3):
            a = i * 2 * math.pi / 3
            b.piece("ball", add(add(add(top, mul(F, 10)), mul(R, math.sin(a) * 3.5)), mul(Up, math.cos(a) * 3.5)), (2.5, 3, 3), GR)
        b.rod(add(add(top, mul(Up, 9)), mul(F, -6)), add(add(top, mul(Up, 30)), mul(F, -9)), 0.9, FR)
        b.piece("ball", add(add(top, mul(Up, 31)), mul(F, -9)), (2.5, 2.5, 2.5), GA)
    else:
        b.piece("visor", add(add(top, mul(F, 9)), mul(Up, 0.5)), (2, 14, 2.6), GR)
    for s in (-1, 1):
        b.rod(add(add(add(head, mul(R, 5 * s)), mul(Up, -5)), mul(F, -2)), add(add(add(chest, mul(R, 7 * s)), mul(Up, 5)), mul(F, -3)), 1.4, CH)
    core = lerp(chest, belly, 0.4)
    b.piece("torso", add(core, mul(Up, 2)), (27, 38, 38), AR)
    b.piece("cyl", add(add(core, mul(F, 13.4)), mul(Up, 2)), (6, 6, 1.6), GR, x_axis=R, z_hint=F)
    for i in range(-2, 3):
        b.piece("slab", add(add(core, mul(F, 14.4)), mul(Up, 2 + 1.2 * i)), (0.6, 7, 0.45), FR)
    for s in (-1, 1):
        b.piece("slab", add(add(chest, mul(Up, 10)), mul(R, 11 * s)), (9, 6, 1.2), HZ)
    for i in range(3):
        b.piece("box", add(add(belly, mul(F, 7)), mul(Up, -(6 + i * 5))), (10, 20 - i * 2, 3), FR)
    b.piece("box", add(add(belly, mul(Up, 14)), mul(F, -20)), (11, 22, 26), FR)
    for s in (-1, 1):
        base = add(add(add(belly, mul(Up, 20)), mul(F, -26)), mul(R, 6 * s))
        b.rod(base, add(base, mul(Up, 18)), 4, FR)
        b.piece("cyl", add(base, mul(Up, 18.5)), (3, 3, 0.8), GR)
    b.piece("box", add(pelvis, mul(Up, 3)), (18, 28, 8), FR)
    b.piece("dome", add(add(pelvis, mul(F, 9)), mul(Up, -2)), (12, 16, 5), AR, x_axis=Up, z_hint=F)
    for side in ("_l", "_r"):
        out = 1.0 if side == "_r" else -1.0
        sh, el, wr, hip, kn, an = (b.B(n + side) for n in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot"))
        b.piece("dome", add(add(sh, mul(Up, 4)), mul(R, out * 2)), (15, 14, 9), AR)
        b.piece("slab", add(add(sh, mul(Up, 8.5)), mul(R, out * 2)), (10, 1.6, 0.8), HZ)
        b.limb("limb", "upperarm" + side, "lowerarm" + side, 0.5, 22, 9, 9, (0, 0, 0), FR)
        b.rod(add(lerp(sh, el, 0.2), mul(F, 5)), add(lerp(sh, el, 0.95), mul(F, 4)), 1.6, CH)
        b.piece("ball", el, (7.5, 7.5, 7.5), FR)
        b.limb("limb", "lowerarm" + side, "hand" + side, 0.45, 22, 10, 9, (0, 0, 0), AR)
        b.piece("ball", add(wr, mul(norm(sub(wr, el)), 4)), (8, 7, 9), FR)
        b.limb("limb", "thigh" + side, "calf" + side, 0.45, 28, 15, 15, mul(F, 1.5), AR)
        b.rod(add(lerp(hip, kn, 0.15), mul(R, out * 8)), add(lerp(hip, kn, 0.9), mul(R, out * 7)), 2, CH)
        b.piece("ball", kn, (9, 9, 9), FR)
        b.piece("dome", add(kn, mul(F, 5)), (10, 10, 6), AR, x_axis=Up, z_hint=F)
        b.limb("limb", "calf" + side, "foot" + side, 0.45, 30, 12, 12, mul(F, 1.5), AR)
        b.piece("box", add(add(an, mul(F, 6)), mul(Up, -4)), (11, 26, 8), FR, x_axis=R)
        if model == "breacher" and out < 0:
            b.limb("plate", "lowerarm" + side, "hand" + side, 0.5, 48, 34, 4, mul(R, -7), AR)
            b.limb("slab", "lowerarm" + side, "hand" + side, 0.5, 36, 2, 5, add(mul(R, -9), mul(Up, 12)), HZ)


# --------------------------------------------------------------------------------------------
# Assets
# --------------------------------------------------------------------------------------------

def material_instance(name, params):
    path = CAST + "/MI_DV_" + name
    if lib.does_asset_exist(path):
        mi = lib.load_asset(path)
    else:
        mi = tools.create_asset("MI_DV_" + name, CAST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", lib.load_asset(GEAR_MAT))
    for k, v in params.items():
        if isinstance(v, tuple):
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
        else:
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    lib.save_loaded_asset(mi)
    return mi


BLENDER_OUT = "C:/Users/Public/dvtest/blender/cast"
TEX_MAT = "/Game/Characters/Gear/M_DVTextured"


def textured_master():
    """A plain PBR master for generated models (v0.46): their baked colour map times a tint, with roughness and
    metal as parameters, and a little emissive from the bright red/cyan in the map so visors glow."""
    if lib.does_asset_exist(TEX_MAT):
        return lib.load_asset(TEX_MAT)
    m = tools.create_asset("M_DVTextured", "/Game/Characters/Gear", unreal.Material, unreal.MaterialFactoryNew())
    t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
    t.set_editor_property("parameter_name", "Albedo")
    tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, 250)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    mult = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    mel.connect_material_expressions(t, "RGB", mult, "A")
    mel.connect_material_expressions(tint, "", mult, "B")
    mel.connect_material_property(mult, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for name, val, prop, y in (("Roughness", 0.6, unreal.MaterialProperty.MP_ROUGHNESS, 400), ("Metallic", 0.0, unreal.MaterialProperty.MP_METALLIC, 500)):
        sp = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -300, y)
        sp.set_editor_property("parameter_name", name)
        sp.set_editor_property("default_value", val)
        mel.connect_material_property(sp, "", prop)
    # Glow where the map is a saturated red: the visor slit.
    mask = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 650)
    mask.set_editor_property("code", "float s = c.r - max(c.g, c.b); return c * saturate((s - 0.25) * 4.0) * Glow;")
    mask.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", "c")
    gi = unreal.CustomInput()
    gi.set_editor_property("input_name", "Glow")
    mask.set_editor_property("inputs", [ci, gi])
    glow = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 700)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 0.0)
    mel.connect_material_expressions(t, "RGB", mask, "c")
    mel.connect_material_expressions(glow, "", mask, "Glow")
    mel.connect_material_property(mask, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    m.set_editor_property("used_with_skeletal_mesh", True)
    mel.recompile_material(m)
    lib.save_loaded_asset(m)
    return m


def textured_instance(tex_file, params):
    """Import a generated model's colour map and make its material."""
    import os
    stem = os.path.splitext(os.path.basename(tex_file))[0]
    folder = CAST + "/Textures"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", os.path.join(BLENDER_OUT, tex_file))
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", "T_" + stem)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    tex = lib.load_asset(folder + "/T_" + stem)
    path = CAST + "/MI_DV_Tex_" + stem
    mi = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset("MI_DV_Tex_" + stem, CAST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", textured_master())
    if tex:
        mel.set_material_instance_texture_parameter_value(mi, "Albedo", tex)
    for k, v in params.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    mel.set_material_instance_scalar_parameter_value(mi, "Glow", 25.0 if "helmet" in stem else 0.0)
    lib.save_loaded_asset(mi)
    return mi


def load_blender(b, name):
    """The kit modelled in Blender (Scripts/blender_cast.py): per material slot, triangles with their own normals and
    UVs, appended onto the build. Returns the set of slots it brought, or None if there's no Blender output."""
    import json, os, struct
    jp, bp = os.path.join(BLENDER_OUT, name + ".json"), os.path.join(BLENDER_OUT, name + ".bin")
    if not (os.path.exists(jp) and os.path.exists(bp)):
        return None
    header = json.load(open(jp))
    data = open(bp, "rb").read()

    def block(entry, fmt):
        off, n = entry
        return struct.unpack_from("<%d%s" % (n, fmt), data, off)
    slots = set()
    for slot, e in header["slots"].items():
        p, nrm, uv, t = block(e["p"], "f"), block(e["n"], "f"), block(e["uv"], "f"), block(e["t"], "i")
        buf = unreal.GeometryScriptSimpleMeshBuffers()
        buf.set_editor_property("vertices", [unreal.Vector(p[i], p[i + 1], p[i + 2]) for i in range(0, len(p), 3)])
        buf.set_editor_property("normals", [unreal.Vector(nrm[i], nrm[i + 1], nrm[i + 2]) for i in range(0, len(nrm), 3)])
        buf.set_editor_property("uv0", [unreal.Vector2D(uv[i], uv[i + 1]) for i in range(0, len(uv), 2)])
        buf.set_editor_property("triangles", [unreal.IntVector(t[i], t[i + 1], t[i + 2]) for i in range(0, len(t), 3)])
        dm = unreal.DynamicMesh()
        dm.append_buffers_to_mesh(buf)
        gs.GeometryScript_Materials.enable_material_i_ds(dm)
        set_slot(dm, int(slot))
        gs.GeometryScript_MeshEdits.append_mesh(b.mesh, dm, unreal.Transform())
        slots.add(int(slot))
    log("%s: Blender kit, slots %s" % (name, sorted(slots)))
    return slots


def build_character(name, slots, dress, variant):
    manny = lib.load_asset(MANNY)
    source = unreal.DynamicMesh()
    gs.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(manny, source, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    bones = {}
    for bn in ("head", "neck_01", "spine_03", "spine_04", "spine_05", "pelvis") + tuple(n + s for n in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot") for s in ("_l", "_r")):
        info = gs.GeometryScript_BoneWeights.get_bone_info(source, bn)[2]
        t = info.get_editor_property("world_transform").translation
        bones[bn] = (t.x, t.y, t.z)
    b = Build(bones)
    # The body: the mannequin's own surface, every triangle on slot 0.
    body = unreal.DynamicMesh()
    gs.GeometryScript_MeshEdits.append_mesh(body, source, unreal.Transform())
    gs.GeometryScript_Materials.enable_material_i_ds(body)
    set_slot(body, 0)
    import json, os
    face = False
    textures = {}
    jp = os.path.join(BLENDER_OUT, name + ".json")
    if os.path.exists(jp):
        hdr = json.load(open(jp))
        face = "10" in hdr["slots"] and slots is MARINE_SLOTS
        textures = hdr.get("textures", {})
    if face:
        # A real head goes on: the mannequin's own is cut away just above the collar line.
        neck = gs.GeometryScript_BoneWeights.get_bone_info(source, "neck_02")[2].get_editor_property("world_transform").translation
        frame = unreal.Transform(location=unreal.Vector(0, 0, neck.z + 1.0))
        co = unreal.GeometryScriptMeshPlaneCutOptions()
        co.set_editor_property("fill_holes", False)
        gs.GeometryScript_MeshBooleans.apply_mesh_plane_cut(body, frame, co)
    gs.GeometryScript_MeshEdits.append_mesh(b.mesh, body, unreal.Transform())
    if load_blender(b, name) is None:
        dress(b, variant)
    # Skin the merged mesh from the mannequin: closest point on its surface, then a little smoothing so plates
    # don't tear at the joints.
    opts = unreal.GeometryScriptTransferBoneWeightsOptions()
    opts.set_editor_property("transfer_method", unreal.TransferBoneWeightsMethod.CLOSEST_POINT_ON_SURFACE)
    gs.GeometryScript_BoneWeights.transfer_bone_weights_from_mesh(source, b.mesh, opts)
    mats = {}
    for i, (slot, params) in enumerate(slots):
        if slot == "Skin":
            # Each marine's own skin tone.
            params = dict(params, Color=SKIN.get(variant, params["Color"]))
            slot = "Skin_" + variant
        if str(i) in textures:
            mats[unreal.Name("%02d_%s" % (i, slot))] = textured_instance(textures[str(i)], params)
        elif slot in ("Vest", "Helm", "Chest"):
            mats[unreal.Name("%02d_%s" % (i, slot))] = material_instance("Polymer", MARINE_SLOTS[2][1])     # unused here
        else:
            mats[unreal.Name("%02d_%s" % (i, slot))] = material_instance(slot, params)
    path = CAST + "/" + name
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    o = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions()
    o.set_editor_property("materials", mats)
    o.set_editor_property("enable_recompute_normals", False)
    o.set_editor_property("enable_recompute_tangents", True)
    result = gs.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(b.mesh, manny.get_editor_property("skeleton"), path, o)
    sk = result[0] if isinstance(result, tuple) else result
    if not sk:
        raise RuntimeError("could not create " + path)
    sk.set_editor_property("physics_asset", manny.get_editor_property("physics_asset"))
    lib.save_loaded_asset(sk)
    log("%s tris %d" % (name, b.mesh.get_triangle_count()))


try:
    if not lib.does_directory_exist(CAST):
        lib.make_directory(CAST)
    only = [a for a in sys.argv if a.startswith("SKM_")]
    for role in ("rifleman", "medic", "radio", "gunner"):
        if only and "SKM_DV_Marine_" + role.capitalize() not in only:
            continue
        build_character("SKM_DV_Marine_" + role.capitalize(), MARINE_SLOTS, marine, role)
    for model in ("trooper", "hunter", "breacher", "sentinel"):
        if only and "SKM_DV_Frame_" + model.capitalize() not in only:
            continue
        build_character("SKM_DV_Frame_" + model.capitalize(), FRAME_SLOTS, frame_model, model)
    log("OK")
except Exception:
    import traceback
    unreal.log_error("CAST FAIL " + traceback.format_exc())
finally:
    if "-quit" in sys.argv:
        unreal.SystemLibrary.quit_editor()
