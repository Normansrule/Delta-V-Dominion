"""Models the cast's kit in Blender (v0.45) and writes it out for Scripts/build_characters.py to weld and skin in UE.

Run headless with the MPFB2 extension installed (for the marines' faces):
  blender -b --python Scripts/blender_cast.py -- <bones.json> <out_dir> [character ...]

Coordinates are the UE mannequin's own mesh space in centimetres (forward +Y, right -X, up +Z), read from
bones.json (dumped from UE). Nothing is converted on the way in or out: positions go back to UE as plain numbers,
with the triangle winding reversed for UE's left-handed space.

Modelling: every piece is a primitive built in its own frame at its real size, then shaped (curved plates, tapered
limbs, a high-cut helmet shell), bevelled with real widths in centimetres and, where it should be soft, subdivided.
Details a modeller would add are here too: MOLLE webbing on the carrier, buckles, chin straps, boot soles, cable
runs. The marines' heads are MPFB2 (MakeHuman, CC0) human heads, each its own person, scaled and turned onto the
mannequin's neck; their eyes come with them.

Output per character: <out_dir>/<name>.bin + <name>.json (per material slot: positions, normals, UVs, triangles).
"""

import json
import math
import os
import struct
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BONES = json.load(open(argv[0])) if argv else {}
OUT = argv[1] if len(argv) > 1 else "."
ONLY = argv[2:]


def V(t):
    return Vector((t[0], t[1], t[2]))


