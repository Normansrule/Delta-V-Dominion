"""Generates the tiling PBR surface library (Art/Surfaces/*.png) that every world's materials are built from.

Runs with ordinary Python 3 + numpy + pillow, outside Unreal:
  python Scripts/make_surface_textures.py
build_planet_map.py imports the PNGs into /Game/Environment/Surfaces.

Each surface is a height field built from tileable noise and Worley cells, then turned into two textures:
  T_<name>_M  packed masks, linear: R = albedo variation (0.5 = the biome's base colour), G = ambient occlusion,
              B = roughness, A = height
  T_<name>_N  a DirectX (green-down) tangent-space normal map derived from the height
Colour comes from the material (each biome tints the same surfaces its own way), so one library serves every world.
Everything wraps at the edges: noise lattices and Worley cells are evaluated modulo their period.
"""

import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "Surfaces")


# --------------------------------------------------------------------------------------------
# Tileable noise
# --------------------------------------------------------------------------------------------

def grid(n):
    v = (np.arange(n) + 0.5) / n
    return np.meshgrid(v, v)          # x across, y down, both in [0, 1)


def hash2(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 144269504) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def value(x, y, period, seed):
    """Smooth value noise with `period` cells across the tile (an int, or (across, down) for streaks), wrapping."""
    if isinstance(period, tuple):
        period_x, period_y = period
    else:
        period_x = period_y = period
    px, py = x * period_x, y * period_y
    ix, iy = np.floor(px).astype(np.int64), np.floor(py).astype(np.int64)
    fx, fy = px - ix, py - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def h(dx, dy):
        return hash2((ix + dx) % period_x, (iy + dy) % period_y, seed)
    a = h(0, 0) + (h(1, 0) - h(0, 0)) * ux
    b = h(0, 1) + (h(1, 1) - h(0, 1)) * ux
    return a + (b - a) * uy


def fbm(x, y, period, octaves, seed, gain=0.5):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        p = (period[0] * 2 ** o, period[1] * 2 ** o) if isinstance(period, tuple) else period * 2 ** o
        total = total + amp * value(x, y, p, seed + o * 17)
        norm += amp
        amp *= gain
    return total / norm


def ridged(x, y, period, octaves, seed):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        p = (period[0] * 2 ** o, period[1] * 2 ** o) if isinstance(period, tuple) else period * 2 ** o
        n = 1.0 - np.abs(value(x, y, p, seed + o * 31) * 2 - 1)
        total = total + amp * n * n
        norm += amp
        amp *= 0.5
    return total / norm


def worley(x, y, period, seed, jitter=0.9):
    """F1, F2 (in cell units) and the id of the nearest cell, wrapping."""
    px, py = x * period, y * period
    ix, iy = np.floor(px).astype(np.int64), np.floor(py).astype(np.int64)
    f1 = np.full(x.shape, 9.0)
    f2 = np.full(x.shape, 9.0)
    cid = np.zeros(x.shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = (ix + dx) % period, (iy + dy) % period
            ox = hash2(cx, cy, seed) * jitter + (1 - jitter) * 0.5
            oy = hash2(cx, cy, seed + 7) * jitter + (1 - jitter) * 0.5
            d = np.sqrt((ix + dx + ox - px) ** 2 + (iy + dy + oy - py) ** 2)
            nearer = d < f1
            f2 = np.where(nearer, f1, np.minimum(f2, d))
            cid = np.where(nearer, hash2(cx, cy, seed + 13), cid)
            f1 = np.where(nearer, d, f1)
    return f1, f2, cid


def warp(x, y, period, amount, seed):
    wx = (fbm(x, y, period, 3, seed) - 0.5) * amount
    wy = (fbm(x, y, period, 3, seed + 5) - 0.5) * amount
    return (x + wx) % 1.0, (y + wy) % 1.0


def norm01(a):
    lo, hi = np.percentile(a, 0.5), np.percentile(a, 99.5)
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1)


# --------------------------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------------------------