class Kit:
    def __init__(self):
        self.parts = []     # (object, slot)
        self.textures = {}  # slot -> texture file written next to the character (TRELLIS models)
        self.fwd = Vector((0, 1, 0))
        self.up = Vector((0, 0, 1))
        self.right = (V(BONES["upperarm_r"]) - V(BONES["upperarm_l"])).normalized()

    def B(self, name):
        return V(BONES[name])

    # -- frames -----------------------------------------------------------------------------
    def frame(self, x_axis=None, z_hint=None):
        x = (x_axis if x_axis is not None else self.fwd).normalized()
        zh = z_hint if z_hint is not None else self.up
        y = zh.cross(x)
        if y.length < 1e-4:
            y = (Vector((0, 0, 1)) if abs(x.z) < 0.9 else Vector((1, 0, 0))).cross(x)
        y.normalize()
        z = x.cross(y)
        return Matrix((x, y, z)).transposed()

    # -- primitives ---------------------------------------------------------------------------
    def piece(self, shape, centre, size, slot, x_axis=None, z_hint=None, bevel=None, subsurf=0, cuts=0):
        """A shape of size (X, Y, Z) cm in the frame (X = x_axis, Z near z_hint) at centre, on material `slot`."""
        sx, sy, sz = size
        bm = bmesh.new()
        if shape in ("ball", "helmet", "helm", "dome"):
            bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.5)
        elif shape == "cyl":
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.5, radius2=0.5, depth=1.0)
        else:
            bmesh.ops.create_cube(bm, size=1.0)
            n = cuts or (6 if shape in ("plate", "visor", "torso") else 3 if shape in ("limb", "wedge") else 0)
            if n:
                bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n, use_grid_fill=True)
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z          # unit space, -0.5..0.5
            if shape == "plate":
                x -= 0.5 * (2 * y) ** 2 * 0.35          # the sides curve back round the ribcage
            elif shape == "visor":
                x -= 0.5 * (2 * y) ** 2 * 0.7
            elif shape == "torso":
                t = z + 0.5
                x *= 0.78 + 0.22 * t
                y *= 0.7 + 0.3 * t
            elif shape == "limb":
                k = 1.0 - 0.28 * (x + 0.5)
                y *= k
                z *= k
            elif shape == "wedge":
                t = z + 0.5
                x *= 1.0 - 0.35 * t
                y *= 1.0 - 0.15 * t
            elif shape == "dome":
                z = max(z * 0.8, -0.06)
            elif shape == "helmet":
                rim = -0.14 if x < 0.1 else -0.14 + (x - 0.1) * 0.45
                if abs(y) > 0.3 and x > -0.1:
                    rim = max(rim, -0.02)
                z = max(z, rim)
            elif shape == "helm":
                if z < 0:
                    y *= 1.0 + z / 1.6
                    x *= 1.0 + z / 2.6
                if z > 0.05 and x > 0:
                    x *= 1.06
            v.co = Vector((x * sx, y * sy, z * sz))
        # Real-size bevels on hard pieces: the edge highlight that sells pressed or moulded parts.
        if bevel is None:
            bevel = {"box": 0.12, "slab": 0.08, "pouch": 0.32, "plate": 0.1, "visor": 0.2, "wedge": 0.12, "limb": 0.3, "torso": 0.18, "cyl": 0.1}.get(shape, 0.0)
        mat = self.frame(x_axis, z_hint)
        c = V(centre) if not isinstance(centre, Vector) else centre
        for v in bm.verts:
            v.co = mat @ v.co + c
        me = bpy.data.meshes.new("p")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("p", me)
        bpy.context.scene.collection.objects.link(ob)
        if bevel > 0 and shape not in ("ball", "helmet", "helm", "dome"):
            m = ob.modifiers.new("bevel", "BEVEL")
            m.width = max(0.15, bevel * min(sx, sy, sz))
            m.segments = 3
            m.limit_method = "ANGLE"
            m.harden_normals = False
        if subsurf or shape in ("pouch", "torso", "limb", "helmet", "helm", "dome"):
            m = ob.modifiers.new("subsurf", "SUBSURF")
            m.levels = subsurf or 1
            m.render_levels = m.levels
        ws = ob.modifiers.new("smooth", "WEIGHTED_NORMAL") if shape in ("box", "slab", "plate", "wedge", "cyl") else None
        for p in me.polygons:
            p.use_smooth = True
        self.parts.append((ob, slot))
        return ob

    def glb(self, path, slot, centre, size, yaw=180.0, lift=0.0):
        """A TRELLIS-generated model (v0.46): imported from its GLB, fitted into a box of size (X fwd, Y side, Z up) cm
        at centre, turned to face forward. It keeps its own UVs, and its baked colour texture goes out with it."""
        if not os.path.exists(path):
            print("CASTB missing", path)
            return None
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        for o in bpy.data.objects:
            if o not in before and o.type != "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
        if not new:
            return None
        bpy.ops.object.select_all(action="DESELECT")
        for o in new:
            o.select_set(True)
        bpy.context.view_layer.objects.active = new[0]
        if len(new) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.parent = None
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        me = ob.data
        lo = Vector((min(v.co[i] for v in me.vertices) for i in range(3)))
        hi = Vector((max(v.co[i] for v in me.vertices) for i in range(3)))
        mid, ext = (lo + hi) / 2, hi - lo
        rz = Matrix.Rotation(math.radians(yaw), 3, "Z")
        # After the turn, Blender's -Y (the glTF front) points along the cast's forward (+Y).
        frame = self.frame()
        c = V(centre) if not isinstance(centre, Vector) else centre
        for v in me.vertices:
            q = rz @ (v.co - mid)
            e = rz @ ext
            ex, ey, ez = abs(e.x), abs(e.y), abs(e.z)
            # Kit frame: X forward (here Blender Y), Y side (Blender X), Z up.
            local = Vector((q.y / ey * size[0], -q.x / ex * size[1], q.z / ez * size[2] + lift))
            v.co = frame @ local + c
        ob["uvmode"] = "mesh"
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        if tris > 16000:
            # v0.47: generated meshes come out dense and even; a planar-aware collapse keeps the silhouette and the
            # baked texture at a fraction of the size.
            dec = ob.modifiers.new("decimate", "DECIMATE")
            dec.ratio = 16000.0 / tris
            dec.use_collapse_triangulate = True
        img = None
        for m in me.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image and any(l.to_socket.name == "Base Color" for l in n.outputs[0].links):
                        img = n.image
        if img is not None:
            tex = os.path.splitext(os.path.basename(path))[0] + ".png"
            img.filepath_raw = os.path.join(OUT, tex)
            img.file_format = "PNG"
            img.save()
            self.textures[slot] = tex
        for poly in me.polygons:
            poly.use_smooth = True
        self.parts.append((ob, slot))
        return ob

    def rod(self, a, b, dia, slot):
        a, b = V(a) if not isinstance(a, Vector) else a, V(b) if not isinstance(b, Vector) else b
        d = (b - a)
        other = self.fwd if abs(d.normalized().dot(self.fwd)) < 0.9 else self.right
        x = d.normalized().cross(other).normalized()
        return self.piece("cyl", (a + b) / 2, (dia, dia, d.length), slot, x_axis=x, z_hint=d.normalized(), bevel=0.0)

    def limb(self, shape, a, b, t, length, width, thick, offset, slot, **kw):
        A, Bp = self.B(a), self.B(b)
        return self.piece(shape, A.lerp(Bp, t) + V(offset), (length, thick, width), slot, x_axis=Bp - A, z_hint=self.fwd, **kw)

    def molle(self, centre, normal_axis, width, rows, slot, row_gap=2.6, cell=3.8):
        """Rows of MOLLE webbing on a surface facing normal_axis: short stitched strap segments."""
        side = self.up.cross(normal_axis).normalized()
        n = int(width // cell)
        for r in range(rows):
            for i in range(n):
                p = centre + side * ((i - (n - 1) / 2) * cell) + self.up * (-r * row_gap)
                self.piece("slab", p, (0.5, cell - 0.8, 2.0), slot, x_axis=normal_axis, bevel=0.15)


# --------------------------------------------------------------------------------------------
# MPFB2 heads
# --------------------------------------------------------------------------------------------

def mpfb_head(k, slot_skin, slot_eyes, macros):
    """A MakeHuman head for this marine: macros set the person; the head is cut at the neck, scaled to the
    mannequin's head and turned to face +Y. Returns False if MPFB isn't installed."""
    import importlib
    hs = None
    for m in list(sys.modules):
        if m.endswith("mpfb.services.humanservice"):
            hs = importlib.import_module(m).HumanService
        if m.endswith("mpfb.entities.objectproperties"):
            hop = importlib.import_module(m).HumanObjectProperties
        if m.endswith("mpfb.services.targetservice"):
            ts = importlib.import_module(m).TargetService
    if hs is None:
        print("CASTB no MPFB")
        return False
    human = hs.create_human()
    for key, val in macros.items():
        hop.set_value(key, val, entity_reference=human)
    ts.reapply_macro_details(human)
    bpy.context.view_layer.update()
    # Read the final shape (shape keys applied) with the helper-hiding modifiers off, so indices match the base mesh.
    for mod in human.modifiers:
        mod.show_viewport = False
        mod.show_render = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = human.evaluated_get(dg)
    me = ev.to_mesh()
    groups = {g.index: g.name for g in human.vertex_groups}

    def members(name):
        gi = [i for i, n in groups.items() if n == name]
        if not gi:
            return []
        out = []
        for v in human.data.vertices:
            for g in v.groups:
                if g.group == gi[0] and g.weight > 0.5:
                    out.append(v.index)
                    break
        return out

    neck = members("joint-neck")
    head_top_idx = members("joint-head-2") or members("joint-head")
    body = set(members("body"))
    eyes = set(members("helper-l-eye")) | set(members("helper-r-eye"))
    co = [human.matrix_world @ me.vertices[i].co for i in range(len(me.vertices))]
    neck_c = sum((co[i] for i in neck), Vector()) / max(1, len(neck))
    top_z = max(co[i].z for i in body)
    # Scale the head (neck joint to crown) to the mannequin's (neck_02 to the crown, about 23 cm).
    target_h = (k.B("head").z + 17.0) - k.B("neck_02").z
    s = target_h / max(1e-3, (top_z - neck_c.z))
    cut = neck_c.z + 0.02 / max(s / 100.0, 1e-3) * 0.0 + (top_z - neck_c.z) * 0.06
    rot = Matrix.Rotation(math.pi, 3, "Z")     # MPFB faces -Y; the mannequin faces +Y
    anchor = k.B("neck_02") + Vector((0, 1.0, -1.5))

    def put(idx_set, slot):
        bm = bmesh.new()
        vmap = {}
        for f in me.polygons:
            vs = list(f.vertices)
            if not all(v in idx_set for v in vs):
                continue
            if slot == slot_skin and min(co[v].z for v in vs) < cut:
                continue
            for v in vs:
                if v not in vmap:
                    p = rot @ ((co[v] - neck_c) * s) + anchor
                    vmap[v] = bm.verts.new(p)
            try:
                bm.faces.new([vmap[v] for v in vs])
            except ValueError:
                pass
        mesh = bpy.data.meshes.new("head")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new("head", mesh)
        bpy.context.scene.collection.objects.link(ob)
        k.parts.append((ob, slot))

    put(body, slot_skin)
    put(eyes, slot_eyes)
    ev.to_mesh_clear()
    bpy.data.objects.remove(human, do_unlink=True)
    return True


# --------------------------------------------------------------------------------------------
# The cast
# --------------------------------------------------------------------------------------------

# Marine slots (must match build_characters.py MARINE_SLOTS order).
U, KC, P, L, C, BK, LE, RD, WH, ST, SK, EY = range(12)
VEST = 12       # the TRELLIS plate carrier's own textured slot (v0.46)
PEOPLE = {
    "rifleman": dict(gender=1.0 * 0, african=0.1, asian=0.1, caucasian=0.8, age=0.45, muscle=0.7, weight=0.5),
    "medic": dict(gender=1.0, african=0.2, asian=0.5, caucasian=0.3, age=0.4, muscle=0.5, weight=0.5),
    "radio": dict(gender=0.0, african=0.9, asian=0.0, caucasian=0.1, age=0.5, muscle=0.6, weight=0.55),
    "gunner": dict(gender=0.0, african=0.2, asian=0.1, caucasian=0.7, age=0.6, muscle=0.9, weight=0.65),
}


def marine(k, role):
    F, R, Up = k.fwd, k.right, k.up
    head, chest, belly, pelvis = k.B("head"), k.B("spine_05"), k.B("spine_03"), k.B("pelvis")
    top = head + Up * 6
    has_face = mpfb_head(k, SK, EY, PEOPLE[role])
    if not has_face:
        k.piece("ball", head + Up * 3 + F * 1, (21, 18, 25), BK)
    # Helmet: a covered high-cut shell with a rim, rails, an NVG shroud, ear defenders on their band, a chin strap,
    # and the AR monocle on its arm over the right eye (the sci-fi edge, on a soldier you can see the face of).
    k.piece("helmet", top + Up * 2.6 - F * 0.8, (27, 24.5, 18.5), KC)   # sized over a real skull
    for s in (-1, 1):
        k.piece("slab", top + R * (11.6 * s) + Up * 0.5, (11, 1.4, 2.2), P)
        k.piece("cyl", top + R * (10.6 * s) - Up * 6.0, (6.5, 6.5, 3.5), P, x_axis=F, z_hint=R * s)
        k.rod(top + R * (10.0 * s) - Up * 8.0 + F * 1.0, head + F * 7.5 - Up * 8.5 + R * (2.5 * s), 0.9, BK)
    k.piece("box", top + F * 11.5 + Up * 4.5, (2.5, 5, 3), P)
    k.rod(top + R * 9.5 + F * 6 + Up * 1.5, top + R * 4 + F * 10.5 - Up * 3.0, 0.8, P)
    k.piece("visor", top + R * 3.6 + F * 11.0 - Up * 3.8, (1.5, 5.5, 3.6), L)
    k.piece("slab", top + R * 3.6 + F * 11.7 - Up * 5.4, (0.3, 4.0, 0.3), C)
    # v0.47 detail: an IFF strip glowing on the back of the helmet, a battery pack under it, and a helmet light.
    k.piece("slab", top - F * 12.2 + Up * 3.5, (0.6, 9, 1.4), C)
    k.piece("box", top - F * 11.8 + Up * 0.5, (3.5, 7, 4.5), P)
    k.piece("cyl", top + R * 10.8 + F * 4 + Up * 2.5, (2.6, 2.6, 5), P, x_axis=R, z_hint=F)
    k.piece("cyl", top + R * 10.8 + F * 6.6 + Up * 2.5, (2.2, 2.2, 0.6), L, x_axis=F, z_hint=R)
    # Plate carrier: curved plates in a camo cover, MOLLE webbing, cummerbund, padded shoulder straps with buckles.
    core = chest.lerp(belly, 0.35)
    if role in ("rifleman", "gunner") and k.glb(TRELLIS + "/vest_marine.glb", VEST, core + Up * 4 + F * 1.5, (36, 42, 50)):
        tvest = True       # v0.46: the TRELLIS coyote plate carrier, pouches and all
    else:
        tvest = False
    vest_parts = len(k.parts)
    k.piece("plate", core + F * 11.5, (9, 33, 33), KC)
    k.piece("plate", core - F * 11.5, (9, 32, 32), KC, x_axis=-F)
    k.molle(core + F * 16.3 + Up * 9.5, F, 26, 2, KC)
    k.molle(core - F * 16.0 + Up * 11.0, -F, 26, 4, KC)
    for s in (-1, 1):
        k.piece("box", chest.lerp(belly, 0.6) + R * (15.5 * s), (22, 4, 15), KC)
        k.piece("pouch", chest + Up * 7 + R * (9 * s), (24, 6.5, 3.4), KC)
        k.piece("box", core + F * 14.5 + R * (14.5 * s) + Up * 13, (1.2, 3.2, 3.4), P)   # side-release buckles
    for i in (-1, 0, 1):
        p = belly + F * 17.5 + R * (8.5 * i) + Up * 1
        k.piece("pouch", p, (6.5, 8, 12), KC)
        k.piece("box", p + Up * 7 - F * 0.5, (3, 6.5, 3), P)
        k.piece("slab", p + Up * 3.5 + F * 3.4, (0.6, 4, 2), BK)
    k.piece("pouch", chest + F * 16.5 - Up * 2, (4.5, 18, 9), KC)
    k.piece("slab", chest + F * 16.9 + Up * 3.5, (0.4, 12, 2.4), BK)                      # name tape
    k.piece("box", chest + F * 18 + R * 10.5 + Up * 4, (2, 3, 3), C)
    k.piece("pouch", belly - R * 18 - F * 3 + Up * 4, (7, 6, 15), KC)
    k.rod(belly - R * 18 - F * 4 + Up * 12, belly - R * 19 - F * 6 + Up * 30, 0.8, P)
    k.piece("box", chest - F * 17 - R * 8 + Up * 6, (3, 3, 2), C)
    if tvest:
        for ob, _ in k.parts[vest_parts:]:      # the modelled carrier gives way to the generated one
            bpy.data.objects.remove(ob, do_unlink=True)
        del k.parts[vest_parts:]
    pack = belly + Up * 9 - F * 24
    if role == "medic":
        k.piece("pouch", pack, (15, 27, 32), KC)
        k.piece("slab", pack - F * 7.8 + Up * 4, (0.6, 12, 12), WH)
        k.piece("slab", pack - F * 8.2 + Up * 4, (0.6, 9, 2.8), RD)
        k.piece("slab", pack - F * 8.2 + Up * 4, (0.6, 2.8, 9), RD)
    elif role == "radio":
        k.piece("box", pack, (15, 26, 34), ST)
        k.rod(pack + Up * 16 + R * 9, pack + Up * 85 + R * 11 - F * 4, 0.7, P)
        k.rod(pack + Up * 16 - R * 9, pack + Up * 34 - R * 10, 1.5, P)
        k.piece("box", pack - F * 7.6 + Up * 12 + R * 8, (0.8, 2, 2), C)
        for i in range(3):
            k.piece("cyl", pack - F * 7.7 + Up * (2 - 5 * i) - R * 6, (2.2, 2.2, 1.0), P, x_axis=R, z_hint=-F)   # dials
    elif role == "gunner":
        k.piece("pouch", pack - F * 1, (18, 30, 37), KC)
        k.piece("box", belly + R * 19 - F * 2 - Up * 6, (12, 7, 10), ST)
        k.rod(belly + R * 16 - F * 1 - Up * 2, belly + R * 8 + F * 12 + Up * 4, 2.4, LE)     # the belt feed
    else:
        k.piece("pouch", pack, (14, 26, 31), KC)
        k.rod(pack + Up * 14 + R * 10, chest + F * 12 + R * 11 + Up * 2, 1.2, BK)
    # Compression straps on every pack.
    for z in (6, -6):
        k.piece("slab", pack - F * 7.9 + Up * z, (0.4, 22, 2.2), BK)
    # Belt with a buckle, dump pouch; per side: gloves, elbow and knee pads with straps, pockets, boots with soles.
    k.piece("box", pelvis + Up * 7, (28, 34, 6), LE)
    k.piece("box", pelvis + Up * 7 + F * 14.5, (1.2, 6, 4.4), P)
    k.piece("pouch", pelvis - F * 14 + Up * 2, (8, 16, 10), KC)
    for side in ("_l", "_r"):
        out = 1.0 if side == "_r" else -1.0
        hand, low, calf, foot = (k.B(n + side) for n in ("hand", "lowerarm", "calf", "foot"))
        k.piece("ball", hand + R * out, (10, 8, 10), BK)
        k.piece("ball", low - F * 2, (8, 8, 8), P)
        k.limb("pouch", "upperarm" + side, "lowerarm" + side, 0.35, 7, 6, 1.2, R * (out * 6), KC)
        k.piece("plate", calf + F * 7 + Up * 1, (5, 11, 12), P)
        k.limb("slab", "thigh" + side, "calf" + side, 0.93, 2.4, 15.5, 15.5, Vector(), BK, bevel=0.3)   # knee-pad strap
        k.limb("pouch", "thigh" + side, "calf" + side, 0.5, 14, 11, 4, R * (out * 8), KC)
        k.piece("box", foot + F * 5 - Up * 3, (12, 28, 13), LE, x_axis=R)
        k.piece("box", foot + F * 5 - Up * 9.2, (13, 29.5, 2.6), BK, x_axis=R)                    # sole
        k.piece("slab", foot + F * 12.5 - Up * 0.5, (0.5, 3.0, 7), BK, x_axis=F)                   # laces
        if side == "_l":
            # v0.47 detail: a wrist computer with a lit screen on the left forearm.
            wrist = low.lerp(hand, 0.55)
            k.piece("box", wrist + Up * 4.2, (9, 6, 1.8), P, x_axis=(hand - low).normalized(), z_hint=Up)
            k.piece("slab", wrist + Up * 5.2, (6.5, 4.2, 0.3), C, x_axis=(hand - low).normalized(), z_hint=Up)
        # Shoulder pads with a unit patch.
        sh = k.B("upperarm" + side)
        k.piece("plate", sh + R * (out * 4) + Up * 4, (5, 14, 12), KC, x_axis=R * out, z_hint=Up)
        k.piece("slab", sh + R * (out * 6.8) + Up * 3, (0.5, 5, 5), RD if side == "_r" else BK, x_axis=R * out, z_hint=Up)
        if side == "_r":
            k.limb("box", "thigh" + side, "calf" + side, 0.3, 18, 9, 5, R * 11, P)
        if side == "_l" and role == "medic":
            k.limb("box", "upperarm" + side, "lowerarm" + side, 0.4, 7, 13, 13.5, Vector(), WH)


EN, AR, FR, CH, GR, HZ, GA = range(7)
HELM = 7        # the TRELLIS helmet's own textured slot
CHEST = 8       # the TRELLIS chest plate's (v0.47)
TRELLIS = "C:/Users/Public/dvtest/trellis"


def frame_model(k, model):
    F, R, Up = k.fwd, k.right, k.up
    head, chest, belly, pelvis = k.B("head"), k.B("spine_05"), k.B("spine_03"), k.B("pelvis")
    top = head + Up * 6
    if model in ("trooper", "breacher") and k.glb(TRELLIS + "/helmet_robot.glb", HELM, top + Up * 0.5 - F * 0.5, (25, 22, 27)):
        model = model + "_t"     # v0.46: the TRELLIS graphite helmet with its red visor; no modelled face over it
    else:
        k.piece("helm", top + Up * 0.5 - F * 0.5, (21, 18, 23), AR, subsurf=2)
        k.piece("visor", top + F * 8 - Up * 1, (4, 15, 9), FR)
    k.piece("slab", top + Up * 11.5 - F * 1, (14, 2, 2), HZ)
    for s in (-1, 1) if not model.endswith("_t") else ():
        k.piece("cyl", top + R * (9.6 * s) - Up * 1, (6, 6, 3), FR, x_axis=F, z_hint=R * s)     # audio pickups
        k.piece("slab", top + R * (8.5 * s) + Up * 4 + F * 3, (8, 0.8, 1.2), HZ)
    if model == "hunter":
        k.piece("ball", top + F * 10.5, (4, 6, 6), GR)
        k.piece("cyl", top + F * 10.0, (8, 8, 1.4), CH, x_axis=R, z_hint=F)                         # lens ring
        for s in (-1, 1):
            k.piece("ball", top + F * 10 + R * (5.5 * s) - Up * 3, (2, 2.4, 2.4), GA)
    elif model == "breacher":
        k.piece("slab", top + F * 10.2 + Up * 1.5, (1, 12, 1.4), GR)
        k.piece("slab", top + F * 10.2 - Up * 2, (1, 9, 1.4), GR)
        for i in range(-2, 3):
            k.piece("slab", top + F * 11.4 + R * (3 * i), (0.8, 0.6, 9), CH)
    elif model == "sentinel":
        for i in range(3):
            a = i * 2 * math.pi / 3
            k.piece("ball", top + F * 10 + R * (math.sin(a) * 3.5) + Up * (math.cos(a) * 3.5), (2.5, 3, 3), GR)
        k.rod(top + Up * 9 - F * 6, top + Up * 30 - F * 9, 0.9, FR)
        k.piece("ball", top + Up * 31 - F * 9, (2.5, 2.5, 2.5), GA)
    else:
        k.piece("visor", top + F * 9 + Up * 0.5, (2, 14, 2.6), GR)
    for s in (-1, 1):
        k.rod(head + R * (5 * s) - Up * 5 - F * 2, chest + R * (7 * s) + Up * 5 - F * 3, 1.4, CH)
        k.rod(head + R * (3 * s) - Up * 6 - F * 4, chest + R * (4 * s) + Up * 2 - F * 8, 0.9, FR)     # cables
    core = chest.lerp(belly, 0.4)
    if not (model == "sentinel" and k.glb(TRELLIS + "/alt/chest_robot_s2.glb", CHEST, core + Up * 3, (30, 44, 44))):
        k.piece("torso", core + Up * 2, (27, 38, 38), AR, subsurf=2)
    k.piece("cyl", core + F * 13.4 + Up * 2, (6, 6, 1.6), GR, x_axis=R, z_hint=F)
    k.piece("cyl", core + F * 13.0 + Up * 2, (9, 9, 1.2), FR, x_axis=R, z_hint=F)
    for i in range(-2, 3):
        k.piece("slab", core + F * 14.4 + Up * (2 + 1.2 * i), (0.6, 7, 0.45), FR)
    for s in (-1, 1):
        k.piece("slab", chest + Up * 10 + R * (11 * s), (9, 6, 1.2), HZ)
        k.piece("box", core + R * (17 * s) + Up * 2, (16, 3, 20), FR)                               # side plates
    for i in range(3):
        k.piece("box", belly + F * 7 - Up * (6 + i * 5), (10, 20 - i * 2, 3), FR)
    k.piece("box", belly + Up * 14 - F * 20, (11, 22, 26), FR)
    for i in range(4):
        k.piece("slab", belly + Up * (6 + 5 * i) - F * 25.6, (0.5, 18, 1.2), CH)                   # cooling fins
    for s in (-1, 1):
        base = belly + Up * 20 - F * 26 + R * (6 * s)
        k.rod(base, base + Up * 18, 4, FR)
        k.piece("cyl", base + Up * 18.5, (3, 3, 0.8), GR)
    k.piece("box", pelvis + Up * 3, (18, 28, 8), FR)
    k.piece("dome", pelvis + F * 9 - Up * 2, (12, 16, 5), AR, x_axis=Up, z_hint=F)
    for side in ("_l", "_r"):
        out = 1.0 if side == "_r" else -1.0
        sh, el, wr, hip, kn, an = (k.B(n + side) for n in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot"))
        k.piece("dome", sh + Up * 4 + R * (out * 2), (15, 14, 9), AR)
        k.piece("slab", sh + Up * 8.5 + R * (out * 2), (10, 1.6, 0.8), HZ)
        k.limb("limb", "upperarm" + side, "lowerarm" + side, 0.5, 22, 9, 9, Vector(), FR)
        k.rod(sh.lerp(el, 0.2) + F * 5, sh.lerp(el, 0.95) + F * 4, 1.6, CH)
        k.rod(sh.lerp(el, 0.25) + F * 5, sh.lerp(el, 0.6) + F * 5, 2.6, FR)                        # ram sleeve
        k.piece("ball", el, (7.5, 7.5, 7.5), FR)
        k.limb("limb", "lowerarm" + side, "hand" + side, 0.45, 22, 10, 9, Vector(), AR)
        k.piece("ball", wr + (wr - el).normalized() * 4, (8, 7, 9), FR)
        k.limb("limb", "thigh" + side, "calf" + side, 0.45, 28, 15, 15, F * 1.5, AR)
        k.rod(hip.lerp(kn, 0.15) + R * (out * 8), hip.lerp(kn, 0.9) + R * (out * 7), 2, CH)
        k.rod(hip.lerp(kn, 0.2) + R * (out * 8), hip.lerp(kn, 0.55) + R * (out * 8), 3.2, FR)
        k.piece("ball", kn, (9, 9, 9), FR)
        k.piece("dome", kn + F * 5, (10, 10, 6), AR, x_axis=Up, z_hint=F)
        k.limb("limb", "calf" + side, "foot" + side, 0.45, 30, 12, 12, F * 1.5, AR)
        k.piece("box", an + F * 6 - Up * 4, (11, 26, 8), FR, x_axis=R)
        k.piece("box", an + F * 15 - Up * 6.5, (12, 6, 3), CH, x_axis=R)                              # toe cap
        if model == "breacher" and out < 0:
            k.limb("plate", "lowerarm" + side, "hand" + side, 0.5, 48, 34, 4, R * -7, AR)
            k.limb("slab", "lowerarm" + side, "hand" + side, 0.5, 36, 2, 5, R * -9 + Up * 12, HZ)


# --------------------------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------------------------

def export(k, name):
    """Evaluated (modifiers applied) triangles per slot: positions, normals and box-projected UVs in cm, written as
    float32 / int32 blocks, with the triangle winding reversed for UE."""
    dg = bpy.context.evaluated_depsgraph_get()
    slots = {}
    for ob, slot in k.parts:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        mw = ev.matrix_world
        nmat = mw.to_3x3().inverted().transposed()
        corner_n = me.corner_normals if hasattr(me, "corner_normals") else None
        buf = slots.setdefault(slot, {"p": [], "n": [], "uv": [], "t": []})
        uvl = me.uv_layers.active.data if (ob.get("uvmode") == "mesh" and me.uv_layers.active) else None
        for tri in me.loop_triangles:
            base = len(buf["p"]) // 3
            corners = list(zip(tri.vertices, tri.loops))
            corners = [corners[0], corners[2], corners[1]]       # reverse winding for UE
            for vi, li in corners:
                p = mw @ me.vertices[vi].co
                n = (nmat @ (corner_n[li].vector if corner_n is not None else me.loops[li].normal)).normalized()
                ax = max(range(3), key=lambda a: abs(n[a]))
                u, v = ((p.y, p.z), (p.x, p.z), (p.x, p.y))[ax]
                if uvl is not None:
                    u, v = uvl[li].uv[0], 1.0 - uvl[li].uv[1]       # UE's V runs down the texture
                buf["p"] += [p.x, p.y, p.z]
                buf["n"] += [n.x, n.y, n.z]
                buf["uv"] += [u, v]
            buf["t"] += [base, base + 1, base + 2]
        ev.to_mesh_clear()
    header = {"slots": {}, "textures": {str(k2): v2 for k2, v2 in k.textures.items()}}
    with open(os.path.join(OUT, name + ".bin"), "wb") as f:
        for slot, b in sorted(slots.items()):
            entry = {}
            for key, fmt in (("p", "f"), ("n", "f"), ("uv", "f"), ("t", "i")):
                entry[key] = [f.tell(), len(b[key])]
                f.write(struct.pack("<%d%s" % (len(b[key]), fmt), *b[key]))
            header["slots"][str(slot)] = entry
    json.dump(header, open(os.path.join(OUT, name + ".json"), "w"))
    print("CASTB %s slots %d tris %d" % (name, len(slots), sum(len(b["t"]) // 3 for b in slots.values())))


def build(name, dress, variant):
    bpy.ops.wm.read_homefile(use_empty=True)
    k = Kit()
    dress(k, variant)
    export(k, name)


CHARACTERS = [("SKM_DV_Marine_" + r.capitalize(), marine, r) for r in ("rifleman", "medic", "radio", "gunner")] + \
             [("SKM_DV_Frame_" + m.capitalize(), frame_model, m) for m in ("trooper", "hunter", "breacher", "sentinel")]

os.makedirs(OUT, exist_ok=True)
for name, dress, variant in CHARACTERS:
    if ONLY and name not in ONLY:
        continue
    build(name, dress, variant)
print("CASTB OK")