def normal_from_height(h, strength):
    """DirectX tangent normals from a wrapping height field (strength = height units per texel, roughly)."""
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(h)       # rows run down the image, and DirectX green points down
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l, ny / l, nz / l], axis=-1)


def cavity_ao(h, radius):
    """Occlusion from how far each texel sits below its blurred neighbourhood."""
    blur = h.copy()
    for _ in range(3):
        acc = np.zeros_like(blur)
        for s in range(-radius, radius + 1, max(1, radius // 3)):
            acc += np.roll(blur, s, axis=0) + np.roll(blur, s, axis=1)
        blur = acc / (2 * len(range(-radius, radius + 1, max(1, radius // 3))))
    return np.clip(1.0 - np.maximum(blur - h, 0) * 4.0, 0, 1)


def save(name, albedo, ao, rough, height, strength):
    os.makedirs(OUT, exist_ok=True)
    m = np.stack([albedo, ao, rough, height], axis=-1)
    Image.fromarray((np.clip(m, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "T_%s_M.png" % name))
    n = normal_from_height(height, strength)
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(OUT, "T_%s_N.png" % name))
    print("surface %-9s %dpx  albedo %.2f-%.2f  rough %.2f" % (name, albedo.shape[0], albedo.min(), albedo.max(), rough.mean()))


# --------------------------------------------------------------------------------------------
# Surfaces
# --------------------------------------------------------------------------------------------

def ground(n=2048):
    """Packed soil with pebbles half-buried in it, grit and the odd crack: the base of every rocky world (3 m tile)."""
    x, y = grid(n)
    soil = fbm(x, y, 8, 6, 1)
    wx, wy = warp(x, y, 6, 0.04, 3)
    f1, f2, cid = worley(wx, wy, 22, 11)
    # Pebbles: rounded domes inside each cell, sizes varying per cell; about half the cells hold one, and a few big
    # stones from a coarser layer sit among them.
    r = 0.18 + 0.32 * cid ** 2
    dome = np.sqrt(np.clip(1 - (f1 / r) ** 2, 0, 1)) * (cid > 0.5)
    b1, _, bid = worley(*warp(x, y, 5, 0.05, 13), 7, 19)
    big = np.sqrt(np.clip(1 - (b1 / (0.2 + 0.2 * bid)) ** 2, 0, 1)) * (bid > 0.7)
    dome = np.maximum(dome, big * 1.4)
    g1, _, gid = worley(x, y, 120, 17)
    grit = np.sqrt(np.clip(1 - (g1 / (0.25 + 0.2 * gid)) ** 2, 0, 1)) * (gid > 0.45)
    k1, k2, _ = worley(*warp(x, y, 4, 0.08, 23), 6, 29)
    cracks = np.clip(1 - (k2 - k1) * 14, 0, 1)
    fine = fbm(x, y, 256, 2, 41)
    h = soil * 0.35 + dome * (0.45 + 0.3 * cid) + grit * 0.12 + fine * 0.05 - cracks * 0.18
    h = norm01(h)
    stones = np.maximum(dome, grit * 0.6)
    albedo = 0.5 + (soil - 0.5) * 0.35 + (cid - 0.5) * 0.35 * (dome > 0.05) + (fine - 0.5) * 0.12 - cracks * 0.12
    rough = 0.92 - stones * 0.18 + (fine - 0.5) * 0.06
    ao = cavity_ao(h, 6) * (1 - cracks * 0.35)
    save("Ground", np.clip(albedo, 0, 1), ao, rough, h, 18.0)


def rock(n=2048):
    """Layered, fractured stone for cliffs and boulders (6 m tile): strata bands, blocky fractures, mineral grain."""
    x, y = grid(n)
    wx, wy = warp(x, y, 3, 0.12, 51)
    strata_phase = wy * 14 + (fbm(x, y, 4, 4, 53) - 0.5) * 2.5
    strata = 0.5 + 0.5 * np.sin(strata_phase * 2 * np.pi)
    f1, f2, cid = worley(wx, wy, 5, 57, jitter=1.0)
    e1, e2, _ = worley(*warp(x, y, 8, 0.05, 59), 13, 58, jitter=1.0)
    edges = np.clip((f2 - f1) * 5, 0, 1) * (0.55 + 0.45 * np.clip((e2 - e1) * 6, 0, 1))   # 0 on a fracture line
    blocks = edges ** 0.45
    grain = fbm(x, y, 64, 4, 61)
    pits = np.clip(1 - worley(x, y, 90, 67)[0] * 3.5, 0, 1) ** 2
    ridges = ridged(x, y, 6, 5, 71)
    h = blocks * 0.32 + strata * 0.2 + ridges * 0.32 + grain * 0.14 - pits * 0.1 + cid * 0.12 * blocks
    h = norm01(h)
    albedo = 0.5 + (strata - 0.5) * 0.28 + (grain - 0.5) * 0.3 + (cid - 0.5) * 0.25 - (1 - edges) * 0.2
    rough = 0.86 + (grain - 0.5) * 0.12 - pits * 0.1
    ao = cavity_ao(h, 8) * (0.6 + 0.4 * edges)
    save("Rock", np.clip(albedo, 0, 1), ao, rough, h, 26.0)


def sand(n=1024):
    """Wind ripples over dunes (2 m tile), for the deserts and beaches."""
    x, y = grid(n)
    wx, wy = warp(x, y, 3, 0.09, 81)
    ripple = np.sin((wy * 22 + fbm(x, y, 4, 3, 83) * 3.0) * 2 * np.pi)
    ripple = 0.5 + 0.5 * np.sign(ripple) * np.abs(ripple) ** 0.6      # sharp crests, soft troughs
    grains = fbm(x, y, 256, 2, 85)
    h = norm01(ripple * 0.7 + fbm(x, y, 6, 4, 87) * 0.4 + grains * 0.08)
    albedo = 0.5 + (ripple - 0.5) * 0.06 + (grains - 0.5) * 0.25 + (fbm(x, y, 5, 4, 89) - 0.5) * 0.2
    save("Sand", np.clip(albedo, 0, 1), cavity_ao(h, 4) * 0.2 + 0.8, 0.95 - grains * 0.05, h, 5.5)


def moss(n=1024):
    """Grassy, mossy earth for the green worlds (2 m tile): clumps, fibres and bare patches."""
    x, y = grid(n)
    clumps = fbm(x, y, 10, 5, 91)
    f1, _, cid = worley(x, y, 40, 93)
    tufts = np.clip(1 - f1 * 1.6, 0, 1) ** 1.5
    fibres = np.abs(np.sin((x * 300 + fbm(x, y, 16, 3, 95) * 40) * np.pi)) * fbm(x, y, 128, 2, 97)
    bare = np.clip((0.42 - clumps) * 6, 0, 1)
    h = norm01(clumps * 0.4 + tufts * 0.4 * (1 - bare) + fibres * 0.15)
    albedo = 0.5 + (clumps - 0.5) * 0.4 + (cid - 0.5) * 0.25 * tufts - bare * 0.15 + fibres * 0.06
    save("Moss", np.clip(albedo, 0, 1), cavity_ao(h, 5), 0.9 + bare * 0.05, h, 12.0)


def metal(n=1024):
    """Military hull plating (2 m tile): panels of mixed sizes, seams, rivet lines, scratches, streaked grime."""
    x, y = grid(n)
    h = np.full(x.shape, 0.6)
    seam = np.ones(x.shape)
    # Panel layout: a coarse grid, some cells split again, every cell its own slight height.
    rng = np.random.default_rng(5)
    cells = 4
    for cy in range(cells):
        for cx in range(cells):
            x0, y0 = cx / cells, cy / cells
            splits = [(x0, y0, 1 / cells, 1 / cells)]
            if rng.random() < 0.55:
                if rng.random() < 0.5:
                    splits = [(x0, y0, 0.5 / cells, 1 / cells), (x0 + 0.5 / cells, y0, 0.5 / cells, 1 / cells)]
                else:
                    splits = [(x0, y0, 1 / cells, 0.5 / cells), (x0, y0 + 0.5 / cells, 1 / cells, 0.5 / cells)]
            for (px, py, pw, ph) in splits:
                inside = (x >= px) & (x < px + pw) & (y >= py) & (y < py + ph)
                h = np.where(inside, 0.55 + rng.random() * 0.1, h)
                d = np.minimum(np.minimum(x - px, px + pw - x), np.minimum(y - py, py + ph - y))
                seam = np.where(inside, np.minimum(seam, np.clip(d * n / 3.0, 0, 1)), seam)
                # Rivets a little in from each edge.
                ri = (np.abs(d * n - 10) < 4) & inside
                along = np.where(np.minimum(x - px, px + pw - x) < np.minimum(y - py, py + ph - y), y, x)
                rivet = ri & (np.abs(((along * n) % 32) - 16) < 4)
                h = np.where(rivet, h + 0.12, h)
    bevel = seam ** 0.5
    h = h * bevel
    scratches = np.clip(1 - np.abs(np.sin((x * 0.8 + y * 0.3) * 900 + fbm(x, y, 8, 3, 101) * 30)) * 30, 0, 1) * (fbm(x, y, 12, 3, 103) > 0.62)
    grime = fbm(x, y, 6, 5, 107) * 0.6 + fbm(x, y, (24, 3), 3, 109) * 0.4   # streaks run downward
    wear = (1 - seam) * 0.5 + scratches
    h = h - scratches * 0.02 + fbm(x, y, 128, 2, 111) * 0.015
    albedo = 0.52 + (grime - 0.5) * 0.35 - (1 - bevel) * 0.25 + scratches * 0.25
    rough = 0.42 + grime * 0.35 - scratches * 0.2 + (1 - seam) * 0.2
    ao = np.clip(0.55 + 0.45 * bevel, 0, 1)
    save("Metal", np.clip(albedo, 0, 1), ao, np.clip(rough, 0, 1), np.clip(h, 0, 1), 40.0)
    return wear


def concrete(n=1024):
    """Cast concrete (3 m tile): form-board lines, air pores, hairline cracks, water stains."""
    x, y = grid(n)
    base = fbm(x, y, 8, 6, 121)
    p1, _, pid = worley(x, y, 150, 123)
    pores = np.clip(1 - p1 / (0.1 + 0.08 * pid), 0, 1) * (pid > 0.82)   # sparse, small air holes
    c1, c2, _ = worley(*warp(x, y, 4, 0.1, 125), 5, 127)
    cracks = np.clip(1 - (c2 - c1) * 40, 0, 1) * (fbm(x, y, 6, 3, 129) > 0.55)
    boards = (((y * 4) % 1.0) < 0.004).astype(float)       # a form-board joint every 75 cm
    stains = fbm(x, y, (10, 3), 5, 131)
    h = norm01(base * 0.3 - pores * 0.5 - cracks * 0.4 - boards * 0.3 + fbm(x, y, 200, 2, 133) * 0.1)
    albedo = 0.5 + (base - 0.5) * 0.25 + (stains - 0.5) * 0.4 - pores * 0.08 - cracks * 0.15
    rough = 0.9 - (stains - 0.5) * 0.1
    save("Concrete", np.clip(albedo, 0, 1), cavity_ao(h, 4) * 0.6 + 0.4, rough, h, 6.0)   # cast concrete is fairly flat up close


def snow(n=1024):
    """Wind-packed snow (4 m tile): soft sastrugi ridges and sparkle-roughness variation."""
    x, y = grid(n)
    wx, wy = warp(x, y, 3, 0.15, 141)
    sastrugi = ridged(wx, wy, (6, 2), 5, 143)
    soft = fbm(x, y, 12, 4, 145)
    h = norm01(sastrugi * 0.6 + soft * 0.4)
    sparkle = fbm(x, y, 400, 1, 147)
    albedo = 0.5 + (soft - 0.5) * 0.18 + (h - 0.5) * 0.14
    save("Snow", np.clip(albedo, 0, 1), cavity_ao(h, 5) * 0.5 + 0.5, 0.55 + sparkle * 0.3, h, 16.0)


# --------------------------------------------------------------------------------------------
# Gear (v0.41): what soldiers and robots are made of
# --------------------------------------------------------------------------------------------

def fabric(n=1024):
    """Ripstop nylon (one tile = 20 cm on a character): a plain weave, the ripstop grid every few millimetres, stitched
    seams, and wear. Uniforms, plate-carrier covers, pouches and packs."""
    x, y = grid(n)
    weave_x = np.abs(np.sin(x * 2 * np.pi * 160)) ** 0.6
    weave_y = np.abs(np.sin(y * 2 * np.pi * 160)) ** 0.6
    over = (np.floor(x * 160 * 2) + np.floor(y * 160 * 2)) % 2
    weave = np.where(over > 0, weave_x, weave_y)
    rip = np.maximum(np.abs(((x * 16) % 1.0) - 0.5) < 0.012, np.abs(((y * 16) % 1.0) - 0.5) < 0.012).astype(float)
    seam = (np.abs(((y * 2) % 1.0) - 0.5) < 0.01).astype(float)
    stitches = seam * (((x * 120) % 1.0) < 0.55)
    wrinkle = fbm(x, y, 4, 4, 151)
    wear = np.clip((fbm(x, y, 8, 4, 153) - 0.62) * 4, 0, 1)
    h = norm01(weave * 0.3 + rip * 0.08 + wrinkle * 0.7 - seam * 0.3 + stitches * 0.15)
    albedo = 0.5 + (weave - 0.5) * 0.08 + (wrinkle - 0.5) * 0.15 + wear * 0.12 - seam * 0.1
    save("Fabric", np.clip(albedo, 0, 1), cavity_ao(h, 3) * 0.4 + 0.6, 0.86 - wear * 0.1, h, 9.0)


def camo(n=1024):
    """A four-colour disruptive pattern as masks: R, G and B are three layers of blots at different sizes (the material
    paints each its own shade of the unit's colour), A is fine speckle. No normal map: camouflage is printed on."""
    x, y = grid(n)
    layers = []
    for i, (period, cut, seed) in enumerate(((4, 0.55, 161), (7, 0.6, 163), (12, 0.62, 165))):
        wx, wy = warp(x, y, period, 0.25, seed + 1)
        f = fbm(wx, wy, period, 4, seed)
        layers.append(np.clip((f - cut) * 14, 0, 1))
    speck = np.clip((fbm(x, y, 64, 2, 167) - 0.6) * 8, 0, 1)
    m = np.stack(layers + [speck], axis=-1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((m * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "T_Camo_M.png"))
    print("surface Camo      %dpx" % n)


def worn(n=1024):
    """Painted metal that has seen a war (one tile = 40 cm): paint chipped back to bright metal at the edges of wear
    patches, fine scratches, a faint orange peel. R albedo variation, B roughness, A height, and G here is the
    metal mask (1 = bare metal showing through the paint)."""
    x, y = grid(n)
    patches = fbm(*warp(x, y, 6, 0.08, 171), 6, 5, 173)
    chips = np.clip((patches - 0.66) * 18, 0, 1)
    scratches = np.clip(1 - np.abs(np.sin((x * 0.7 + y * 0.25) * 700 + fbm(x, y, 6, 3, 175) * 25)) * 40, 0, 1) * (fbm(x, y, 10, 3, 177) > 0.6)
    peel = fbm(x, y, 128, 2, 179)
    bare = np.clip(chips + scratches * 0.8, 0, 1)
    h = norm01(peel * 0.15 - chips * 0.5 - scratches * 0.2 + patches * 0.1)
    albedo = 0.5 + (peel - 0.5) * 0.06 + (patches - 0.5) * 0.12
    rough = 0.55 + (peel - 0.5) * 0.1 - bare * 0.25
    save("Worn", np.clip(albedo, 0, 1), bare, np.clip(rough, 0, 1), h, 12.0)


if __name__ == "__main__":
    ground()
    rock()
    sand()
    moss()
    metal()
    concrete()
    snow()
    fabric()
    camo()
    worn()
