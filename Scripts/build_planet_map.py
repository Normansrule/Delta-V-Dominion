"""Builds the playable planets: one map per biome, each a Hearthbound strongpoint to assault.

  mars     /Game/Maps/Outpost   Red Tide       Tharsis Ridge at dusk (rust dunes, mesas)
  europa   /Game/Maps/Europa    Glass Ocean    Jupiter's ice moon: blue ice cliffs, black sky, Jupiter overhead
  io       /Game/Maps/Io        Forgefall      Volcanic moon: black basalt, sulphur haze, rivers of lava
  proxima  /Game/Maps/Proxima   Cold Wake      Proxima b colony: red-dwarf light over forested hills
  ceres    /Game/Maps/Ceres     Ghost Signal   Night mining town on Ceres, drowned in neon
  breakwater /Game/Maps/Breakwater Breakwater  Port Halden on Gaia at dawn: a harbour strait, docks, transports, a missile boat
  gaia     /Game/Maps/Gaia      Gaia Falls     Earth: green hills outside the capital, skyline on the horizon
  barnard  /Game/Maps/Barnard   Iron Hive      Barnard's Star b: a frozen mining world under a dim red sun, the drone assembly yards
  eridani  /Game/Maps/Eridani   Dust Choir     A mined-out rock in the Epsilon Eridani debris ring, the ring arching overhead
  trappist /Game/Maps/Trappist  The Architect  TRAPPIST-1e's twilight band: Morrow Station, sister worlds hanging in the sky
  kepler   /Game/Maps/Kepler    Ark Fall       Kepler-452b: tall grass, giant trees and the broken hull of the colony ark
  glacier  /Game/Maps/Glacier   White Silence  Kapteyn b: a glacier world, blue ice spires, blizzards that blind everyone
  crystal  /Game/Maps/Crystal   Prism Fall     Gliese 667 Cc: fields of glowing crystal growing out of violet rock
  jungle   /Game/Maps/Jungle    Emerald Wake   Wolf 1061 c: a steaming jungle, giant trees, vines, a drowned temple city
  ocean    /Game/Maps/Ocean     Tidefall       Teegarden b: an ocean world, a chain of islands, piers, a wrecked tanker offshore

Everything is generated: Nanite terrain and rocks (GeometryScript), PBR materials, a fortified compound
kit-bashed from engine meshes, the Accord landing zone with vehicles, the Kestrel overhead, biome extras,
and cinematic lighting/post. Run headless (script path without spaces):
  UnrealEditor-Cmd.exe DeltaVDominion.uproject -ExecutePythonScript="<path>/build_planet_map.py -biome=all -quit" -nullrhi -unattended
-biome=<name> builds one planet; -rebuild regenerates meshes and materials.

Units are cm. +X points from the player's start (west) toward the compound (east).
"""

import math
import random
import sys

import unreal

REBUILD = "-rebuild" in sys.argv
SHARED = "/Game/Environment/Outpost"     # shared structure materials (also used by the C++ vehicle kit)

# Per-planet look and layout. Colours are linear RGB.
BIOMES = {
    "mars": dict(map="/Game/Maps/Outpost", env="/Game/Environment/Outpost", seed=0, dunes=90.0, rim=900.0, mesa=2600.0,
                 sand_a=(0.26, 0.155, 0.09), sand_b=(0.085, 0.06, 0.045), slope_rock=(0.05, 0.042, 0.036),
                 rock_dark=(0.022, 0.02, 0.018), rock_light=(0.12, 0.095, 0.075),
                 sun=(-21, 38), sun_color=(255, 196, 150), sun_lux=9.0, atmosphere=True, mie=0.008, sky_light=1.2,
                 fog=0.012, fog_color=(0.35, 0.22, 0.16), clouds=True, saturation=1.08, contrast=1.15, exposure=-0.2,
                 extras=[]),
    "europa": dict(map="/Game/Maps/Europa", env="/Game/Environment/Planets/Europa", seed=21, dunes=60.0, rim=1400.0, mesa=3600.0,
                   sand_a=(0.62, 0.7, 0.78), sand_b=(0.34, 0.42, 0.52), slope_rock=(0.16, 0.24, 0.32),
                   rock_dark=(0.1, 0.15, 0.2), rock_light=(0.55, 0.66, 0.78),
                   sun=(-12, 150), sun_color=(230, 238, 255), sun_lux=6.0, atmosphere=False, mie=0.0, sky_light=0.8,
                   fog=0.004, fog_color=(0.25, 0.35, 0.5), clouds=False, saturation=0.95, contrast=1.2, exposure=0.2,
                   extras=["gas_giant"]),
    "io": dict(map="/Game/Maps/Io", env="/Game/Environment/Planets/Io", seed=31, dunes=110.0, rim=1000.0, mesa=2200.0,
               sand_a=(0.42, 0.36, 0.07), sand_b=(0.06, 0.055, 0.05), slope_rock=(0.025, 0.022, 0.02),
               rock_dark=(0.018, 0.016, 0.015), rock_light=(0.09, 0.075, 0.05),
               sun=(-30, 60), sun_color=(255, 232, 196), sun_lux=7.0, atmosphere=True, mie=0.03, sky_light=1.0,
               fog=0.03, fog_color=(0.55, 0.32, 0.1), clouds=False, saturation=1.15, contrast=1.2, exposure=0.0,
               extras=["lava", "gas_giant"]),
    "proxima": dict(map="/Game/Maps/Proxima", env="/Game/Environment/Planets/Proxima", seed=41, dunes=160.0, rim=800.0, mesa=2000.0,
                    sand_a=(0.11, 0.17, 0.05), sand_b=(0.06, 0.09, 0.035), slope_rock=(0.09, 0.08, 0.07),
                    rock_dark=(0.045, 0.045, 0.04), rock_light=(0.2, 0.19, 0.17),
                    sun=(-32, 20), sun_color=(255, 135, 85), sun_lux=7.5, atmosphere=True, mie=0.02, sky_light=1.1,
                    fog=0.02, fog_color=(0.35, 0.2, 0.18), clouds=True, saturation=1.05, contrast=1.1, exposure=0.0,
                    extras=["trees"]),
    "ceres": dict(map="/Game/Maps/Ceres", env="/Game/Environment/Planets/Ceres", seed=51, dunes=70.0, rim=1200.0, mesa=3000.0,
                  sand_a=(0.16, 0.16, 0.17), sand_b=(0.06, 0.06, 0.065), slope_rock=(0.03, 0.03, 0.035),
                  rock_dark=(0.02, 0.02, 0.022), rock_light=(0.12, 0.12, 0.13),
                  sun=(-8, 200), sun_color=(170, 185, 255), sun_lux=1.2, atmosphere=False, mie=0.0, sky_light=0.4,
                  fog=0.004, fog_color=(0.05, 0.07, 0.15), clouds=False, saturation=1.0, contrast=1.15, exposure=0.5,
                  extras=["neon"]),
    "gaia": dict(map="/Game/Maps/Gaia", env="/Game/Environment/Planets/Gaia", seed=61, dunes=80.0, rim=600.0, mesa=1800.0,
                 sand_a=(0.13, 0.17, 0.06), sand_b=(0.15, 0.115, 0.075), slope_rock=(0.12, 0.11, 0.1),
                 rock_dark=(0.05, 0.05, 0.048), rock_light=(0.22, 0.21, 0.2),
                 sun=(-40, 30), sun_color=(255, 245, 230), sun_lux=10.0, atmosphere=True, mie=0.004, sky_light=1.2,
                 fog=0.01, fog_color=(0.4, 0.45, 0.55), clouds=True, saturation=1.05, contrast=1.1, exposure=0.0,
                 extras=["city", "trees"]),
    "breakwater": dict(map="/Game/Maps/Breakwater", env="/Game/Environment/Planets/Breakwater", seed=71, dunes=60.0, rim=700.0, mesa=1600.0,
                       sand_a=(0.32, 0.29, 0.22), sand_b=(0.16, 0.15, 0.12), slope_rock=(0.13, 0.12, 0.11),
                       rock_dark=(0.06, 0.06, 0.06), rock_light=(0.24, 0.23, 0.21),
                       sun=(-9, 95), sun_color=(255, 196, 140), sun_lux=8.0, atmosphere=True, mie=0.012, sky_light=1.1,
                       fog=0.008, fog_color=(0.42, 0.44, 0.48), clouds=True, saturation=1.05, contrast=1.1, exposure=-0.6,
                       extras=["harbour", "city"]),
    # Rook's Rest: a Free Ports market town on the Tharsis rim at golden hour. No enemies; a hub between operations.
    "rooksrest": dict(map="/Game/Maps/RooksRest", env="/Game/Environment/Planets/RooksRest", seed=81, dunes=70.0, rim=1100.0, mesa=3000.0,
                      sand_a=(0.3, 0.17, 0.09), sand_b=(0.1, 0.065, 0.045), slope_rock=(0.06, 0.045, 0.036),
                      rock_dark=(0.025, 0.02, 0.018), rock_light=(0.14, 0.1, 0.075),
                      sun=(-8, 200), sun_color=(255, 170, 110), sun_lux=7.0, atmosphere=True, mie=0.012, sky_light=1.1,
                      fog=0.006, fog_color=(0.42, 0.24, 0.15), clouds=True, saturation=1.1, contrast=1.12, exposure=-0.1,
                      extras=["town"]),
    # Ironstride: Arcadia Planitia, an open plain under a dust-storm sky, big enough for a 30 m walker to stride a loop.
    "ironstride": dict(map="/Game/Maps/Ironstride", env="/Game/Environment/Planets/Ironstride", seed=91, dunes=60.0, rim=900.0, mesa=2400.0,
                       sand_a=(0.28, 0.15, 0.08), sand_b=(0.11, 0.07, 0.05), slope_rock=(0.06, 0.045, 0.035),
                       rock_dark=(0.025, 0.02, 0.018), rock_light=(0.13, 0.095, 0.07),
                       sun=(-34, 60), sun_color=(255, 205, 165), sun_lux=7.5, atmosphere=True, mie=0.03, sky_light=1.2,
                       fog=0.02, fog_color=(0.45, 0.27, 0.17), clouds=True, saturation=1.05, contrast=1.12, exposure=-0.2,
                       extras=["walker"]),
    # Brasshaven (Wolf 359 b): a brick-and-brass city in a smoky canyon, cut off from the Lattice for eighty years.
    "brasshaven": dict(map="/Game/Maps/Brasshaven", env="/Game/Environment/Planets/Brasshaven", seed=101, dunes=40.0, rim=2400.0, mesa=5200.0,
                       sand_a=(0.13, 0.085, 0.055), sand_b=(0.06, 0.042, 0.032), slope_rock=(0.2, 0.085, 0.045),
                       rock_dark=(0.06, 0.03, 0.02), rock_light=(0.24, 0.12, 0.07),
                       sun=(-14, 235), sun_color=(255, 178, 110), sun_lux=6.5, atmosphere=True, mie=0.045, sky_light=1.0,
                       fog=0.028, fog_color=(0.5, 0.31, 0.16), clouds=True, saturation=1.02, contrast=1.15, exposure=-0.15,
                       extras=["brass"]),
    # Hollyhock Vale (Tau Ceti f): rolling green terraces, round cottages and a festival square, raised by Nana Bramble.
    "hollyhock": dict(map="/Game/Maps/Hollyhock", env="/Game/Environment/Planets/Hollyhock", seed=111, dunes=150.0, rim=900.0, mesa=1700.0,
                      sand_a=(0.09, 0.2, 0.045), sand_b=(0.05, 0.11, 0.03), slope_rock=(0.2, 0.18, 0.13),
                      rock_dark=(0.08, 0.075, 0.07), rock_light=(0.3, 0.28, 0.24),
                      sun=(-46, 140), sun_color=(255, 244, 222), sun_lux=10.0, atmosphere=True, mie=0.006, sky_light=1.3,
                      fog=0.006, fog_color=(0.55, 0.62, 0.75), clouds=True, saturation=1.16, contrast=1.05, exposure=0.1,
                      extras=["vale", "trees"]),
    # Neon Verge: a broker district on a deck over a black lake, neon spires all round, a ringed planet overhead. Night.
    "neonverge": dict(map="/Game/Maps/NeonVerge", env="/Game/Environment/Planets/NeonVerge", seed=121, dunes=10.0, rim=0.0, mesa=0.0,
                      sand_a=(0.02, 0.024, 0.032), sand_b=(0.012, 0.014, 0.02), slope_rock=(0.02, 0.022, 0.03),
                      rock_dark=(0.015, 0.016, 0.02), rock_light=(0.05, 0.055, 0.07),
                      sun=(-28, 300), sun_color=(120, 150, 255), sun_lux=0.8, atmosphere=False, mie=0.0, sky_light=0.35,
                      fog=0.01, fog_color=(0.04, 0.06, 0.16), clouds=False, saturation=1.15, contrast=1.12, exposure=-0.8,
                      extras=["verge"]),
    # Iron Hive (Barnard's Star b): frost on rust under a dim red dwarf; CINDER's skitter-drone assembly yards.
    "barnard": dict(map="/Game/Maps/Barnard", env="/Game/Environment/Planets/Barnard", seed=131, dunes=70.0, rim=1300.0, mesa=3400.0,
                    sand_a=(0.36, 0.33, 0.33), sand_b=(0.12, 0.07, 0.05), slope_rock=(0.09, 0.05, 0.035),
                    rock_dark=(0.03, 0.022, 0.02), rock_light=(0.2, 0.16, 0.15),
                    sun=(-11, 70), sun_color=(255, 120, 70), sun_lux=4.5, atmosphere=True, mie=0.02, sky_light=0.7,
                    fog=0.016, fog_color=(0.32, 0.14, 0.1), clouds=True, saturation=1.0, contrast=1.18, exposure=0.1,
                    extras=["mine", "snow"]),
    # Dust Choir (Epsilon Eridani): an airless mined-out rock inside the debris ring; Hollow Men insurgents.
    "eridani": dict(map="/Game/Maps/Eridani", env="/Game/Environment/Planets/Eridani", seed=141, dunes=120.0, rim=1600.0, mesa=3800.0,
                    sand_a=(0.11, 0.105, 0.1), sand_b=(0.045, 0.042, 0.04), slope_rock=(0.04, 0.038, 0.036),
                    rock_dark=(0.02, 0.02, 0.02), rock_light=(0.16, 0.15, 0.14),
                    sun=(-32, 250), sun_color=(255, 214, 170), sun_lux=6.0, atmosphere=False, mie=0.0, sky_light=0.5,
                    fog=0.002, fog_color=(0.08, 0.07, 0.06), clouds=False, saturation=1.0, contrast=1.15, exposure=-1.3,
                    extras=["mine", "debris", "ring_sky"]),
    # The Architect (TRAPPIST-1e): the twilight band of a tidally locked world, the red sun forever on the horizon.
    "trappist": dict(map="/Game/Maps/Trappist", env="/Game/Environment/Planets/Trappist", seed=151, dunes=50.0, rim=1100.0, mesa=2900.0,
                     sand_a=(0.42, 0.45, 0.5), sand_b=(0.13, 0.12, 0.16), slope_rock=(0.07, 0.06, 0.08),
                     rock_dark=(0.025, 0.022, 0.03), rock_light=(0.18, 0.16, 0.2),
                     sun=(-4, 120), sun_color=(255, 100, 60), sun_lux=5.0, atmosphere=True, mie=0.012, sky_light=0.9,
                     fog=0.012, fog_color=(0.3, 0.16, 0.26), clouds=True, saturation=1.08, contrast=1.15, exposure=0.2,
                     extras=["lab", "sisters", "snow"]),
    # Ark Fall (Kepler-452b): a heavy, green super-Earth; the colony ark came down across the valley.
    "kepler": dict(map="/Game/Maps/Kepler", env="/Game/Environment/Planets/Kepler", seed=161, dunes=140.0, rim=1000.0, mesa=2400.0,
                   sand_a=(0.1, 0.16, 0.045), sand_b=(0.07, 0.085, 0.03), slope_rock=(0.11, 0.1, 0.085),
                   rock_dark=(0.045, 0.045, 0.04), rock_light=(0.24, 0.22, 0.19),
                   sun=(-36, 210), sun_color=(255, 238, 205), sun_lux=10.5, atmosphere=True, mie=0.01, sky_light=1.25,
                   fog=0.014, fog_color=(0.42, 0.5, 0.5), clouds=True, saturation=1.1, contrast=1.08, exposure=0.0,
                   extras=["ark", "trees", "grass"]),
    # White Silence (Kapteyn b): an ancient glacier world under a pale orange sun; blue ice spires, endless snow.
    "glacier": dict(map="/Game/Maps/Glacier", env="/Game/Environment/Planets/Glacier", seed=171, dunes=110.0, rim=1500.0, mesa=3600.0,
                    sand_a=(0.78, 0.8, 0.84), sand_b=(0.55, 0.6, 0.68), slope_rock=(0.2, 0.3, 0.42),
                    rock_dark=(0.12, 0.2, 0.3), rock_light=(0.6, 0.72, 0.85),
                    sun=(-34, 60), sun_color=(255, 224, 196), sun_lux=7.0, atmosphere=True, mie=0.01, sky_light=1.2,
                    fog=0.012, fog_color=(0.55, 0.62, 0.75), clouds=True, saturation=0.95, contrast=1.12, exposure=-0.2,
                    extras=["ice_spires", "snow"]),
    # Prism Fall (Gliese 667 Cc): violet basalt and crystal that grows like coral and glows after dark. Dusk.
    "crystal": dict(map="/Game/Maps/Crystal", env="/Game/Environment/Planets/Crystal", seed=181, dunes=80.0, rim=1200.0, mesa=3200.0,
                    sand_a=(0.09, 0.06, 0.12), sand_b=(0.04, 0.03, 0.06), slope_rock=(0.06, 0.04, 0.09),
                    rock_dark=(0.025, 0.02, 0.04), rock_light=(0.16, 0.12, 0.22),
                    sun=(-9, 230), sun_color=(255, 150, 120), sun_lux=4.0, atmosphere=True, mie=0.015, sky_light=0.8,
                    fog=0.014, fog_color=(0.2, 0.12, 0.3), clouds=True, saturation=1.15, contrast=1.15, exposure=0.1,
                    extras=["crystals"]),
    # Emerald Wake (Wolf 1061 c): a hot, wet world under a canopy so thick the light comes down green.
    "jungle": dict(map="/Game/Maps/Jungle", env="/Game/Environment/Planets/Jungle", seed=191, dunes=170.0, rim=1100.0, mesa=2600.0,
                   sand_a=(0.06, 0.1, 0.03), sand_b=(0.08, 0.06, 0.035), slope_rock=(0.09, 0.1, 0.07),
                   rock_dark=(0.04, 0.05, 0.035), rock_light=(0.18, 0.2, 0.15),
                   sun=(-48, 160), sun_color=(240, 255, 210), sun_lux=8.0, atmosphere=True, mie=0.03, sky_light=1.1,
                   fog=0.03, fog_color=(0.3, 0.42, 0.3), clouds=True, saturation=1.15, contrast=1.08, exposure=0.1,
                   extras=["jungle", "trees", "grass"]),
    # Tidefall (Teegarden b): nearly all ocean; the fight runs along a chain of islands joined by sand bars.
    "ocean": dict(map="/Game/Maps/Ocean", env="/Game/Environment/Planets/Ocean", seed=201, dunes=60.0, rim=0.0, mesa=0.0,
                  sand_a=(0.48, 0.42, 0.3), sand_b=(0.2, 0.22, 0.12), slope_rock=(0.16, 0.15, 0.13),
                  rock_dark=(0.06, 0.06, 0.06), rock_light=(0.28, 0.26, 0.23),
                  sun=(-30, 120), sun_color=(255, 238, 215), sun_lux=10.0, atmosphere=True, mie=0.008, sky_light=1.2,
                  fog=0.008, fog_color=(0.45, 0.55, 0.65), clouds=True, saturation=1.1, contrast=1.08, exposure=-0.2,
                  extras=["ocean", "trees"]),
}
# Weather fronts that change the fight (ADVWeather): name, fog multiplier, tint.
WEATHER = {
    "mars": ("Dust storm", 27.0, (0.5, 0.28, 0.15)),
    "ironstride": ("Dust storm", 24.0, (0.5, 0.3, 0.17)),
    "io": ("Ash fall", 21.0, (0.25, 0.2, 0.16)),
    "barnard": ("Ice storm", 24.0, (0.55, 0.55, 0.6)),
    "proxima": ("Fog bank", 30.0, (0.35, 0.3, 0.3)),
    "kepler": ("Rain squall", 21.0, (0.35, 0.4, 0.42)),
    "glacier": ("Blizzard", 30.0, (0.75, 0.8, 0.88)),
    "crystal": ("Prism storm", 18.0, (0.35, 0.2, 0.5)),
    "jungle": ("Monsoon", 24.0, (0.28, 0.36, 0.3)),
    "ocean": ("Sea squall", 18.0, (0.4, 0.46, 0.52)),
    "gaia": ("Rain squall", 18.0, (0.4, 0.44, 0.5)),
}
B = BIOMES["mars"]
MAP_PATH = B["map"]
ENV = B["env"]


SPECIAL = ("harbour", "town", "walker", "brass", "vale", "verge", "ocean")
FRONTIER_R = 112000.0     # v0.46: open worlds run 1.1 km out from the compound to a far ring of mountains


def frontier():
    """Open-world maps (v0.46): every world without a bespoke layout (towns, harbours, the Verge, the ocean)."""
    return not any(e in B["extras"] for e in SPECIAL)


def use_biome(name):
    global B, MAP_PATH, ENV
    B = BIOMES[name]
    MAP_PATH = B["map"]
    ENV = B["env"]
    random.seed(7 + B["seed"])

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
gs = unreal

random.seed(7)


def log(msg):
    unreal.log("PLANET " + msg)


def setp(obj, name, value):
    """set_editor_property that logs instead of failing when a property was renamed in this engine version."""
    try:
        obj.set_editor_property(name, value)
    except Exception as err:
        log("skipped %s.%s (%s)" % (type(obj).__name__, name, err))


def rot(pitch=0.0, yaw=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


# --------------------------------------------------------------------------------------------
# Noise
# --------------------------------------------------------------------------------------------

def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def value_noise(x, y, seed=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy


def fbm(x, y, octaves=5, seed=0):
    total, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        total += amp * value_noise(x * freq, y * freq, seed + o * 17)
        norm += amp
        amp *= 0.5
        freq *= 2.03
    return total / norm


def ridged(x, y, octaves=4, seed=0):
    total, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        n = 1.0 - abs(value_noise(x * freq, y * freq, seed + o * 31) * 2.0 - 1.0)
        total += amp * n * n
        norm += amp
        amp *= 0.5
        freq *= 2.1
    return total / norm


def smoothstep(e0, e1, v):
    t = max(0.0, min(1.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def terrain_height(x, y):
    """Flat-ish battlefield in an oval basin, ringed by ridged mesas."""
    q = math.sqrt((x / 5600.0) ** 2 + (y / 4300.0) ** 2)
    sd = B["seed"]
    ground = (fbm(x / 2400.0, y / 2400.0, 4, 3 + sd) - 0.5) * B["dunes"]          # gentle relief in the arena
    rim = smoothstep(1.0, 1.7, q)
    mesa = ridged(x / 9000.0, y / 9000.0, 4, 11 + sd)
    mountains = rim * (B["rim"] + B["mesa"] * mesa) + rim * (fbm(x / 1500.0, y / 1500.0, 5, 5 + sd) - 0.5) * 600.0
    h = ground + mountains
    if frontier():
        r = math.sqrt(x * x + y * y)
        # The arena's ring of mesas drops to low berms with gaps, so the fight can spill out into open country.
        h = ground + mountains * (0.12 + 0.2 * smoothstep(0.55, 0.8, ridged(x / 5000.0, y / 5000.0, 3, 17 + sd)))
        open_land = smoothstep(9000.0, 22000.0, r)
        h += open_land * ((fbm(x / 16000.0, y / 16000.0, 4, 41 + sd) - 0.5) * 2600.0
                          + ridged(x / 26000.0, y / 26000.0, 3, 43 + sd) * 900.0
                          + (fbm(x / 3000.0, y / 3000.0, 3, 47 + sd) - 0.5) * B["dunes"] * 1.5)
        far = smoothstep(FRONTIER_R * 0.78, FRONTIER_R, r)
        h += far * (B["rim"] * 3.0 + B["mesa"] * 2.2 * ridged(x / 14000.0, y / 14000.0, 4, 53 + sd)
                    + (fbm(x / 2500.0, y / 2500.0, 4, 59 + sd) - 0.5) * 900.0)
        return h
    if "harbour" in B["extras"]:
        # A deep strait runs north to south through the arena: the harbour, open to the sea at both ends.
        h -= 780.0 * (1.0 - smoothstep(850.0, 1250.0, abs(x)))
    if "verge" in B["extras"]:
        # A flat city deck that ends at a sea wall; past it the ground drops away under the lake.
        q = math.sqrt((x / 6000.0) ** 2 + (y / 4600.0) ** 2)
        return -1100.0 * smoothstep(1.0, 1.12, q)
    if "vale" in B["extras"]:
        # The village sits in a soft bowl: gentle near the square, rolling hills further out.
        h *= 0.3 + 0.7 * smoothstep(1800.0, 5200.0, math.sqrt(x * x + y * y))
    if "brass" in B["extras"]:
        # The city floor is level; the canyon walls rise sheer past the last streets.
        h *= smoothstep(5200.0, 6800.0, math.sqrt(x * x + y * y * 1.5))
    if "town" in B["extras"]:
        # The town sits on a levelled plaza; the land rises back into dunes and mesas past the last buildings.
        h *= smoothstep(4400.0, 6000.0, math.sqrt(x * x + y * y * 1.6))
    if "ocean" in B["extras"]:
        # A chain of islands from the landing zone to the compound, a few islets off it, and the sea floor everywhere else.
        land = 0.0
        for cx, cy, r in ((-4300, 0, 2100), (-2300, 300, 1500), (-700, -200, 1500), (1000, 200, 1500), (3000, 0, 2400),
                          (-1500, 2600, 900), (1800, -2700, 1000), (-3600, -2900, 800), (-5000, 2300, 1400)):
            d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            land = max(land, 1.0 - smoothstep(r * 0.75, r, d))
        return land * (h * 0.25 + 80.0) + (1.0 - land) * -1300.0
    if "ark" in B["extras"]:
        # The ark ploughed a furrow from the north-east hills down into the valley.
        d = abs((x - 600.0) * 0.6 - (y - 2600.0) * 0.8)
        along = (x - 600.0) * 0.8 + (y - 2600.0) * 0.6
        h -= 160.0 * (1.0 - smoothstep(300.0, 900.0, d)) * smoothstep(-6000.0, -1000.0, along)
    if "lava" in B["extras"]:
        # Two meandering channels cut across the arena flanks; the lava plane fills them.
        for offset in (-2600.0, 2900.0):
            centre = offset + math.sin(x / 1700.0 + offset) * 700.0
            d = abs(y - centre)
            h -= 380.0 * (1.0 - smoothstep(250.0, 650.0, d)) * (1.0 - smoothstep(4800.0, 6200.0, abs(x)))
    return h + micro_relief(x, y)


def micro_relief(x, y):
    """Metre-scale lumps and hollows, so the ground reads as worn earth and not a smooth sheet (v0.40). Kept off the
    town streets and eased out under the compound, the landing pad and the start, where things stand on it."""
    if "town" in B["extras"] or "brass" in B["extras"] or "verge" in B["extras"]:
        return 0.0
    m = (fbm(x / 650.0, y / 650.0, 3, 77) - 0.5) * 38.0 + (value_noise(x / 170.0, y / 170.0, 79) - 0.5) * 9.0
    for cx, cy, r in ((3000.0, 0.0, 1300.0), (-5000.0, 2300.0, 1100.0), (-4300.0, 0.0, 600.0)):
        m *= smoothstep(r * 0.7, r, math.sqrt((x - cx) ** 2 + (y - cy) ** 2))
    return m


# --------------------------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------------------------

def expr(mat, cls, x, y, **props):
    e = mel.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def const3(mat, rgb, x, y):
    return expr(mat, unreal.MaterialExpressionConstant3Vector, x, y, constant=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))


def world_uv(mat, scale, x, y):
    """WorldPosition.xy / scale, as a UV."""
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, x, y)
    mask = expr(mat, unreal.MaterialExpressionComponentMask, x + 150, y, r=True, g=True, b=False, a=False)
    mel.connect_material_expressions(wp, "", mask, "")
    div = expr(mat, unreal.MaterialExpressionDivide, x + 300, y, const_b=scale)
    mel.connect_material_expressions(mask, "", div, "A")
    return div


def tex(mat, path, uv, x, y, normal=False):
    t = expr(mat, unreal.MaterialExpressionTextureSample, x, y, texture=lib.load_asset(path))
    if normal:
        t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(uv, "", t, "UVs")
    return t


MAT_VERSION = "6"   # bump when a generated material graph changes: the next build makes fresh assets under the new name


def new_material(name, folder=None):
    """A generated material, created if missing. The v0.40 graphs (names ending V2) carry MAT_VERSION in their asset
    name, so changing a graph and bumping the version rebuilds them cleanly; older versions are deleted when free."""
    folder = folder or ENV + "/Materials"
    if name.endswith("V2"):
        for old in range(3, int(MAT_VERSION)):
            stale = "%s/%s_v%d" % (folder, name, old)
            if lib.does_asset_exist(stale):
                try:
                    lib.delete_asset(stale)
                except Exception:
                    pass
        name = "%s_v%s" % (name, MAT_VERSION)
    path = folder + "/" + name
    if lib.does_asset_exist(path):
        if not REBUILD:
            return lib.load_asset(path), False
        lib.delete_asset(path)
    return tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew()), True


def noise(mat, scale, x, y, func=None, levels=3, lo=0.0, hi=1.0, turbulence=False):
    """Procedural noise on world position: one octave set of detail the eye reads as natural variation."""
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, x - 300, y)
    n = expr(mat, unreal.MaterialExpressionNoise, x, y, scale=scale, levels=levels, output_min=lo, output_max=hi,
             noise_function=func or unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU, turbulence=turbulence)
    mel.connect_material_expressions(wp, "", n, "Position")
    return n


def lerpc(mat, a, b, alpha, x, y):
    """Lerp between two constants by alpha."""
    l = expr(mat, unreal.MaterialExpressionLinearInterpolate, x, y, const_a=a, const_b=b)
    mel.connect_material_expressions(alpha, "", l, "Alpha")
    return l


def mul(mat, a, b, x, y):
    m = expr(mat, unreal.MaterialExpressionMultiply, x, y)
    mel.connect_material_expressions(a, "", m, "A")
    mel.connect_material_expressions(b, "", m, "B")
    return m


def make_terrain_material():
    mat, fresh = new_material("M_MoonGround")
    if not fresh:
        return mat
    # Layered like a scanned ground material: macro tone (kilometres), mid patches (tens of metres), stones and their
    # crevices (Voronoi, about a metre), and grit; rock takes over on steep slopes with its own strata.
    big = noise(mat, 0.0009, -1300, -300, levels=5)
    sand_a = const3(mat, B["sand_a"], -1200, -560)
    sand_b = const3(mat, B["sand_b"], -1200, -440)
    l1 = expr(mat, unreal.MaterialExpressionLinearInterpolate, -900, -480)
    mel.connect_material_expressions(sand_a, "", l1, "A")
    mel.connect_material_expressions(sand_b, "", l1, "B")
    contrast = expr(mat, unreal.MaterialExpressionPower, -1000, -300, const_exponent=1.6)
    mel.connect_material_expressions(big, "", contrast, "Base")
    mel.connect_material_expressions(contrast, "", l1, "Alpha")

    normal_ws = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1600, 100)
    up = expr(mat, unreal.MaterialExpressionComponentMask, -1450, 100, r=False, g=False, b=True, a=False)
    mel.connect_material_expressions(normal_ws, "", up, "")
    slope = expr(mat, unreal.MaterialExpressionPower, -1300, 100, const_exponent=6.0)
    mel.connect_material_expressions(up, "", slope, "Base")
    strata = noise(mat, 0.02, -1300, 0, levels=2, lo=0.65, hi=1.15)
    rock = mul(mat, const3(mat, B["slope_rock"], -1100, -60), strata, -1000, 0)
    l2 = expr(mat, unreal.MaterialExpressionLinearInterpolate, -700, -300)
    mel.connect_material_expressions(rock, "", l2, "A")
    mel.connect_material_expressions(l1, "", l2, "B")
    mel.connect_material_expressions(slope, "", l2, "Alpha")

    patches = lerpc(mat, 0.72, 1.18, noise(mat, 0.004, -1300, 1200, levels=4), -1000, 1200)
    stones = noise(mat, 0.011, -1300, 1400, func=unreal.NoiseFunction.NOISEFUNCTION_VORONOI_ALU, levels=2)
    crack_p = expr(mat, unreal.MaterialExpressionPower, -1100, 1400, const_exponent=0.35)
    mel.connect_material_expressions(stones, "", crack_p, "Base")
    cracks = lerpc(mat, 0.74, 1.0, crack_p, -1000, 1400)
    grit = lerpc(mat, 0.86, 1.1, noise(mat, 0.06, -1300, 1600, levels=2), -1000, 1600)
    fine_uv = world_uv(mat, 220.0, -1600, 400)
    fine = tex(mat, "/Game/Building/Textures/T_PolishedConcrete01_BC", fine_uv, -1200, 400)
    lift = expr(mat, unreal.MaterialExpressionAdd, -800, 400, const_b=0.55)
    mel.connect_material_expressions(fine, "R", lift, "A")

    c = mul(mat, l2, patches, -500, -200)
    c = mul(mat, c, cracks, -400, -100)
    c = mul(mat, c, grit, -300, 0)
    c = mul(mat, c, lift, -200, 100)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Normals: macro bumps, mid noise and fine grain, each world-aligned at its own scale.
    blend = None
    for i, (scale, path, k) in enumerate(((900.0, "/Game/Building/Textures/T_Noise01_N", 0.5), (160.0, "/Game/Building/Textures/T_Noise01_N", 0.8),
                                          (45.0, "/Game/Building/Textures/T_FineConcrete01_N", 0.7))):
        t = tex(mat, path, world_uv(mat, scale, -1600, 700 + i * 250), -1200, 700 + i * 250, normal=True)
        w = expr(mat, unreal.MaterialExpressionMultiply, -1000, 700 + i * 250, const_b=k)
        mel.connect_material_expressions(t, "RGB", w, "A")
        if blend is None:
            blend = w
        else:
            add = expr(mat, unreal.MaterialExpressionAdd, -900, 700 + i * 250)
            mel.connect_material_expressions(blend, "", add, "A")
            mel.connect_material_expressions(w, "", add, "B")
            blend = add
    norm = expr(mat, unreal.MaterialExpressionNormalize, -700, 900)
    mel.connect_material_expressions(blend, "", norm, "")
    mel.connect_material_property(norm, "", unreal.MaterialProperty.MP_NORMAL)

    rough = lerpc(mat, 0.98, 0.78, stones, -500, 300)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    ao = lerpc(mat, 0.72, 1.0, stones, -500, 500)
    mel.connect_material_property(ao, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat

def make_rock_material():
    mat, fresh = new_material("M_Rock")
    if not fresh:
        return mat
    # Weathered stone: dark and light minerals by grain and mid noise, fractures from Voronoi, lighter lichen-dust on
    # the tops (world-up faces), three normal scales.
    uv = world_uv(mat, 380.0, -1400, -200)
    grain = tex(mat, "/Game/Building/Textures/T_PolishedConcrete01_BC", uv, -1000, -200)
    mid = noise(mat, 0.008, -1300, -500, levels=3)
    mix = expr(mat, unreal.MaterialExpressionLinearInterpolate, -800, -300)
    mel.connect_material_expressions(grain, "R", mix, "A")
    mel.connect_material_expressions(mid, "", mix, "B")
    mix.set_editor_property("const_alpha", 0.5)
    dark = const3(mat, B["rock_dark"], -1000, -450)
    light = const3(mat, B["rock_light"], -1000, -330)
    l = expr(mat, unreal.MaterialExpressionLinearInterpolate, -700, -350)
    mel.connect_material_expressions(dark, "", l, "A")
    mel.connect_material_expressions(light, "", l, "B")
    mel.connect_material_expressions(mix, "", l, "Alpha")
    frac = noise(mat, 0.02, -1300, 0, func=unreal.NoiseFunction.NOISEFUNCTION_VORONOI_ALU, levels=1)
    c = mul(mat, l, lerpc(mat, 0.5, 1.05, frac, -900, 0), -500, -200)
    normal_ws = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1300, 300)
    up = expr(mat, unreal.MaterialExpressionComponentMask, -1150, 300, r=False, g=False, b=True, a=False)
    mel.connect_material_expressions(normal_ws, "", up, "")
    tops = expr(mat, unreal.MaterialExpressionPower, -1000, 300, const_exponent=4.0)
    mel.connect_material_expressions(up, "", tops, "Base")
    dust = expr(mat, unreal.MaterialExpressionLinearInterpolate, -400, -100)
    mel.connect_material_expressions(c, "", dust, "A")
    mel.connect_material_expressions(const3(mat, B["sand_a"], -600, 100), "", dust, "B")
    mel.connect_material_expressions(tops, "", dust, "Alpha")
    mel.connect_material_property(dust, "", unreal.MaterialProperty.MP_BASE_COLOR)
    blend = None
    for i, (scale, path, k) in enumerate(((600.0, "/Game/Building/Textures/T_Noise01_N", 0.6), (120.0, "/Game/Building/Textures/T_Noise01_N", 0.9),
                                          (35.0, "/Game/Building/Textures/T_FineConcrete01_N", 0.7))):
        t = tex(mat, path, world_uv(mat, scale, -1400, 500 + i * 250), -1000, 500 + i * 250, normal=True)
        w = expr(mat, unreal.MaterialExpressionMultiply, -800, 500 + i * 250, const_b=k)
        mel.connect_material_expressions(t, "RGB", w, "A")
        if blend is None:
            blend = w
        else:
            add = expr(mat, unreal.MaterialExpressionAdd, -700, 500 + i * 250)
            mel.connect_material_expressions(blend, "", add, "A")
            mel.connect_material_expressions(w, "", add, "B")
            blend = add
    norm = expr(mat, unreal.MaterialExpressionNormalize, -500, 700)
    mel.connect_material_expressions(blend, "", norm, "")
    mel.connect_material_property(norm, "", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(lerpc(mat, 0.95, 0.7, frac, -500, 300), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(lerpc(mat, 0.45, 1.0, frac, -500, 400), "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def make_star_material():
    """Night/space sky for airless and night worlds: deep blue-black, a field of stars, a faint galactic band."""
    mat, fresh = new_material("M_StarSky")
    if not fresh:
        return mat
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("is_sky", True)    # drawn as the sky, behind everything, never occluding the world
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, -1400, 0)
    cells = expr(mat, unreal.MaterialExpressionDivide, -1250, 0, const_b=2600.0)
    mel.connect_material_expressions(wp, "", cells, "A")
    vn = expr(mat, unreal.MaterialExpressionVectorNoise, -1100, 0, noise_function=unreal.VectorNoiseFunction.VNF_CELLNOISE_ALU)
    mel.connect_material_expressions(cells, "", vn, "Position")
    r = expr(mat, unreal.MaterialExpressionComponentMask, -950, 0, r=True, g=False, b=False, a=False)
    mel.connect_material_expressions(vn, "", r, "")
    stars = expr(mat, unreal.MaterialExpressionPower, -800, 0, const_exponent=600.0)
    mel.connect_material_expressions(r, "", stars, "Base")
    bright = expr(mat, unreal.MaterialExpressionMultiply, -650, 0, const_b=120.0)
    mel.connect_material_expressions(stars, "", bright, "A")
    tint = mul(mat, bright, const3(mat, (0.9, 0.92, 1.0), -800, 150), -500, 50)
    band = noise(mat, 0.000005, -1100, 300, levels=5, lo=0.0, hi=1.0)
    band_p = expr(mat, unreal.MaterialExpressionPower, -900, 300, const_exponent=3.0)
    mel.connect_material_expressions(band, "", band_p, "Base")
    glow_c = mul(mat, band_p, const3(mat, (0.016, 0.012, 0.02), -900, 450), -700, 350)
    base = expr(mat, unreal.MaterialExpressionAdd, -400, 200, const_b=0.0)
    mel.connect_material_expressions(tint, "", base, "A")
    mel.connect_material_expressions(glow_c, "", base, "B")
    sky = expr(mat, unreal.MaterialExpressionAdd, -250, 200)
    mel.connect_material_expressions(base, "", sky, "A")
    mel.connect_material_expressions(const3(mat, (0.0015, 0.002, 0.004), -400, 400), "", sky, "B")
    mel.connect_material_property(sky, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat

# --------------------------------------------------------------------------------------------
# Surface library (v0.40): generated PBR textures, triplanar master materials, the world coat
# --------------------------------------------------------------------------------------------
# Art/Surfaces holds tiling height-derived textures made by Scripts/make_surface_textures.py. Every material below
# samples them in world space (no UVs needed, so kit-bashed blocks, rocks and terrain all get the same detail at the
# same scale) and outputs a world-space normal. MPC_DVWorld carries the world coat that ADVWorldLook sets per map:
# dust or snow settling on every upward face, wet darkening and puddles, grime creeping up from the ground.

SURF = "/Game/Environment/Surfaces"
SURFACE_NAMES = ("Ground", "Rock", "Sand", "Moss", "Metal", "Concrete", "Snow")

# Per-world look: the soil the ground is made of, the world coat, grass colours (root, tip) and the colour grade
# (shadow tint, highlight tint) the post-process pushes toward.
LOOK = {
    "mars": dict(soil="Sand", dust=0.6, snow=0.0, wet=0.0, grass=None, shadows=(0.92, 0.96, 1.08), highlights=(1.06, 1.0, 0.92)),
    "europa": dict(soil="Snow", dust=0.0, snow=0.55, wet=0.0, grass=None, shadows=(0.9, 0.97, 1.12), highlights=(1.0, 1.0, 1.04)),
    "io": dict(soil="Ground", dust=0.55, snow=0.0, wet=0.0, grass=None, shadows=(0.95, 0.92, 1.0), highlights=(1.08, 1.0, 0.86)),
    "proxima": dict(soil="Moss", dust=0.2, snow=0.0, wet=0.25, grass=((0.03, 0.035, 0.012), (0.16, 0.13, 0.05)), shadows=(0.92, 0.94, 1.08), highlights=(1.08, 0.98, 0.9)),
    "ceres": dict(soil="Ground", dust=0.25, snow=0.0, wet=0.35, grass=None, shadows=(0.9, 0.95, 1.15), highlights=(1.0, 0.98, 1.05)),
    "gaia": dict(soil="Moss", dust=0.1, snow=0.0, wet=0.2, grass=((0.02, 0.04, 0.012), (0.12, 0.2, 0.05)), shadows=(0.93, 0.97, 1.06), highlights=(1.05, 1.02, 0.95)),
    "breakwater": dict(soil="Ground", dust=0.15, snow=0.0, wet=0.45, grass=((0.03, 0.04, 0.015), (0.14, 0.17, 0.07)), shadows=(0.9, 0.96, 1.1), highlights=(1.08, 1.0, 0.9)),
    "rooksrest": dict(soil="Sand", dust=0.55, snow=0.0, wet=0.0, grass=None, shadows=(0.92, 0.95, 1.08), highlights=(1.08, 1.0, 0.9)),
    "ironstride": dict(soil="Sand", dust=0.65, snow=0.0, wet=0.0, grass=None, shadows=(0.93, 0.96, 1.06), highlights=(1.06, 1.0, 0.92)),
    "brasshaven": dict(soil="Ground", dust=0.35, snow=0.0, wet=0.3, grass=None, shadows=(0.94, 0.95, 1.05), highlights=(1.08, 1.0, 0.88)),
    "hollyhock": dict(soil="Moss", dust=0.0, snow=0.0, wet=0.15, grass=((0.02, 0.05, 0.012), (0.16, 0.3, 0.06)), shadows=(0.95, 0.97, 1.05), highlights=(1.05, 1.02, 0.95)),
    "neonverge": dict(soil="Concrete", dust=0.0, snow=0.0, wet=0.85, grass=None, shadows=(0.92, 0.96, 1.12), highlights=(1.04, 0.98, 1.04)),
    "barnard": dict(soil="Ground", dust=0.2, snow=0.5, wet=0.0, grass=None, shadows=(0.92, 0.95, 1.1), highlights=(1.08, 0.98, 0.9)),
    "eridani": dict(soil="Ground", dust=0.5, snow=0.0, wet=0.0, grass=None, shadows=(0.95, 0.97, 1.05), highlights=(1.04, 1.0, 0.95)),
    "trappist": dict(soil="Ground", dust=0.15, snow=0.45, wet=0.0, grass=None, shadows=(0.95, 0.92, 1.1), highlights=(1.08, 0.97, 0.95)),
    "kepler": dict(soil="Moss", dust=0.05, snow=0.0, wet=0.3, grass=((0.02, 0.035, 0.01), (0.13, 0.19, 0.045)), shadows=(0.93, 0.97, 1.05), highlights=(1.04, 1.02, 0.95)),
    "glacier": dict(soil="Snow", dust=0.0, snow=0.8, wet=0.0, grass=None, shadows=(0.88, 0.96, 1.15), highlights=(1.04, 1.0, 0.96)),
    "crystal": dict(soil="Ground", dust=0.1, snow=0.0, wet=0.2, grass=None, shadows=(0.96, 0.9, 1.12), highlights=(1.06, 0.96, 1.02)),
    "jungle": dict(soil="Moss", dust=0.0, snow=0.0, wet=0.6, grass=((0.015, 0.035, 0.01), (0.09, 0.17, 0.035)), shadows=(0.92, 0.98, 1.04), highlights=(1.04, 1.04, 0.92)),
    "ocean": dict(soil="Sand", dust=0.2, snow=0.0, wet=0.3, grass=((0.04, 0.045, 0.02), (0.22, 0.24, 0.1)), shadows=(0.9, 0.97, 1.1), highlights=(1.05, 1.02, 0.95)),
}


def look():
    name = [k for k, v in BIOMES.items() if v is B][0]
    return LOOK.get(name, LOOK["mars"])


def import_surfaces():
    """Imports Art/Surfaces once (or again with -rebuild): masks as linear, normals as BC5 normal maps."""
    import os
    root = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art", "Surfaces")
    tasks = []
    for name in SURFACE_NAMES:
        for suffix in ("M", "N"):
            asset = "T_%s_%s" % (name, suffix)
            if lib.does_asset_exist(SURF + "/" + asset) and not REBUILD and "-surfaces" not in sys.argv:
                continue
            src = os.path.join(root, asset + ".png")
            if not os.path.exists(src):
                raise RuntimeError("missing %s (run: python Scripts/make_surface_textures.py)" % src)
            task = unreal.AssetImportTask()
            task.set_editor_property("filename", src)
            task.set_editor_property("destination_path", SURF)
            task.set_editor_property("destination_name", asset)
            task.set_editor_property("automated", True)
            task.set_editor_property("replace_existing", True)
            task.set_editor_property("save", False)
            tasks.append(task)
    if tasks:
        tools.import_asset_tasks(tasks)
        for task in tasks:
            asset = task.get_editor_property("destination_name")
            t = lib.load_asset(SURF + "/" + asset)
            if asset.endswith("_N"):
                t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                t.set_editor_property("srgb", False)
            else:
                t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                t.set_editor_property("srgb", False)
            t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            lib.save_loaded_asset(t)
        log("surfaces imported %d" % len(tasks))


def world_collection():
    path = SURF + "/MPC_DVWorld"
    if lib.does_asset_exist(path):
        return lib.load_asset(path)
    mpc = tools.create_asset("MPC_DVWorld", SURF, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    scalars = []
    for name in ("Dust", "Snow", "Wet"):
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", 0.0)
        scalars.append(p)
    v = unreal.CollectionVectorParameter()
    v.set_editor_property("parameter_name", "DustColor")
    v.set_editor_property("default_value", unreal.LinearColor(0.3, 0.22, 0.15, 1.0))
    mpc.set_editor_property("scalar_parameters", scalars)
    mpc.set_editor_property("vector_parameters", [v])
    lib.save_loaded_asset(mpc)
    return mpc


def custom(mat, code, inputs, outputs, x, y, out_type=None):
    """A Custom HLSL node: inputs is [(name, expression, output_name)], outputs the extra (name, type) pins."""
    c = expr(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("output_type", out_type or unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "DVSurface")
    pins = []
    for name, _, _ in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        pins.append(ci)
    c.set_editor_property("inputs", pins)
    extra = []
    for name, kind in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", name)
        co.set_editor_property("output_type", kind)
        extra.append(co)
    c.set_editor_property("additional_outputs", extra)
    c.set_editor_property("code", code)
    for name, src, out in inputs:
        if src is not None:
            mel.connect_material_expressions(src, out, c, name)
    return c


def flag_usage(mat):
    """Materials used on instanced scatter and Nanite meshes must say so, or a packaged game falls back to the default."""
    for usage in ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE"):
        if hasattr(unreal.MaterialUsage, usage):
            try:
                mel.set_material_usage(mat, getattr(unreal.MaterialUsage, usage))
            except Exception as err:
                log("usage %s skipped (%s)" % (usage, err))


def texobj(mat, name, x, y):
    return expr(mat, unreal.MaterialExpressionTextureObject, x, y, texture=lib.load_asset(SURF + "/" + name))


def collection(mat, mpc, name, x, y):
    e = expr(mat, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property("collection", mpc)
    e.set_editor_property("parameter_name", name)
    return e


F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3

# Shared HLSL: sample a packed mask + BC5 normal pair triplanar, returning the blended masks and a world normal
# (UDN-style: each projection's tangent normal tilts the geometric normal along that projection's two axes).
HLSL_TRIPLANAR = r"""
float3 n = normalize(N);
float3 w = pow(abs(n), 4.0); w /= (w.x + w.y + w.z);
float2 ux = WP.yz * Scale, uy = WP.xz * Scale, uz = WP.xy * Scale;
float4 mx = Texture2DSample(MaskT, MaskTSampler, ux), my = Texture2DSample(MaskT, MaskTSampler, uy), mz = Texture2DSample(MaskT, MaskTSampler, uz);
float4 m = mx * w.x + my * w.y + mz * w.z;
float2 tx = Texture2DSample(NrmT, NrmTSampler, ux).xy * 2 - 1, ty = Texture2DSample(NrmT, NrmTSampler, uy).xy * 2 - 1, tz = Texture2DSample(NrmT, NrmTSampler, uz).xy * 2 - 1;
float3 wn = normalize(float3(n.x, n.y + tx.x, n.z + tx.y) * w.x + float3(n.x + ty.x, n.y, n.z + ty.y) * w.y + float3(n.x + tz.x, n.y + tz.y, n.z) * w.z);
"""


def make_surface_master():
    """M_DVSurfaceV2: the master every kit-bashed structure and vehicle material instances. Metal plating or cast
    concrete by MetallicAmount, tinted by TintColor, with grime at the foot of each object and the world coat on top."""
    mat, fresh = new_material("M_DVSurfaceV2", SURF)
    if not fresh:
        return mat
    mpc = world_collection()
    mat.set_editor_property("tangent_space_normal", False)
    tint = expr(mat, unreal.MaterialExpressionVectorParameter, -1600, -600, parameter_name="TintColor", default_value=unreal.LinearColor(0.4, 0.4, 0.4, 1))
    metal = expr(mat, unreal.MaterialExpressionScalarParameter, -1600, -450, parameter_name="MetallicAmount", default_value=0.0)
    rough = expr(mat, unreal.MaterialExpressionScalarParameter, -1600, -350, parameter_name="RoughnessAmount", default_value=0.7)
    scale = expr(mat, unreal.MaterialExpressionScalarParameter, -1600, -250, parameter_name="DetailScale", default_value=1.0)
    # Sampled in the object's own frame (scaled back to centimetres), so the plating rides along on vehicles instead
    # of swimming through them, and a stretched block keeps square panels.
    code = r"""
float3 S = float3(length(AxX), length(AxY), length(AxZ));
float3 P = LP * S;
float3 n = normalize(NL);
float3 nw = normalize(NW);
float3 w = pow(abs(n), 4.0); w /= (w.x + w.y + w.z);
float isMetal = saturate(Metallic * 2.0);
float s = Scale / lerp(300.0, 200.0, isMetal);
float2 ux = P.yz * s, uy = P.xz * s, uz = P.xy * s;
float4 cm = Texture2DSample(MetM, MetMSampler, ux) * w.x + Texture2DSample(MetM, MetMSampler, uy) * w.y + Texture2DSample(MetM, MetMSampler, uz) * w.z;
float4 cc = Texture2DSample(ConM, ConMSampler, ux) * w.x + Texture2DSample(ConM, ConMSampler, uy) * w.y + Texture2DSample(ConM, ConMSampler, uz) * w.z;
float4 m = lerp(cc, cm, isMetal);
float2 mx = lerp(Texture2DSample(ConN, ConNSampler, ux).xy, Texture2DSample(MetN, MetNSampler, ux).xy, isMetal) * 2 - 1;
float2 my = lerp(Texture2DSample(ConN, ConNSampler, uy).xy, Texture2DSample(MetN, MetNSampler, uy).xy, isMetal) * 2 - 1;
float2 mz = lerp(Texture2DSample(ConN, ConNSampler, uz).xy, Texture2DSample(MetN, MetNSampler, uz).xy, isMetal) * 2 - 1;
float3 wn = normalize(float3(n.x, n.y + mx.x, n.z + mx.y) * w.x + float3(n.x + my.x, n.y, n.z + my.y) * w.y + float3(n.x + mz.x, n.y + mz.y, n.z) * w.z);
float3 col = Tint * saturate(m.r * 2.0);
float r = saturate(Rough * (0.55 + m.b * 0.9));
// Grime climbs about a metre up from the bottom of every object, patchy with the texture's own variation.
float bottom = ObjPos.z - ObjSize.z * 0.5;
float g = saturate(1.0 - (WP.z - bottom) / 110.0);
g = g * g * saturate(0.6 + (1.0 - m.a) * 0.8);
col = lerp(col, col * 0.45 + DustCol * 0.12, g * 0.75);
r = lerp(r, 0.95, g * 0.5);
// The world coat: dust or snow settles on upward faces, thicker in the texture's low spots.
float up = saturate((nw.z - 0.45) * 3.0);
float dust = saturate(Dust * up * (1.25 - m.a * 0.6));
col = lerp(col, DustCol, dust * 0.85);
r = lerp(r, 0.95, dust);
float snow = saturate(Snow * 1.6 * saturate((nw.z - 0.3) * 2.5) - m.a * 0.25);
col = lerp(col, float3(0.82, 0.85, 0.9), snow);
r = lerp(r, 0.62, snow);
// Wet: darker and glossier everywhere, mirror puddles in the low spots of upward faces.
col *= lerp(1.0, 0.62, Wet * (1.0 - snow));
r = lerp(r, r * 0.35, Wet);
float puddle = saturate((0.42 - m.a) * 8.0) * up * Wet;
r = lerp(r, 0.05, puddle);
Nrm = normalize(lerp(wn, n, saturate(puddle + snow * 0.6)));
Rgh = r;
Mtl = Metallic * (1.0 - saturate(dust + snow + g * 0.5));
AOo = lerp(1.0, m.g, 0.85);
return col;
"""
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, -1900, 0)
    lp = expr(mat, unreal.MaterialExpressionTransformPosition, -1700, 0,
              transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
              transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    mel.connect_material_expressions(wp, "", lp, "")
    vn = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1900, 100)
    nl = expr(mat, unreal.MaterialExpressionTransform, -1700, 100,
              transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
              transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    mel.connect_material_expressions(vn, "", nl, "")
    axes = []
    for i, v in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        ax = expr(mat, unreal.MaterialExpressionTransform, -1700, 200 + i * 80,
                  transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        mel.connect_material_expressions(const3(mat, v, -1900, 200 + i * 80), "", ax, "")
        axes.append(ax)
    op = expr(mat, unreal.MaterialExpressionObjectPositionWS, -1600, 450)
    ob = expr(mat, unreal.MaterialExpressionObjectBounds, -1600, 520)
    c = custom(mat, code, [
        ("WP", wp, ""), ("LP", lp, ""), ("NL", nl, ""), ("NW", vn, ""), ("AxX", axes[0], ""), ("AxY", axes[1], ""), ("AxZ", axes[2], ""),
        ("ObjPos", op, ""), ("ObjSize", ob, ""),
        ("Tint", tint, ""), ("Metallic", metal, ""), ("Rough", rough, ""), ("Scale", scale, ""),
        ("MetM", texobj(mat, "T_Metal_M", -1300, 400), ""), ("MetN", texobj(mat, "T_Metal_N", -1300, 550), ""),
        ("ConM", texobj(mat, "T_Concrete_M", -1300, 700), ""), ("ConN", texobj(mat, "T_Concrete_N", -1300, 850), ""),
        ("Dust", collection(mat, mpc, "Dust", -1300, -700), ""), ("Snow", collection(mat, mpc, "Snow", -1300, -600), ""),
        ("Wet", collection(mat, mpc, "Wet", -1300, -500), ""), ("DustCol", collection(mat, mpc, "DustColor", -1300, -400), ""),
    ], [("Nrm", F3), ("Rgh", F1), ("Mtl", F1), ("AOo", F1)], -800, 0)
    # The normal comes out in the object's frame: back to world space for the pixel.
    nw_out = expr(mat, unreal.MaterialExpressionTransform, -500, 100,
                  transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    mel.connect_material_expressions(c, "Nrm", nw_out, "")
    nrm = expr(mat, unreal.MaterialExpressionNormalize, -350, 100)
    mel.connect_material_expressions(nw_out, "", nrm, "")
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(c, "Rgh", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(c, "Mtl", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(c, "AOo", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    flag_usage(mat)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    log("M_DVSurfaceV2 built")
    return mat


def make_terrain_material_v2():
    """Ground for this world: its soil (sand ripples, pebbled earth, moss or snow) projected from above at two scales
    and angles so it never visibly tiles, fractured rock triplanar on the slopes blended by height, kilometre-scale
    tone, snow in the hollows on cold worlds and puddles on wet ones."""
    mat, fresh = new_material("M_TerrainV2")
    if not fresh:
        return mat
    L = look()
    mat.set_editor_property("tangent_space_normal", False)
    soil = L["soil"]
    code = r"""
float3 n = normalize(N);
float2 uv1 = WP.xy / 320.0;
float2 uv2 = float2(WP.x * 0.8 - WP.y * 0.6, WP.x * 0.6 + WP.y * 0.8) / 1170.0;
float4 s1 = Texture2DSample(SoilM, SoilMSampler, uv1);
float4 s2 = Texture2DSample(SoilM, SoilMSampler, uv2);
float macro = Texture2DSample(RockM, RockMSampler, WP.xy / 14000.0).a;
float mid = Texture2DSample(SoilM, SoilMSampler, WP.xy / 5300.0).r;
float k = 0.3 + 0.35 * saturate(mid * 1.8 - 0.4);
float4 sm = lerp(s1, s2, k);
float2 a1 = Texture2DSample(SoilN, SoilNSampler, uv1).xy * 2 - 1;
float2 b2 = Texture2DSample(SoilN, SoilNSampler, uv2).xy * 2 - 1;
float2 a2 = float2(0.8 * b2.x + 0.6 * b2.y, -0.6 * b2.x + 0.8 * b2.y);   // back out of the rotated projection
float2 sg = lerp(a1, a2, k) * SoilK;
float3 nTop = normalize(float3(n.xy + sg, n.z));
// Rock, triplanar at 6 m, with a 40 m layer for the big shapes.
float3 w = pow(abs(n), 4.0); w /= (w.x + w.y + w.z);
float rs = 1.0 / 600.0;
float2 ux = WP.yz * rs, uy = WP.xz * rs, uz = WP.xy * rs;
float4 rm = Texture2DSample(RockM, RockMSampler, ux) * w.x + Texture2DSample(RockM, RockMSampler, uy) * w.y + Texture2DSample(RockM, RockMSampler, uz) * w.z;
float big = Texture2DSample(RockM, RockMSampler, WP.xz / 4000.0).a * w.y + Texture2DSample(RockM, RockMSampler, WP.yz / 4000.0).a * w.x + Texture2DSample(RockM, RockMSampler, WP.xy / 4000.0).a * w.z;
float2 tx = Texture2DSample(RockN, RockNSampler, ux).xy * 2 - 1, ty = Texture2DSample(RockN, RockNSampler, uy).xy * 2 - 1, tz = Texture2DSample(RockN, RockNSampler, uz).xy * 2 - 1;
float3 rn = normalize(float3(n.x, n.y + tx.x, n.z + tx.y) * w.x + float3(n.x + ty.x, n.y, n.z + ty.y) * w.y + float3(n.x + tz.x, n.y + tz.y, n.z) * w.z);
// Slope and height blend: rock shows on the steep ground and pushes through where its relief is high.
float steep = saturate((0.86 - n.z) / 0.16);
float blend = saturate(steep * 1.5 - 0.25 + (rm.a - sm.a) * 0.9 * steep + (big - 0.5) * 0.5 * steep);
float3 soilCol = lerp(SoilB, SoilA, pow(saturate(macro * 1.25), 1.4)) * saturate(sm.r * 2.0) * (0.85 + mid * 0.3);
float3 rockCol = lerp(RockDark, RockLight, saturate(rm.r * 1.2)) * 0.6 + Slope * (0.35 + rm.r * 0.9) * 0.6;
rockCol *= 0.8 + big * 0.4;
float3 col = lerp(soilCol, rockCol, blend);
float r = lerp(sm.b, rm.b, blend);
float ao = lerp(sm.g, rm.g, blend);
float3 nn = normalize(lerp(nTop, rn, blend));
// Snow drifts into hollows and onto flat ground first.
float snow = saturate(Snow * 1.8 * saturate((n.z - 0.55) * 3.0) - sm.a * 0.5 * (1.0 - blend) - blend * 0.6);
float4 sn = Texture2DSample(SnowM, SnowMSampler, WP.xy / 400.0);
float2 sng = Texture2DSample(SnowN, SnowNSampler, WP.xy / 400.0).xy * 2 - 1;
col = lerp(col, float3(0.8, 0.84, 0.9) * (0.85 + sn.r * 0.3), snow);
r = lerp(r, 0.55 + sn.b * 0.2, snow);
nn = normalize(lerp(nn, normalize(float3(n.xy + sng * 0.6, n.z)), snow));
// Wet ground darkens, and the low spots hold puddles that mirror the sky.
col *= lerp(1.0, 0.6, Wet * (1.0 - snow));
r = lerp(r, r * 0.45, Wet);
float puddle = saturate((0.34 - sm.a) * 7.0) * Wet * (1.0 - blend) * saturate(n.z * 4.0 - 3.0) * saturate(mid * 2.5 - 0.6);
r = lerp(r, 0.04, puddle);
col *= 1.0 - puddle * 0.35;
nn = normalize(lerp(nn, n, puddle));
Nrm = nn;
Rgh = r;
AOo = lerp(1.0, ao, 0.9);
return col;
"""
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, -1600, 0)
    vn = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1600, 100)
    c = custom(mat, code, [
        ("WP", wp, ""), ("N", vn, ""),
        ("SoilM", texobj(mat, "T_%s_M" % soil, -1300, 300), ""), ("SoilN", texobj(mat, "T_%s_N" % soil, -1300, 450), ""),
        ("RockM", texobj(mat, "T_Rock_M", -1300, 600), ""), ("RockN", texobj(mat, "T_Rock_N", -1300, 750), ""),
        ("SnowM", texobj(mat, "T_Snow_M", -1300, 900), ""), ("SnowN", texobj(mat, "T_Snow_N", -1300, 1050), ""),
        ("SoilA", const3(mat, B["sand_a"], -1300, -600), ""), ("SoilB", const3(mat, B["sand_b"], -1300, -500), ""),
        ("Slope", const3(mat, B["slope_rock"], -1300, -400), ""), ("RockDark", const3(mat, B["rock_dark"], -1300, -300), ""),
        ("RockLight", const3(mat, B["rock_light"], -1300, -200), ""),
        ("Snow", expr(mat, unreal.MaterialExpressionConstant, -1300, -100, r=L["snow"] * (0.4 if soil == "Snow" else 1.0)), ""),
        ("Wet", expr(mat, unreal.MaterialExpressionConstant, -1300, 0, r=L["wet"]), ""),
        ("SoilK", expr(mat, unreal.MaterialExpressionConstant, -1300, 100, r={"Snow": 2.4, "Sand": 1.0}.get(soil, 1.3)), ""),
    ], [("Nrm", F3), ("Rgh", F1), ("AOo", F1)], -800, 0)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(c, "Nrm", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(c, "Rgh", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(c, "AOo", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    flag_usage(mat)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def make_rock_material_v2():
    """Boulders, outcrops and the horizon ranges: fractured strata triplanar at 4 m with a 50 m layer, this world's
    rock colours, and its soil (or snow) settled on the tops."""
    mat, fresh = new_material("M_RockV2")
    if not fresh:
        return mat
    L = look()
    mat.set_editor_property("tangent_space_normal", False)
    code = HLSL_TRIPLANAR + r"""
float big = Texture2DSample(MaskT, MaskTSampler, WP.xz / 5000.0).a * w.y + Texture2DSample(MaskT, MaskTSampler, WP.yz / 5000.0).a * w.x + Texture2DSample(MaskT, MaskTSampler, WP.xy / 5000.0).a * w.z;
float3 col = lerp(RockDark, RockLight, saturate(m.r * 1.15 + (big - 0.5) * 0.5));
col *= 0.75 + big * 0.5;
float r = m.b;
float top = saturate((wn.z - 0.5) * 3.0) * saturate(1.1 - m.a * 0.9);
float coat = saturate(top * (0.55 + Dust * 0.6));
col = lerp(col, SoilA * 0.9, coat * (1.0 - Snow));
float snow = saturate(Snow * 2.0 * saturate((wn.z - 0.35) * 2.5) - m.a * 0.3);
col = lerp(col, float3(0.8, 0.84, 0.9), snow);
r = lerp(r, 0.6, snow);
col *= lerp(1.0, 0.65, Wet * (1.0 - snow));
r = lerp(r, r * 0.4, Wet);
Nrm = normalize(lerp(wn, n, snow * 0.5));
Rgh = r;
AOo = lerp(1.0, m.g, 0.9);
return col;
"""
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, -1600, 0)
    vn = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1600, 100)
    c = custom(mat, code, [
        ("WP", wp, ""), ("N", vn, ""), ("Scale", expr(mat, unreal.MaterialExpressionConstant, -1300, 200, r=1.0 / 420.0), ""),
        ("MaskT", texobj(mat, "T_Rock_M", -1300, 300), ""), ("NrmT", texobj(mat, "T_Rock_N", -1300, 450), ""),
        ("RockDark", const3(mat, B["rock_dark"], -1300, -300), ""), ("RockLight", const3(mat, B["rock_light"], -1300, -200), ""),
        ("SoilA", const3(mat, B["sand_a"], -1300, -500), ""),
        ("Dust", expr(mat, unreal.MaterialExpressionConstant, -1300, -100, r=L["dust"]), ""),
        ("Snow", expr(mat, unreal.MaterialExpressionConstant, -1300, 0, r=L["snow"]), ""),
        ("Wet", expr(mat, unreal.MaterialExpressionConstant, -1300, 100, r=L["wet"]), ""),
    ], [("Nrm", F3), ("Rgh", F1), ("AOo", F1)], -800, 0)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(c, "Nrm", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(c, "Rgh", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(c, "AOo", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    flag_usage(mat)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def make_grass_material():
    """Grass blades: two-sided foliage, dark at the root to this world's tip colour, each clump its own shade, and a
    slow sway that grows toward the tips."""
    L = look()
    mat, fresh = new_material("M_GrassV2")
    if not fresh:
        return mat
    root, tip = L["grass"]
    tip = tuple(min(1.0, c * 1.5) for c in tip)      # tips catch the light
    root = tuple(max(r, t * 0.45) for r, t in zip(root, tip))   # and the roots aren't black: the blades are lit through
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("two_sided", True)
    code = r"""
float t = saturate(LocalPos.z / 55.0);
float3 col = lerp(Root, Tip, sqrt(t)) * lerp(0.75, 1.25, Rand);
col = lerp(col, col.gbr * 0.6 + col * 0.6, 0.15 * frac(Rand * 7.3));
SSS = col * 0.9;
Rgh = 0.7;
AOo = lerp(0.6, 1.0, t);
return col;
"""
    lp = expr(mat, unreal.MaterialExpressionLocalPosition, -1600, 0)
    setp(lp, "local_origin", unreal.LocalPositionOrigin.INSTANCE)    # each clump's own frame, not the scatter actor's
    rnd = expr(mat, unreal.MaterialExpressionPerInstanceRandom, -1600, 100)
    c = custom(mat, code, [("LocalPos", lp, ""), ("Rand", rnd, ""), ("Root", const3(mat, root, -1300, -200), ""),
                           ("Tip", const3(mat, tip, -1300, -100), "")], [("SSS", F3), ("Rgh", F1), ("AOo", F1)], -800, 0)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(c, "SSS", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(c, "Rgh", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(c, "AOo", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    sway = r"""
float t = saturate(LocalPos.z / 55.0);
float ph = Time * 1.7 + WP.x / 420.0 + WP.y / 610.0;
float g = sin(ph) * 0.6 + sin(ph * 2.3 + 1.7) * 0.25;
return float3(g * 6.0, g * 3.0, 0) * t * t;
"""
    wpo = custom(mat, sway, [("LocalPos", expr(mat, unreal.MaterialExpressionLocalPosition, -1600, 500), ""),
                             ("Time", expr(mat, unreal.MaterialExpressionTime, -1600, 600), ""),
                             ("WP", expr(mat, unreal.MaterialExpressionWorldPosition, -1600, 700), "")], [], -800, 500)
    mel.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    flag_usage(mat)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def make_grass_mesh():
    """A clump of 44 bent, tapering blades, 25-55 cm, as one Nanite mesh (built once, shared by every world)."""
    path = SURF + "/SM_GrassClumpV2"
    if lib.does_asset_exist(path) and not REBUILD:
        return lib.load_asset(path)
    rng = random.Random(404)
    dm = unreal.DynamicMesh()
    opts = unreal.GeometryScriptPrimitiveOptions()
    for i in range(44):
        blade = unreal.DynamicMesh()
        h = rng.uniform(25.0, 55.0)
        gs.GeometryScript_Primitives.append_box(blade, opts, unreal.Transform(location=unreal.Vector(0, 0, h * 0.5)), rng.uniform(3.0, 5.0), 0.25, h, 0, 0, 5)
        _, positions, _ = gs.GeometryScript_MeshQueries.get_all_vertex_positions(blade, False)
        pts = list(gs.GeometryScript_List.convert_vector_list_to_array(positions))
        yaw = rng.uniform(0, 2 * math.pi)
        lean = rng.uniform(0.15, 0.55)
        r = rng.uniform(0, 16.0) ** 0.9
        a = rng.uniform(0, 2 * math.pi)
        bx, by = math.cos(a) * r, math.sin(a) * r
        lx, ly = math.cos(a + rng.uniform(-0.6, 0.6)), math.sin(a + rng.uniform(-0.6, 0.6))   # blades lean outward
        cy, sy = math.cos(yaw), math.sin(yaw)
        for k, p in enumerate(pts):
            t = max(0.0, min(1.0, p.z / h))
            px = p.x * (1.0 - 0.9 * t)                      # taper to a point
            qx, qy = px * cy - p.y * sy, px * sy + p.y * cy
            bend = lean * t * t * h * 0.55
            pts[k] = unreal.Vector(bx + qx + lx * bend, by + qy + ly * bend, p.z * (1.0 - 0.25 * lean * t * t))
        gs.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(blade, gs.GeometryScript_List.convert_array_to_vector_list(pts))
        gs.GeometryScript_MeshEdits.append_mesh(dm, blade, unreal.Transform())
    recompute(dm)
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    o.set_editor_property("enable_nanite", True)
    o.set_editor_property("enable_collision", False)
    mesh, _ = gs.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, o)
    lib.save_loaded_asset(mesh)
    log("grass clump built")
    return mesh


def tinted(parent_path, name, tint, metallic=None, roughness=None, uv_scale=None):
    """A structure material: an instance of M_DVSurface (parent_path names the old Building material it replaced and
    only decides the default metal-or-concrete look). Existing instances are re-parented in place, so maps and the
    C++ vehicle kit that reference them pick the new look up without being rebuilt."""
    path = SHARED + "/Materials/" + name
    master = make_surface_master()
    if lib.does_asset_exist(path):
        mi = lib.load_asset(path)       # parameters are re-applied every build: cheap, and tuning takes effect
    else:
        mi = tools.create_asset(name, SHARED + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", master)
    if metallic is None:
        metallic = 0.85 if "Brushed" in parent_path else 0.0
    if roughness is None:
        roughness = 0.45 if "Brushed" in parent_path else 0.85
    mel.set_material_instance_vector_parameter_value(mi, "TintColor", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    if metallic is not None:
        mel.set_material_instance_scalar_parameter_value(mi, "MetallicAmount", metallic)
    if roughness is not None:
        mel.set_material_instance_scalar_parameter_value(mi, "RoughnessAmount", roughness)
    if uv_scale is not None:
        mel.set_material_instance_vector_parameter_value(mi, "UVOffsetAndScale", unreal.LinearColor(0, 0, uv_scale, uv_scale))
    lib.save_loaded_asset(mi)
    return mi


def glow(name, color, strength):
    path = SHARED + "/Materials/" + name
    if lib.does_asset_exist(path) and not REBUILD:
        return lib.load_asset(path)
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    mi = tools.create_asset(name, SHARED + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", lib.load_asset("/Game/Dev/M_GreyBox"))
    mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    mel.set_material_instance_vector_parameter_value(mi, "Emissive", unreal.LinearColor(color[0] * strength, color[1] * strength, color[2] * strength, 1.0))
    lib.save_loaded_asset(mi)
    return mi


# --------------------------------------------------------------------------------------------
# Meshes (GeometryScript)
# --------------------------------------------------------------------------------------------

def save_mesh(dm, name, nanite=True, compact=False):
    path = ENV + "/Meshes/" + name
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.set_editor_property("enable_nanite", nanite)
    if nanite and compact:
        # v0.47: terrain is smooth at metre scale, so most of its Nanite detail data can go. Trim it, store positions
        # to 4 cm and normals to 8 bits.
        ns = unreal.MeshNaniteSettings()
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("trim_relative_error", 1.0)
        ns.set_editor_property("position_precision", -2)
        ns.set_editor_property("normal_precision", 8)
        # The fallback mesh is also the collision mesh: keep it at the default detail (v0.50 fix; a coarse fallback
        # in v0.47-0.49 let soldiers fall through the ground).
        opts.set_editor_property("nanite_settings", ns)
    opts.set_editor_property("enable_collision", True)
    mesh, outcome = gs.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    if mesh is None:
        raise RuntimeError("Failed to create " + path)
    body = mesh.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    lib.save_loaded_asset(mesh)
    return mesh


def recompute(dm):
    gs.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())


def make_terrain():
    name = "SM_TerrainV3" if frontier() else "SM_TerrainV2"
    path = ENV + "/Meshes/" + name
    if lib.does_asset_exist(path) and not REBUILD and "-terrain" not in sys.argv:
        return lib.load_asset(path)
    dm = unreal.DynamicMesh()
    size, steps = 60000.0, 600     # a vertex every metre: Nanite keeps it cheap, and the micro relief needs it
    if frontier():
        size, steps = 2 * (FRONTIER_R + 8000.0), 960      # 2.4 km of open country, a vertex every 2.5 m
    gs.GeometryScript_Primitives.append_rectangle_xy(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), size, size, steps, steps)
    _, positions, _ = gs.GeometryScript_MeshQueries.get_all_vertex_positions(dm, False)
    pts = list(gs.GeometryScript_List.convert_vector_list_to_array(positions))
    for i, p in enumerate(pts):
        pts[i] = unreal.Vector(p.x, p.y, terrain_height(p.x, p.y))
    gs.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, gs.GeometryScript_List.convert_array_to_vector_list(pts))
    if frontier():
        # v0.47: keep the shape to within 12 cm and drop the vertices the gentle ground doesn't need.
        so = unreal.GeometryScriptSimplifyMeshOptions()
        so.set_editor_property("auto_compact", True)
        gs.GeometryScript_MeshSimplification.apply_simplify_to_tolerance(dm, 12.0, so)
        log("terrain simplified to %d tris" % dm.get_triangle_count())
    recompute(dm)
    plane = unreal.Transform(scale=unreal.Vector(400.0, 400.0, 1.0))
    gs.GeometryScript_UVs.set_mesh_u_vs_from_planar_projection(dm, 0, plane, unreal.GeometryScriptMeshSelection())
    log("terrain verts %d" % len(pts))
    return save_mesh(dm, name, compact=True)


def make_rock(index):
    name = "SM_RockV2_%02d" % index
    path = ENV + "/Meshes/" + name
    if lib.does_asset_exist(path) and not REBUILD:
        return lib.load_asset(path)
    dm = unreal.DynamicMesh()
    gs.GeometryScript_Primitives.append_sphere_lat_long(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 100.0, 72, 96)
    _, positions, _ = gs.GeometryScript_MeshQueries.get_all_vertex_positions(dm, False)
    pts = list(gs.GeometryScript_List.convert_vector_list_to_array(positions))
    seed = 100 + index * 13
    rng = random.Random(seed)
    # A convex, faceted core (the intersection of random half-spaces) reads as fractured stone,
    # then two noise layers break up the flat faces.
    planes = []
    for k in range(18):
        z = rng.uniform(-0.4, 1.0)
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(max(0.0, 1 - z * z))
        planes.append(((r * math.cos(a), r * math.sin(a), z), rng.uniform(0.62, 0.95)))
    planes.append(((0.0, 0.0, -1.0), 0.35))          # flat base
    stretch = (rng.uniform(1.0, 1.6), rng.uniform(0.8, 1.2), rng.uniform(0.55, 0.9))
    for i, p in enumerate(pts):
        length = math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z) or 1.0
        nx, ny, nz = p.x / length, p.y / length, p.z / length
        r = 1.0
        for (px, py, pz), d in planes:
            dp = nx * px + ny * py + nz * pz
            if dp > 1e-3:
                r = min(r, d / dp)
        n = (fbm(nx * 3.0 + seed, ny * 3.0 + nz * 2.0, 3, seed) - 0.5) * 0.12 + (ridged(nx * 9.0 + nz * 3.0, ny * 9.0 - nz * 2.0, 3, seed + 1) - 0.5) * 0.07
        # Bedding planes: faint terraces in height, so boulders read as layered stone, plus fine chips.
        layer = nz * 7.0 + fbm(nx * 2.0, ny * 2.0, 2, seed + 3) * 1.5
        n += (abs(layer - math.floor(layer) - 0.5) - 0.25) * 0.03 + (value_noise(nx * 30.0 + nz * 11.0, ny * 30.0 - nz * 7.0, seed + 5) - 0.5) * 0.015
        r = 100.0 * r * (1.0 + n)
        pts[i] = unreal.Vector(nx * r * stretch[0], ny * r * stretch[1], nz * r * stretch[2])
    gs.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, gs.GeometryScript_List.convert_array_to_vector_list(pts))
    recompute(dm)
    gs.GeometryScript_UVs.set_mesh_u_vs_from_box_projection(dm, 0, unreal.Transform(scale=unreal.Vector(2.0, 2.0, 2.0)), unreal.GeometryScriptMeshSelection())
    return save_mesh(dm, name)


# --------------------------------------------------------------------------------------------
# Placement helpers
# --------------------------------------------------------------------------------------------

CHAMFER = None
CHAMFER_SIZE = None


def place(mesh, label, location, rotation=None, scale=(1, 1, 1), material=None, folder="Environment"):
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(*location), rotation or rot())
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.set_actor_scale3d(unreal.Vector(*scale))
    if material:
        comp = a.static_mesh_component
        for i in range(comp.get_num_materials()):
            comp.set_material(i, material)
    if folder == "Story":
        a.tags = [unreal.Name("_".join(label.split("_")[:2]))]   # "Story_camp": lets captures find the scene
    if folder == "Sky":
        a.static_mesh_component.set_editor_property("cast_shadow", False)   # sky bodies shade nothing on the ground
        a.static_mesh_component.set_collision_profile_name("NoCollision")
    return a


def block(label, centre, size, material, yaw=0.0, folder="Compound"):
    """Chamfered box with its centre at `centre` and the given size in cm."""
    sx, sy, sz = size[0] / CHAMFER_SIZE.x, size[1] / CHAMFER_SIZE.y, size[2] / CHAMFER_SIZE.z
    a = place(CHAMFER, label, (0, 0, 0), rot(yaw=yaw), (sx, sy, sz), material, folder)
    # Re-centre whatever the mesh pivot is.
    origin, extent = a.get_actor_bounds(False)
    loc = a.get_actor_location()
    a.set_actor_location(unreal.Vector(centre[0] + loc.x - origin.x, centre[1] + loc.y - origin.y, centre[2] + loc.z - origin.z), False, False)
    if size[0] >= 350 and size[1] >= 350 and size[2] >= 250 and folder not in ("Horizon", "Landmark", "Sky", "Greebles") and (folder != "Frontier" or "_Module" in label) and "Glow" not in material.get_name()             and size[2] < 6000:
        greebles(label, centre, size, yaw)
    return a


_GREEBLE = {}


def greebles(label, centre, size, yaw):
    """Service clutter on a building-sized block (v0.43): rooftop plant with a fan, downpipes and conduit, a wall
    light over a door-height panel, sometimes an antenna. Seeded by the block's name, so rebuilds match."""
    if not _GREEBLE:
        _GREEBLE["box"] = lib.load_asset("/Game/Characters/Gear/SM_Kit_Box") or CHAMFER
        _GREEBLE["cyl"] = lib.load_asset("/Game/Characters/Gear/SM_Kit_Cyl") or lib.load_asset("/Engine/BasicShapes/Cylinder")
        _GREEBLE["metal"] = lib.load_asset(SHARED + "/Materials/MI_Gunmetal")
        _GREEBLE["lamp"] = lib.load_asset(SHARED + "/Materials/MI_Lamp")
    rng = random.Random(label)
    sx, sy, sz = size
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def at(lx, ly, lz):
        return (centre[0] + c * lx - s_ * ly, centre[1] + s_ * lx + c * ly, centre[2] + lz)

    def put_box(name, lx, ly, lz, bx, by, bz, mat):
        place(_GREEBLE["box"], label + "_G" + name, at(lx, ly, lz), rot(yaw=yaw), (bx / 100.0, by / 100.0, bz / 100.0), mat, "Greebles")

    def put_cyl(name, lx, ly, lz, d, h, mat, pitch=0.0):
        place(_GREEBLE["cyl"], label + "_G" + name, at(lx, ly, lz), rot(pitch=pitch, yaw=yaw), (d / 100.0, d / 100.0, h / 100.0), mat, "Greebles")

    top = sz / 2.0
    metal, lamp = _GREEBLE["metal"], _GREEBLE["lamp"]
    # Rooftop plant: one or two units with a fan and a duct.
    for k in range(rng.randint(1, 2)):
        ux, uy = rng.uniform(-sx * 0.3, sx * 0.3), rng.uniform(-sy * 0.3, sy * 0.3)
        put_box("Unit%d" % k, ux, uy, top + 35, 130, 95, 70, metal)
        put_cyl("Fan%d" % k, ux, uy, top + 74, 70, 8, metal)
        put_box("Duct%d" % k, ux + 90, uy, top + 18, 60, 40, 36, metal)
    # Downpipes on one long wall, and a conduit run along it.
    wall = sy / 2.0 + 8
    for k in range(rng.randint(1, 2)):
        px = rng.uniform(-sx * 0.42, sx * 0.42)
        put_cyl("Pipe%d" % k, px, wall, 0, 16, sz * 0.98, metal)
    put_box("Conduit", 0, wall - 2, top - 45, sx * 0.85, 9, 9, metal)
    # A caged wall light high over the middle of the front.
    put_box("LightHood", 0, -sy / 2.0 - 14, -top + 290, 34, 26, 12, metal)
    put_box("Light", 0, -sy / 2.0 - 16, -top + 280, 22, 12, 6, lamp)
    if rng.random() < 0.35:
        put_cyl("Antenna", sx * 0.35, -sy * 0.3, top + 160, 5, 320, metal)


TERRAIN_ACTOR = None


def ground(x, y):
    """Height of the ground at (x, y). On the open worlds (v0.50) it is read off the built terrain itself with a line
    trace, so spawns and props sit on the mesh exactly as simplified, not on the formula it was made from."""
    if TERRAIN_ACTOR is not None:
        r = TERRAIN_ACTOR.static_mesh_component.line_trace_component(unreal.Vector(x, y, 80000.0), unreal.Vector(x, y, -80000.0), True, False, False)
        # (hit location, hit normal, bone, hit result, hit?)
        if r and r[-1]:
            return r[0].z
    return terrain_height(x, y)


def spawn(cls, label, location, rotation=None, folder="Gameplay"):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*location), rotation or rot())
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def floodlight(label, x, y, yaw, mats, height=650.0):
    gz = ground(x, y)
    block(label + "_Pole", (x, y, gz + height / 2), (22, 22, height), mats["gunmetal"], folder="Lights")
    block(label + "_Head", (x, y, gz + height), (60, 120, 35), mats["gunmetal"], yaw, folder="Lights")
    block(label + "_Lens", (x + math.cos(math.radians(yaw)) * 32, y + math.sin(math.radians(yaw)) * 32, gz + height - 12), (6, 100, 20), mats["lamp"], yaw, folder="Lights")
    s = spawn(unreal.SpotLight, label, (x, y, gz + height - 20), rot(pitch=-32, yaw=yaw), "Lights")
    lc = s.spot_light_component
    setp(lc, "intensity_units", unreal.LightUnits.CANDELAS)
    setp(lc, "intensity", 9000.0)
    setp(lc, "light_color", unreal.Color(r=255, g=205, b=150, a=255))
    setp(lc, "attenuation_radius", 5500.0)
    setp(lc, "outer_cone_angle", 34.0)
    setp(lc, "inner_cone_angle", 18.0)
    setp(lc, "volumetric_scattering_intensity", 3.0)
    setp(lc, "mobility", unreal.ComponentMobility.MOVABLE)


def container(label, x, y, yaw, material, mats, stacked=False):
    gz = ground(x, y)
    z = gz + 130 + (260 if stacked else 0)
    block(label, (x, y, z), (600, 244, 260), material, yaw, folder="Containers")
    # Corrugation ribs and door frame give the silhouette some detail.
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for i in range(-5, 6):
        ox, oy = c * i * 52, s * i * 52
        block(label + "_RibA%d" % (i + 5), (x + ox - s * 124, y + oy + c * 124, z), (14, 6, 240), material, yaw, folder="Containers")
        block(label + "_RibB%d" % (i + 5), (x + ox + s * 124, y + oy - c * 124, z), (14, 6, 240), material, yaw, folder="Containers")
    block(label + "_Door", (x + c * 302, y + s * 302, z), (8, 236, 252), mats["gunmetal"], yaw, folder="Containers")


def jersey(label, x, y, yaw, mats):
    """A cast concrete barrier with the real sloped profile (v0.41), and a reflective hazard band."""
    gz = ground(x, y)
    put(field_props()["jersey"], label, (x, y), (300, 62, 92), mats["concrete"], yaw, folder="Barriers")
    block(label + "_Stripe", (x, y, gz + 62), (296, 34, 10), mats["hazard"], yaw, folder="Barriers")


# --------------------------------------------------------------------------------------------
# Field works (v0.41): real-world military kit with a sci-fi edge, shared by every world
# --------------------------------------------------------------------------------------------
# Sandbags, HESCO-style barrier cubes, steel drums, ammunition crates and properly profiled concrete barriers, generated
# once as Nanite meshes (superellipsoids reshaped) into /Game/Environment/Props. They give every fortified position the
# look of a place soldiers dug in, and they are all solid cover.

PROPS = "/Game/Environment/Props"


def _spow(v, e):
    return math.copysign(abs(v) ** e, v)


def prop_mesh(name, e1, e2, post=None, steps=(36, 48)):
    path = PROPS + "/" + name
    if lib.does_asset_exist(path) and not REBUILD:
        return lib.load_asset(path)
    dm = unreal.DynamicMesh()
    gs.GeometryScript_Primitives.append_sphere_lat_long(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 50.0, steps[0], steps[1])
    _, positions, _ = gs.GeometryScript_MeshQueries.get_all_vertex_positions(dm, False)
    pts = list(gs.GeometryScript_List.convert_vector_list_to_array(positions))
    for i, p in enumerate(pts):
        l = math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z) or 1.0
        nx, ny, nz = p.x / l, p.y / l, p.z / l
        th, ph = math.atan2(ny, nx), math.asin(max(-1.0, min(1.0, nz)))
        x = 50.0 * _spow(math.cos(ph), e1) * _spow(math.cos(th), e2)
        y = 50.0 * _spow(math.cos(ph), e1) * _spow(math.sin(th), e2)
        z = 50.0 * _spow(math.sin(ph), e1)
        if post:
            x, y, z = post(x, y, z)
        pts[i] = unreal.Vector(x, y, z)
    gs.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, gs.GeometryScript_List.convert_array_to_vector_list(pts))
    recompute(dm)
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.set_editor_property("enable_nanite", True)
    opts.set_editor_property("enable_collision", True)
    mesh, _ = gs.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    body = mesh.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    lib.save_loaded_asset(mesh)
    return mesh


def _drum(x, y, z):
    # Two rolling hoops pressed out of the shell, and a rim at each end.
    r = 1.0 + 0.04 * (math.exp(-((z - 16.0) / 3.0) ** 2) + math.exp(-((z + 16.0) / 3.0) ** 2))
    return x * r, y * r, z


def _barrier(x, y, z):
    # The New Jersey profile: a wide sloped foot, a steeper upper face, a narrow top.
    t = (z + 50.0) / 100.0
    w = 1.0 - 0.45 * min(1.0, t / 0.25) if t < 0.25 else 0.55 - 0.3 * (t - 0.25) / 0.75
    return x, y * w, z


def _sandbag(x, y, z):
    return x, y, z * (0.75 + 0.25 * (1.0 - abs(x) / 50.0))     # sags toward the ends


def field_props():
    return {
        "sandbag": prop_mesh("SM_Sandbag", 0.5, 0.28, _sandbag),
        "hesco": prop_mesh("SM_BarrierCube", 0.16, 0.12),
        "drum": prop_mesh("SM_Drum", 0.1, 1.0, _drum, steps=(48, 40)),
        "crate": prop_mesh("SM_Crate", 0.1, 0.1),
        "jersey": prop_mesh("SM_JerseyBarrier", 0.08, 0.1, _barrier),
    }


def put(mesh, label, centre, size, material, yaw=0.0, folder="FieldWorks"):
    """Place a 100-unit prop mesh scaled to size (cm) sitting on the ground at centre (x, y) or (x, y, z)."""
    x, y = centre[0], centre[1]
    z = centre[2] if len(centre) > 2 else ground(x, y) + size[2] * 0.5 - 2.0
    return place(mesh, label, (x, y, z), rot(yaw=yaw), (size[0] / 100.0, size[1] / 100.0, size[2] / 100.0), material, folder)


def sandbag_wall(props, mats, label, x, y, yaw, length=360.0, courses=3, curve=0.0):
    """Staggered courses of sandbags, optionally bowed into an arc (curve = metres of bow)."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    n = max(2, int(length // 62))
    gz = ground(x, y)
    for k in range(courses):
        off = 31.0 if k % 2 else 0.0
        for i in range(n - (k % 2)):
            along = -length / 2 + 31.0 + i * 62.0 + off
            bow = curve * 100.0 * (1.0 - (2.0 * along / length) ** 2)
            px, py = x + c * along - s * bow, y + s * along + c * bow
            put(props["sandbag"], "%s_%d_%d" % (label, k, i), (px, py, gz + 8.0 + k * 15.0), (64.0, 36.0, 17.0),
                mats["sandbag"], yaw + random.uniform(-4, 4))


def build_fieldworks(mats, bx, by):
    """Dug-in positions round the compound and the landing zone: sandbag walls, barrier-cube lines, drum and crate
    stacks, and the concrete barriers on the approach."""
    props = field_props()
    mats = dict(mats)
    mats["sandbag"] = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Sandbag", (0.36, 0.3, 0.2), metallic=0.0, roughness=1.0)
    mats["hesco"] = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_BarrierFill", (0.42, 0.37, 0.27), metallic=0.0, roughness=0.95)
    mats["drum_a"] = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_DrumOlive", (0.12, 0.13, 0.06), metallic=0.3, roughness=0.6)
    mats["drum_b"] = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_DrumRust", (0.32, 0.1, 0.04), metallic=0.4, roughness=0.65)
    mats["crate"] = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_AmmoCrate", (0.13, 0.14, 0.08), metallic=0.25, roughness=0.6)
    # Sandbag positions astride the compound's approaches.
    for i, (x, y, yaw, curve) in enumerate(((bx - 1250, by + 650, 95, 0.6), (bx - 1250, by - 650, 85, -0.6), (bx - 500, by + 1250, 10, 0.4),
                                            (bx - 500, by - 1250, -10, -0.4), (bx + 900, by + 300, 90, 0.0))):
        sandbag_wall(props, mats, "Sandbags_%d" % i, x, y, yaw, length=random.uniform(320, 460), curve=curve)
    # A line of barrier cubes across the north flank, two high at the corner.
    for i in range(7):
        x, y = bx - 200 + i * 108, by + 1700
        put(props["hesco"], "BarrierCube_%d" % i, (x, y), (106, 106, 112), mats["hesco"], random.uniform(-2, 2))
        if i in (0, 1):
            put(props["hesco"], "BarrierCube_%d_top" % i, (x, y, ground(x, y) + 165), (104, 104, 108), mats["hesco"], random.uniform(-2, 2))
    # Drums and ammunition crates by the bunker and at the landing zone, in loose groups.
    for g, (gx, gy) in enumerate(((bx - 950, by + 200), (bx + 500, by - 900), (-4300, 1700), (-3600, -600))):
        for k in range(random.randint(3, 6)):
            ox, oy = random.uniform(-160, 160), random.uniform(-160, 160)
            if random.random() < 0.55:
                put(props["drum"], "Drum_%d_%d" % (g, k), (gx + ox, gy + oy), (58, 58, 88), mats["drum_a" if random.random() < 0.6 else "drum_b"], random.uniform(0, 360))
            else:
                put(props["crate"], "Crate_%d_%d" % (g, k), (gx + ox, gy + oy), (110, 55, 45), mats["crate"], random.uniform(0, 360))
                if random.random() < 0.4:
                    put(props["crate"], "Crate_%d_%d_top" % (g, k), (gx + ox, gy + oy, ground(gx + ox, gy + oy) + 66), (105, 52, 42), mats["crate"], random.uniform(0, 360))
    # Concrete barriers in a chicane on the approach road.
    for i, (x, y, yaw) in enumerate(((bx - 2100, by - 250, 90), (bx - 1900, by + 250, 90), (bx - 1700, by - 250, 90))):
        put(props["jersey"], "Jersey_%d" % i, (x, y), (380, 60, 95), mats["concrete"], yaw)
    log("field works placed")


# --------------------------------------------------------------------------------------------
# Biome extras
# --------------------------------------------------------------------------------------------

def clear_of_gameplay(x, y):
    """Keep scatter away from the player start, landing zone and compound."""
    cameras = ((-2400, -2900), (-2200, -1500), (5600, 2600), (1300, -700), (-2500, 1900))   # keep showcase views clear
    if any((x - cx) ** 2 + (y - cy) ** 2 < 1800 ** 2 for cx, cy in cameras):
        return False
    return not ((-6200 < x < -2600 and -1600 < y < 3400) or (1400 < x < 4600 and -2000 < y < 2200))


WATER_Z = -300.0


def make_water_material():
    mat, fresh = new_material("M_HarbourWater")
    if not fresh:
        return mat
    # Deep grey-green water, glassy, with two drifting layers of ripples and paler water at grazing angles.
    deep = const3(mat, (0.008, 0.03, 0.035), -900, -400)
    shallow = const3(mat, (0.05, 0.12, 0.13), -900, -280)
    fres = expr(mat, unreal.MaterialExpressionFresnel, -900, -160, exponent=4.0, base_reflect_fraction=0.04)
    col = expr(mat, unreal.MaterialExpressionLinearInterpolate, -600, -300)
    mel.connect_material_expressions(deep, "", col, "A")
    mel.connect_material_expressions(shallow, "", col, "B")
    mel.connect_material_expressions(fres, "", col, "Alpha")
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = expr(mat, unreal.MaterialExpressionConstant, -600, 0, r=0.04)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spec = expr(mat, unreal.MaterialExpressionConstant, -600, 80, r=1.0)
    mel.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    normals = []
    for i, (scale, sx, sy) in enumerate(((900.0, 0.02, 0.012), (260.0, -0.035, 0.02))):
        uv = world_uv(mat, scale, -1600, 300 + i * 300)
        pan = expr(mat, unreal.MaterialExpressionPanner, -1200, 300 + i * 300, speed_x=sx, speed_y=sy)
        mel.connect_material_expressions(uv, "", pan, "Coordinate")
        normals.append(tex(mat, "/Game/Building/Textures/T_Noise01_N", pan, -900, 300 + i * 300, normal=True))
    add = expr(mat, unreal.MaterialExpressionAdd, -600, 400)
    mel.connect_material_expressions(normals[0], "RGB", add, "A")
    mel.connect_material_expressions(normals[1], "RGB", add, "B")
    flat = expr(mat, unreal.MaterialExpressionMultiply, -400, 400, const_b=0.5)
    mel.connect_material_expressions(add, "", flat, "A")
    mel.connect_material_property(flat, "", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def marker(label, location, tag):
    m = spawn(unreal.TargetPoint, label, location, folder="Objectives")
    m.tags = [unreal.Name(tag)]
    return m


def build_harbour(mats):
    """Port Halden: the strait, a blocked bridge, the docks and cranes, the transports, the boat and the air defence."""
    water = place(lib.load_asset("/Engine/BasicShapes/Plane"), "HarbourWater", (0, 0, WATER_Z), rot(), (40.0, 700.0, 1.0), make_water_material(), "Harbour")
    wc = water.static_mesh_component
    wc.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    wc.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    wc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)   # hoverbikes skim it
    water.tags = [unreal.Name("DV_Water")]

    # Quay walls along both banks.
    for side in (-1, 1):
        for i in range(12):
            y = -5500 + i * 1000
            block("Quay_%s%02d" % ("W" if side < 0 else "E", i), (side * 1000, y, WATER_Z + 180), (220, 1000, 520), mats["concrete"], folder="Harbour")
            block("QuayEdge_%s%02d" % ("W" if side < 0 else "E", i), (side * 890, y, WATER_Z + 445), (20, 1000, 14), mats["hazard"], folder="Harbour")

    # The bridge to the north, blocked by a CINDER barricade of stacked containers and a wrecked transporter.
    by_ = 2600
    block("Bridge_Deck", (0, by_, 30), (3000, 700, 60), mats["concrete_dark"], folder="Bridge")
    for x in range(-1300, 1400, 650):
        block("Bridge_Pier_%d" % x, (x, by_, -350), (160, 400, 700), mats["concrete"], folder="Bridge")
    block("Bridge_RailN", (0, by_ + 340, 90), (3000, 20, 60), mats["gunmetal"], folder="Bridge")
    block("Bridge_RailS", (0, by_ - 340, 90), (3000, 20, 60), mats["gunmetal"], folder="Bridge")
    for k in range(3):
        block("Barricade_%d" % k, (-150 + k * 160, by_, 60 + 260 * k + 130), (600, 244, 260), [mats["rust"], mats["navy"], mats["olive"]][k], 85 + k * 8, folder="Bridge")
    block("Wreck_Truck", (300, by_ - 120, 160), (700, 260, 200), mats["gunmetal"], 30, folder="Bridge")
    block("Barricade_Sign", (-150, by_, 900), (40, 600, 120), mats["strip_red"], folder="Bridge")

    # Docks on the east bank: piers, gantry cranes, container stacks.
    for i, y in enumerate((-2800, -600, 1400)):
        block("Pier_%d" % i, (700, y, WATER_Z + 330), (500, 260, 40), mats["concrete_dark"], folder="Docks")
        for k in range(3):
            block("PierPost_%d_%d" % (i, k), (520 + k * 170, y, WATER_Z + 150), (40, 40, 360), mats["concrete"], folder="Docks")
    for i, y in enumerate((-2000, 400)):
        cx = 1450
        for lx, ly in ((-200, -400), (200, -400), (-200, 400), (200, 400)):
            block("Crane_%d_Leg%d%d" % (i, lx, ly), (cx + lx, y + ly, ground(cx + lx, y + ly) + 1100), (60, 60, 2200), mats["hazard"], folder="Cranes")
        block("Crane_%d_Beam" % i, (cx, y, ground(cx, y) + 2250), (500, 900, 120), mats["hazard"], folder="Cranes")
        block("Crane_%d_Boom" % i, (cx - 1400, y, ground(cx, y) + 2350), (3400, 160, 100), mats["hazard"], folder="Cranes")
        block("Crane_%d_Cab" % i, (cx, y - 300, ground(cx, y) + 2050), (220, 220, 200), mats["gunmetal"], folder="Cranes")
        block("Crane_%d_Lamp" % i, (cx - 3000, y, ground(cx, y) + 2290), (40, 40, 40), mats["strip_red"], folder="Cranes")
    for i in range(10):
        x, y = random.uniform(1700, 2400), random.uniform(-3200, 2000)
        if abs(y + 2000) < 600 or abs(y - 400) < 600:
            continue
        container("DockBox_%d" % i, x, y, random.choice((0, 90)), random.choice((mats["rust"], mats["navy"], mats["olive"])), mats, stacked=random.random() < 0.4)

    # Civilian transports moored in the strait, bows to the sea (south).
    transport = unreal.load_class(None, "/Script/DeltaVDominion.DVTransportShip")
    for i, y in enumerate((300, -5200)):
        spawn(transport, "Transport_%d" % i, (420, y, WATER_Z - 20), rot(yaw=-90), "Harbour")

    # The Marlin at the west slip, nose to the east bank.
    block("Slip", (-650, -3000, WATER_Z + 60), (500, 900, 30), mats["concrete_dark"], folder="Harbour")
    boat = unreal.load_class(None, "/Script/DeltaVDominion.DVBoat")
    spawn(boat, "Marlin", (-350, -3000, WATER_Z + 60), rot(yaw=20), "Vehicles")   # clear water south of the moored transport

    # Air-defence controller on the north-west headland: radar, launcher racks, a control shack.
    ax, ay = -2000, 3300   # north of the bridge on the west bank, out of rifle range of the drop
    az = ground(ax, ay)
    block("AA_Pad", (ax, ay, az + 15), (1500, 1300, 30), mats["concrete_dark"], folder="AirDefence")
    block("AA_Shack", (ax - 400, ay - 300, az + 160), (400, 300, 300), mats["concrete"], folder="AirDefence")
    block("AA_ShackStrip", (ax - 190, ay - 300, az + 250), (6, 260, 10), mats["strip_red"], folder="AirDefence")
    for k in range(4):
        block("AA_RadarLeg%d" % k, (ax + 250 + (k % 2) * 120, ay + 250 + (k // 2) * 120, az + 600), (24, 24, 1200), mats["gunmetal"], folder="AirDefence")
    block("AA_Radar", (ax + 310, ay + 310, az + 1250), (60, 520, 300), mats["gunmetal"], 35, folder="AirDefence")
    block("AA_RadarGlow", (ax + 340, ay + 290, az + 1250), (8, 420, 20), mats["strip_red"], 35, folder="AirDefence")
    for k in range(2):
        rx = ax - 200 + k * 500
        block("AA_Launcher%d" % k, (rx, ay + 350, az + 160), (320, 220, 200), mats["olive"], folder="AirDefence")
        for t in range(4):
            block("AA_Tube%d_%d" % (k, t), (rx - 90 + t * 60, ay + 350, az + 330), (40, 200, 40), mats["gunmetal"], folder="AirDefence")
    marker("Objective_AirDefence", (ax, ay, az + 20), "DV_Obj_1")
    soldier = unreal.load_class(None, "/Script/DeltaVDominion.DVSoldierCharacter")
    for i, (dx, dy) in enumerate(((-500, 300), (300, -400), (600, 200), (-100, 600), (-700, -100))):
        e = spawn(soldier, "AA_Guard_%02d" % i, (ax + dx, ay + dy, ground(ax + dx, ay + dy) + 105), rot(yaw=200), "Enemies")
        e.set_editor_property("team_id", 2)

    # The dock control key sits in the east compound's bunker; the Raven comes in to a pad south of it.
    marker("Objective_DockKey", (3000, 0, ground(3000, 0) + 20), "DV_Obj_2")
    lx, ly = 3900, -2700
    lz = ground(lx, ly)
    block("Extract_Pad", (lx, ly, lz + 15), (1400, 1400, 30), mats["concrete_dark"], folder="Harbour")
    marker("Extraction_Pad", (lx, ly, lz + 30), "DV_LZ")

    # Harbour overlook for trailers ("DVShowcase 5") and a low shot along the water ("DVShowcase 6").
    for i, (eye, target) in enumerate((((-2600, -4200, 1700), (600, 600, -300)), ((-700, -3800, -150), (300, 1800, -100)))):
        cam = spawn(unreal.CameraActor, "ShowcaseCam_%d" % (5 + i), eye, folder="Cameras")
        cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*eye), unreal.Vector(*target)), False)
        cam.tags = [unreal.Name("Showcase%d" % (5 + i))]
        setp(cam.camera_component, "field_of_view", 70.0)


def build_extras(mats, rocks, rock_mat):
    extras = B["extras"]
    if "harbour" in extras:
        build_harbour(mats)
    if "lava" in extras:
        lava = place(CHAMFER, "LavaSea", (0, 0, -260), rot(), (60000 / CHAMFER_SIZE.x, 60000 / CHAMFER_SIZE.y, 20 / CHAMFER_SIZE.z), mats["lava"], "Lava")
        for i in range(18):
            x = -5000 + i * 600
            for offset in (-2600.0, 2900.0):
                y = offset + math.sin(x / 1700.0 + offset) * 700.0
                l = spawn(unreal.PointLight, "LavaGlow_%d_%d" % (i, int(offset)), (x, y, -150), folder="Lava")
                lc = l.point_light_component
                setp(lc, "intensity_units", unreal.LightUnits.CANDELAS)
                setp(lc, "intensity", 2500.0)
                setp(lc, "light_color", unreal.Color(r=255, g=90, b=20, a=255))
                setp(lc, "attenuation_radius", 1600.0)
                setp(lc, "cast_shadows", False)
    if "gas_giant" in extras:
        # A gas giant hanging in the sky (Jupiter seen from its moons): body plus darker bands.
        sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
        cx, cy, cz, r = 900000.0, -1400000.0, 700000.0, 560000.0
        place(sphere, "GasGiant", (cx, cy, cz), rot(roll=18), (r / 50.0, r / 50.0, r / 50.0), mats["giant"], "Sky")
        for i, dz in enumerate((-0.35, -0.12, 0.08, 0.3)):
            band_r = r * math.sqrt(max(0.0, 1.0 - dz * dz)) * 1.004
            place(sphere, "GasGiantBand%d" % i, (cx, cy, cz + dz * r), rot(roll=18), (band_r / 50.0, band_r / 50.0, r * 0.07 / 50.0), mats["giant_band"], "Sky")
    if "trees" in extras:
        tree = lib.load_asset("/Game/ArchVis/SampleScene/Tree/HillTree_02")
        if tree:
            count = 0
            for i in range(600):
                x, y = random.uniform(-14000, 14000), random.uniform(-11000, 11000)
                q = math.sqrt((x / 5600.0) ** 2 + (y / 4300.0) ** 2)
                if q < 0.55 or not clear_of_gameplay(x, y) or (q < 1.0 and random.random() < 0.75):
                    continue
                if "ocean" in extras and ground(x, y) < WATER_Z + 50:
                    continue    # no trees growing out of the sea
                s = random.uniform(0.8, 1.5)
                place(tree, "Tree_%03d" % count, (x, y, ground(x, y) - 20), rot(yaw=random.uniform(0, 360)), (s, s, s * random.uniform(0.9, 1.2)), None, "Trees")
                count += 1
                if count >= 220:
                    break
            log("trees %d" % count)
    if "neon" in extras:
        # Cyberpunk mining town: rigs, stacked habitat blocks and neon signage, lit for the night.
        # Mostly sodium-amber and cold cyan work lights; magenta is an accent on a few signs, not the whole town.
        neon = [mats["sign_amber"], mats["sign_amber"], mats["sign_cyan"], mats["sign_cyan"], mats["sign_pink"]]
        windows = mats["windows_dim"]
        for i in range(26):
            ang = random.uniform(0, 2 * math.pi)
            q = random.uniform(1.05, 1.6)
            x, y = math.cos(ang) * 5600 * q, math.sin(ang) * 4300 * q
            gz = ground(x, y)
            w, d, h = random.uniform(600, 1400), random.uniform(600, 1400), random.uniform(1200, 4200)
            yaw = random.uniform(0, 90)
            block("Hab_%02d" % i, (x, y, gz + h / 2), (w, d, h), mats["concrete_dark"], yaw, folder="Town")
            for k in range(int(h // 500)):
                # Lit window bands on most floors, a neon trim every third floor.
                strip = random.choice(neon) if k % 3 == 2 else windows
                block("HabStrip_%02d_%d" % (i, k), (x, y, gz + 300 + k * 500), (w + 12, d + 12, 18), strip, yaw, folder="Town")
            if random.random() < 0.45:
                block("HabSign_%02d" % i, (x, y, gz + h + 260), (w * 0.7, 40, 380), random.choice(neon), yaw, folder="Town")
        for i in range(10):
            x, y = random.uniform(-4000, 4500), random.choice((-1, 1)) * random.uniform(2400, 3600)
            if not clear_of_gameplay(x, y):
                continue
            gz = ground(x, y)
            for k, (ox, oy) in enumerate([(-150, -150), (150, -150), (-150, 150), (150, 150)]):
                block("Rig_%d_Leg%d" % (i, k), (x + ox, y + oy, gz + 900), (30, 30, 1800), mats["gunmetal"], folder="Rigs")
            block("Rig_%d_Head" % i, (x, y, gz + 1850), (420, 420, 180), mats["gunmetal"], folder="Rigs")
            block("Rig_%d_Ring" % i, (x, y, gz + 1700), (440, 440, 20), mats["sign_amber"], folder="Rigs")
            l = spawn(unreal.PointLight, "RigLight_%d" % i, (x, y, gz + 1650), folder="Rigs")
            lc = l.point_light_component
            setp(lc, "intensity_units", unreal.LightUnits.CANDELAS)
            setp(lc, "intensity", 1600.0)
            setp(lc, "light_color", random.choice([unreal.Color(r=255, g=170, b=70, a=255), unreal.Color(r=255, g=170, b=70, a=255), unreal.Color(r=60, g=200, b=255, a=255)]))
            setp(lc, "attenuation_radius", 3500.0)
    if "city" in extras:
        # The capital's skyline beyond the hills: towers with lit window bands and aircraft beacons.
        for i in range(70):
            ang = random.uniform(-0.9, 0.9) + (math.pi if random.random() < 0.3 else 0.0)
            dist = random.uniform(16000, 28000)
            x, y = math.cos(ang) * dist, math.sin(ang) * dist
            gz = ground(x, y)
            w, d, h = random.uniform(900, 2600), random.uniform(900, 2600), random.uniform(4000, 22000)
            yaw = random.uniform(-15, 15)
            block("Tower_%02d" % i, (x, y, gz + h / 2), (w, d, h), mats["concrete_dark"] if "harbour" in extras else mats["concrete"], yaw, folder="City")
            for k in range(int(h // 900)):
                block("TowerWin_%02d_%d" % (i, k), (x, y, gz + 450 + k * 900), (w + 10, d + 10, 120), mats["windows_dim"] if "harbour" in extras else mats["windows"], yaw, folder="City")
            block("TowerBeacon_%02d" % i, (x, y, gz + h + 60), (80, 80, 80), mats["strip_red"], folder="City")

    if "ice_spires" in extras:
        # Blue ice: spires and seracs leaning out of the snow, glassy and pale, taller toward the rim.
        ice = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_GlacierIce", (0.42, 0.62, 0.8), metallic=0.0, roughness=0.12)
        n = 0
        for i in range(400):
            ang = random.uniform(0, 2 * math.pi)
            q = random.uniform(0.35, 1.9)
            x, y = math.cos(ang) * 5600 * q, math.sin(ang) * 4300 * q
            if not clear_of_gameplay(x, y):
                continue
            h = random.uniform(2.0, 6.0) * (0.6 + q)
            w = random.uniform(0.8, 1.8)
            place(random.choice(rocks), "IceSpire_%03d" % n, (x, y, ground(x, y) - 40 * h), rot(random.uniform(-14, 14), random.uniform(0, 360), random.uniform(-14, 14)),
                  (w, w * random.uniform(0.6, 1.0), h), ice, "Ice")
            n += 1
            if n >= 140:
                break
        log("ice spires %d" % n)
    if "crystals" in extras:
        build_crystals(mats)
    if "jungle" in extras:
        build_jungle(mats, rocks, rock_mat)
    if "ocean" in extras:
        build_ocean(mats)
    if "mine" in extras:
        build_mine(mats, rocks, rock_mat)
    if "snow" in extras:
        # Frost drifts banked against the rocks: low pale mounds scattered over the arena and the slopes.
        snow = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Frost", (0.62, 0.64, 0.7), roughness=0.55)
        n = 0
        for i in range(260):
            x, y = random.uniform(-6500, 6500), random.uniform(-5000, 5000)
            if not clear_of_gameplay(x, y) or (x / 5600.0) ** 2 + (y / 4300.0) ** 2 > 1.1:
                continue    # drifts settle on the flat floor of the basin, not on the steep rim
            s = random.uniform(0.6, 2.2)
            place(random.choice(rocks), "Frost_%03d" % n, (x, y, ground(x, y) - 25 * s), rot(yaw=random.uniform(0, 360)),
                  (s * 1.6, s * 1.3, s * 0.25), snow, "Frost")
            n += 1
    if "debris" in extras:
        # Boulders of the ring drifting overhead, some close enough to throw shadows across the field.
        for i in range(70):
            ang = random.uniform(0, 2 * math.pi)
            dist = random.uniform(4000, 40000)
            x, y, z = math.cos(ang) * dist, math.sin(ang) * dist, random.uniform(3500, 26000)
            s = random.uniform(3.0, 22.0) * (dist / 20000.0 + 0.3)
            place(random.choice(rocks), "Drifter_%02d" % i, (x, y, z), rot(random.uniform(0, 360), random.uniform(0, 360), random.uniform(0, 360)),
                  (s, s * random.uniform(0.6, 1.2), s * random.uniform(0.6, 1.1)), rock_mat, "Sky")
    if "ring_sky" in extras:
        # The debris ring as a pale arch across the black sky, built from hundreds of chips in one band.
        chip = lib.load_asset("/Engine/BasicShapes/Cube")
        ring_mat = glow("MI_RingDust", (0.75, 0.7, 0.62), 0.9)
        for i in range(420):
            a = math.radians(-70 + 140 * i / 420.0 + random.uniform(-0.2, 0.2))
            r = 1600000.0 + random.uniform(-60000, 60000)
            x, z = math.cos(a) * r, math.sin(a) * r * 0.55 + 250000
            if z < 20000:
                continue
            s = random.uniform(80, 340)
            place(chip, "RingChip_%03d" % i, (x, random.uniform(-90000, 90000) + 900000, z), rot(random.uniform(0, 90), random.uniform(0, 90), 0),
                  (s, s, s * 0.3), ring_mat, "Sky")
    if "sisters" in extras:
        # TRAPPIST-1's other worlds sit huge and close in the sky.
        sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
        worlds = [((700000, 1100000, 520000), 260000, (0.55, 0.32, 0.28), "MI_Sister_F"),
                  ((-500000, 1400000, 760000), 180000, (0.35, 0.45, 0.62), "MI_Sister_D"),
                  ((1500000, 300000, 980000), 120000, (0.6, 0.55, 0.5), "MI_Sister_G")]
        for i, (c, r, col, name) in enumerate(worlds):
            place(sphere, "Sister_%d" % i, c, rot(roll=random.uniform(0, 30)), (r / 50.0, r / 50.0, r / 50.0), glow(name, col, 1.6), "Sky")
    if "lab" in extras:
        build_lab(mats)
    if "ark" in extras:
        build_ark(mats)
    if "grass" in extras:
        # Undergrowth: the hill tree at shrub scale, clumped, so the valley floor has thickets to hide in.
        tree = lib.load_asset("/Game/ArchVis/SampleScene/Tree/HillTree_02")
        n = 0
        for i in range(1200):
            x, y = random.uniform(-7500, 7500), random.uniform(-6000, 6000)
            if not clear_of_gameplay(x, y) or random.random() < 0.35:
                continue
            for k in range(random.randint(2, 4)):
                gx, gy = x + random.uniform(-250, 250), y + random.uniform(-250, 250)
                sc = random.uniform(0.09, 0.2)
                place(tree, "Shrub_%04d" % n, (gx, gy, ground(gx, gy) - 10), rot(yaw=random.uniform(0, 360)), (sc * 1.4, sc * 1.4, sc), None, "Undergrowth")
                n += 1
            if n > 520:
                break
        log("shrubs %d" % n)



# --------------------------------------------------------------------------------------------
# New worlds: mining yards, Morrow Station, the colony ark
# --------------------------------------------------------------------------------------------

def headframe(label, x, y, yaw, mats, h=2600.0):
    """A pithead: four legs, cross braces, a sheave wheel and a winding house."""
    gz = ground(x, y)
    for k, (ox, oy) in enumerate([(-260, -260), (260, -260), (-260, 260), (260, 260)]):
        block("%s_Leg%d" % (label, k), (x + ox * 0.7, y + oy * 0.7, gz + h / 2), (40, 40, h), mats["rust"], yaw, folder="Mine")
    for z in range(400, int(h), 450):
        block("%s_Brace%d" % (label, z), (x, y, gz + z), (420, 420, 18), mats["gunmetal"], yaw, folder="Mine")
        block("%s_X%d" % (label, z), (x, y, gz + z + 220), (560, 14, 14), mats["rust"], yaw + 45, folder="Mine")
    block(label + "_Wheel", (x, y, gz + h + 160), (40, 360, 360), mats["gunmetal"], yaw, folder="Mine")
    block(label + "_Hub", (x, y, gz + h + 160), (70, 60, 60), mats["hazard"], yaw, folder="Mine")
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    block(label + "_House", (x - c * 900, y - s * 900, gz + 300), (700, 520, 600), mats["concrete_dark"], yaw, folder="Mine")
    block(label + "_HouseRoof", (x - c * 900, y - s * 900, gz + 630), (760, 580, 50), mats["rust"], yaw, folder="Mine")
    block(label + "_HouseWin", (x - c * 900 + c * 352, y - s * 900 + s * 352, gz + 380), (8, 380, 60), mats["windows_dim"], yaw, folder="Mine")
    block(label + "_Beacon", (x, y, gz + h + 380), (40, 40, 40), mats["strip_red"], folder="Mine")


def conveyor(label, a, b, z0, z1, mats):
    """An inclined belt gantry from a to b, with a trestle under every segment."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    steps = max(2, int(length // 600))
    seg = length / steps
    pitch = math.degrees(math.atan2(z1 - z0, length))
    for i in range(steps):
        t = (i + 0.5) / steps
        cx, cy = a[0] + dx * t, a[1] + dy * t
        gz = ground(cx, cy)
        z = gz + z0 + (z1 - z0) * t
        place(CHAMFER, "%s_Belt%d" % (label, i), (cx, cy, z), rot(pitch=pitch, yaw=yaw), (seg / CHAMFER_SIZE.x, 140 / CHAMFER_SIZE.y, 30 / CHAMFER_SIZE.z), mats["gunmetal"], "Mine")
        place(CHAMFER, "%s_Ore%d" % (label, i), (cx, cy, z + 26), rot(pitch=pitch, yaw=yaw), (seg * 0.95 / CHAMFER_SIZE.x, 90 / CHAMFER_SIZE.y, 18 / CHAMFER_SIZE.z), mats["rust"], "Mine")
        block("%s_Trestle%d" % (label, i), (cx, cy, gz + (z - gz) / 2), (30, 160, max(z - gz, 40)), mats["rust"], yaw, folder="Mine")


def build_mine(mats, rocks, rock_mat):
    """Mining yards around the arena: pitheads, belt gantries, ore heaps, a rail spur and lit work lamps."""
    for i, (x, y, yaw) in enumerate([(-1800, 3300, 200), (1800, -3400, 20), (6200, -1200, 250), (-5600, -3400, 60)]):
        if i < 2 or clear_of_gameplay(x, y):
            headframe("Pithead_%d" % i, x, y, yaw, mats)
    conveyor("Belt_A", (-1800, 3000), (-200, 2100), 300, 900, mats)
    conveyor("Belt_B", (1800, -3100), (300, -2000), 300, 900, mats)
    ore = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_OreHeap", (0.16, 0.08, 0.05), roughness=1.0)
    for i, (x, y) in enumerate([(-100, 2000), (400, -1900), (-2600, 3600), (2600, -3600), (4300, 2900), (-4700, -3100)]):
        s = random.uniform(2.2, 3.4)
        place(random.choice(rocks), "OreHeap_%d" % i, (x, y, ground(x, y) - 60 * s), rot(yaw=random.uniform(0, 360)), (s * 1.6, s * 1.6, s * 0.55), ore, "Mine")
    # A rail spur with ore carts across the north of the arena.
    for i in range(36):
        x = -5200 + i * 300
        y = 3900 + math.sin(x / 2600.0) * 400
        gz = ground(x, y)
        block("Sleeper_%02d" % i, (x, y, gz + 8), (60, 300, 16), mats["wood"], folder="Rail")
        if i % 9 == 4:
            block("OreCart_%02d" % i, (x, y, gz + 120), (260, 180, 150), mats["rust"], folder="Rail")
            block("OreCartLoad_%02d" % i, (x, y, gz + 205), (230, 150, 40), ore, folder="Rail")
    for side in (-110, 110):
        for i in range(12):
            xm = -5200 + i * 900 + 450
            y = 3900 + math.sin(xm / 2600.0) * 400 + side
            block("Rail_%d_%02d" % (side, i), (xm, y, ground(xm, y) + 22), (900, 12, 14), mats["gunmetal"], folder="Rail")
    # Work lamps on poles: pools of sodium-amber light.
    for i, (x, y) in enumerate([(-900, 2600), (900, -2600), (-3000, 3500), (3000, -3500), (200, 3900), (-2000, -3000)]):
        gz = ground(x, y)
        block("WorkLamp_%d_Pole" % i, (x, y, gz + 450), (20, 20, 900), mats["gunmetal"], folder="Lights")
        block("WorkLamp_%d_Head" % i, (x, y, gz + 900), (80, 80, 30), mats["lamp"], folder="Lights")
        town_light("WorkLamp_%d" % i, (x, y, gz + 860), (255, 175, 90), 2200.0, 2600.0)


def build_lab(mats):
    """Morrow Station: linked research pods on stilts, a comms dish, lit bands."""
    white = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_LabWhite", (0.7, 0.72, 0.74), roughness=0.35)
    pods = [(-500, 2600), (700, 3200), (1900, 2500), (-1500, -2900), (0, -3300)]
    for i, (x, y) in enumerate(pods):
        gz = ground(x, y)
        for k, (ox, oy) in enumerate([(-350, -350), (350, -350), (-350, 350), (350, 350)]):
            block("Pod_%d_Stilt%d" % (i, k), (x + ox, y + oy, gz + 150), (40, 40, 300), mats["gunmetal"], folder="Station")
        block("Pod_%d" % i, (x, y, gz + 500), (1000, 1000, 400), white, 45 * (i % 2), folder="Station")
        block("Pod_%d_Band" % i, (x, y, gz + 520), (1012, 1012, 40), mats["strip_cyan"], 45 * (i % 2), folder="Station")
        block("Pod_%d_Roof" % i, (x, y, gz + 720), (800, 800, 60), mats["gunmetal"], 45 * (i % 2), folder="Station")
        town_light("PodLight_%d" % i, (x, y, gz + 900), (140, 220, 255), 1500.0, 2200.0)
    for i in range(len(pods) - 1):
        (x0, y0), (x1, y1) = pods[i], pods[i + 1]
        if math.hypot(x1 - x0, y1 - y0) > 2500:
            continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        block("Corridor_%d" % i, (cx, cy, ground(cx, cy) + 480), (math.hypot(x1 - x0, y1 - y0) - 900, 240, 220), white, yaw, folder="Station")
    dx, dy = 2400, 3300
    gz = ground(dx, dy)
    block("Dish_Mast", (dx, dy, gz + 700), (80, 80, 1400), mats["gunmetal"], folder="Station")
    block("Dish", (dx, dy, gz + 1500), (90, 900, 900), white, 30, folder="Station")
    block("Dish_Feed", (dx - 260, dy - 150, gz + 1500), (300, 30, 30), mats["strip_red"], 30, folder="Station")


def build_ark(mats):
    """The colony ark: broken hull sections strewn down the furrow, ribs open to the sky, a lit bridge section."""
    hull = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_ArkHull", (0.34, 0.35, 0.36), metallic=0.8, roughness=0.45)
    scorch = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_ArkScorch", (0.03, 0.028, 0.025), metallic=0.3, roughness=0.8)
    yaw = math.degrees(math.atan2(0.6, 0.8))
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for i, (along, h, w, length, tilt) in enumerate([(-5200, 2400, 1400, 1700, 14), (-3300, 1800, 1500, 1200, -9), (-1500, 1200, 1300, 900, 22)]):
        x, y = 600.0 + c * along, 2600.0 + s * along
        if not clear_of_gameplay(x, y):
            continue
        gz = ground(x, y)
        place(CHAMFER, "ArkHull_%d" % i, (x, y, gz + h * 0.45), rot(roll=tilt, yaw=yaw), (length / CHAMFER_SIZE.x, w / CHAMFER_SIZE.y, h / CHAMFER_SIZE.z), hull, "Ark")
        place(CHAMFER, "ArkScorch_%d" % i, (x - c * length * 0.48, y - s * length * 0.48, gz + h * 0.45), rot(roll=tilt, yaw=yaw), (60 / CHAMFER_SIZE.x, w * 1.02 / CHAMFER_SIZE.y, h * 1.02 / CHAMFER_SIZE.z), scorch, "Ark")
        for k in range(5):
            ox = (k - 2) * length * 0.18
            block("ArkRib_%d_%d" % (i, k), (x + c * ox, y + s * ox, gz + h * 0.95), (60, w * 1.06, 80), mats["gunmetal"], yaw, folder="Ark")
        for k in range(6):
            ox = (k - 2.5) * length * 0.15
            block("ArkPort_%d_%d" % (i, k), (x + c * ox - s * w * 0.51, y + s * ox + c * w * 0.51, gz + h * 0.55), (90, 10, 70), mats["windows_dim"], yaw, folder="Ark")
    # The bridge broke off in the valley: a lit wedge the fight goes round.
    bx, by = 600.0 + c * 600, 2600.0 + s * 600
    gz = ground(bx, by)
    place(CHAMFER, "ArkBridge", (bx, by, gz + 420), rot(pitch=-8, yaw=yaw + 12), (1600 / CHAMFER_SIZE.x, 1000 / CHAMFER_SIZE.y, 800 / CHAMFER_SIZE.z), hull, "Ark")
    block("ArkBridge_Glass", (bx + c * 800, by + s * 800, gz + 560), (30, 800, 160), mats["strip_cyan"], yaw + 12, folder="Ark")
    town_light("ArkBridge_Light", (bx + c * 950, by + s * 950, gz + 560), (120, 210, 255), 2500.0, 3000.0)
    for i in range(14):
        along = random.uniform(-6000, 1500)
        side = random.uniform(-1600, 1600)
        x, y = 600.0 + c * along - s * side, 2600.0 + s * along + c * side
        if not clear_of_gameplay(x, y):
            continue
        sz = random.uniform(150, 600)
        block("ArkDebris_%02d" % i, (x, y, ground(x, y) + sz * 0.3), (sz * 1.6, sz, sz * 0.6), random.choice([hull, scorch, mats["gunmetal"]]), random.uniform(0, 360), folder="Ark")

def build_jungle(mats, rocks, rock_mat):
    """Jungle: giant trees closing over the arena, hanging vines, and the drowned temple city the fight goes through."""
    tree = lib.load_asset("/Game/ArchVis/SampleScene/Tree/HillTree_02")
    moss = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_TempleMoss", (0.16, 0.2, 0.12), roughness=0.95)
    stone = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_TempleStone", (0.28, 0.27, 0.22), roughness=0.9)
    vine = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Vine", (0.05, 0.1, 0.03), roughness=0.9)
    cyl = lib.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder")
    n = 0
    for i in range(2000):
        x, y = random.uniform(-9000, 9000), random.uniform(-7000, 7000)
        if not clear_of_gameplay(x, y):
            continue
        s = random.uniform(1.6, 2.8)
        place(tree, "Giant_%03d" % n, (x, y, ground(x, y) - 30), rot(yaw=random.uniform(0, 360)), (s, s, s * random.uniform(1.0, 1.3)), None, "Canopy")
        if n % 3 == 0:
            for k in range(random.randint(2, 4)):
                vx, vy = x + random.uniform(-250, 250), y + random.uniform(-250, 250)
                vl = random.uniform(300, 900)
                place(cyl, "Vine_%03d_%d" % (n, k), (vx, vy, ground(vx, vy) + 1500 * s / 2.2 - vl), rot(), (0.03, 0.03, vl / 100.0), vine, "Canopy")
        n += 1
        if n >= 320:
            break
    # The temple city: a stepped pyramid north of the line of advance, broken colonnades, fallen idol heads.
    px, py = 400, 2600
    gz = ground(px, py)
    for k in range(5):
        w = 2200 - k * 380
        block("Pyramid_Step%d" % k, (px, py, gz + 120 + k * 240), (w, w, 240), stone if k % 2 else moss, folder="Temple")
    block("Pyramid_Shrine", (px, py, gz + 1420), (420, 420, 320), stone, folder="Temple")
    block("Pyramid_Stair", (px, py - 1000, gz + 500), (360, 600, 900), moss, 0, folder="Temple")
    town_light("Pyramid_Fire", (px, py, gz + 1700), (255, 170, 80), 1500.0, 2400.0)
    for i in range(16):
        cx, cy = -2600 + i * 360, -2300 + math.sin(i * 0.7) * 200
        if not clear_of_gameplay(cx, cy):
            continue
        h = random.choice([600, 600, 420, 250])
        place(cyl, "Column_%02d" % i, (cx, cy, ground(cx, cy)), rot(pitch=random.uniform(-6, 6), roll=random.uniform(-6, 6)), (0.9, 0.9, h / 100.0), stone, "Temple")
    for i in range(4):
        hx, hy = random.uniform(-3000, 2000), random.uniform(-3500, -2600)
        if clear_of_gameplay(hx, hy):
            block("IdolHead_%d" % i, (hx, hy, ground(hx, hy) + 160), (380, 340, 360), moss, random.uniform(0, 360), folder="Temple")
    log("jungle trees %d" % n)


def build_ocean(mats):
    """Ocean world: sea to every horizon, piers off the islands, buoys, and a broken tanker on the reef."""
    water = place(lib.load_asset("/Engine/BasicShapes/Plane"), "Ocean", (0, 0, WATER_Z), rot(), (6000.0, 6000.0, 1.0), make_water_material(), "Ocean")
    wc = water.static_mesh_component
    wc.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    wc.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    wc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
    water.tags = [unreal.Name("DV_Water")]
    for i, (x, y, yaw) in enumerate(((-3300, -1700, 90), (2300, 2200, 80), (-600, 1500, 100))):
        gz = max(ground(x, y), WATER_Z)
        block("Pier_%d" % i, (x, y, WATER_Z + 150), (1200, 260, 40), mats["wood"], yaw, folder="Ocean")
        for k in range(5):
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            block("PierPost_%d_%d" % (i, k), (x + c * (-500 + k * 250), y + s * (-500 + k * 250), WATER_Z - 100), (30, 30, 520), mats["wood"], folder="Ocean")
    for i in range(10):
        a = 2 * math.pi * i / 10
        x, y = math.cos(a) * 8500, math.sin(a) * 6500
        block("Buoy_%d" % i, (x, y, WATER_Z + 40), (80, 80, 120), mats["hazard"], folder="Ocean")
        town_light("BuoyLight_%d" % i, (x, y, WATER_Z + 160), (255, 60, 40), 500.0, 900.0)
    # The tanker that went onto the reef when CINDER took the shipping lanes: two halves, listing, rust streaked.
    for k, (ox, pitch, roll) in enumerate(((0, -4, 12), (5200, 6, -18))):
        place(CHAMFER, "Tanker_%d" % k, (-2000 + ox, 9000, WATER_Z + 300), rot(pitch=pitch, yaw=8, roll=roll),
              (4800 / CHAMFER_SIZE.x, 1100 / CHAMFER_SIZE.y, 1300 / CHAMFER_SIZE.z), mats["rust"], "Ocean")
    block("Tanker_Bridge", (-3800, 9100, WATER_Z + 1350), (700, 900, 900), mats["concrete"], 8, folder="Ocean")
    town_light("Tanker_Fire", (600, 9000, WATER_Z + 1000), (255, 120, 40), 4000.0, 3000.0)
    boat = unreal.load_class(None, "/Script/DeltaVDominion.DVBoat")
    spawn(boat, "Marlin", (-3300, -2400, WATER_Z + 60), rot(yaw=60), "Vehicles")


def build_crystals(mats):
    """Crystal fields: clusters of glowing prisms growing out of the rock, a few giant spires, pools of coloured light."""
    prism = lib.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder")
    b = prism.get_bounds()
    pw, ph = b.box_extent.x * 2, b.box_extent.z * 2
    palette = [glow("MI_Crystal_Teal_V3", (0.1, 0.9, 0.8), 0.18), glow("MI_Crystal_Violet_V3", (0.6, 0.2, 1.0), 0.22),
               glow("MI_Crystal_Rose_V3", (1.0, 0.35, 0.7), 0.16)]
    colors = [(40, 230, 210), (150, 60, 255), (255, 90, 180)]
    n = 0
    for c in range(70):
        ang = random.uniform(0, 2 * math.pi)
        q = random.uniform(0.3, 1.8)
        cx, cy = math.cos(ang) * 5600 * q, math.sin(ang) * 4300 * q
        if not clear_of_gameplay(cx, cy):
            continue
        k = random.randrange(3)
        scale = random.uniform(0.6, 1.6) * (0.7 + q * 0.6)
        for j in range(random.randint(4, 9)):
            x, y = cx + random.uniform(-260, 260) * scale, cy + random.uniform(-260, 260) * scale
            h = random.uniform(150, 700) * scale
            w = h * random.uniform(0.12, 0.22)
            place(prism, "Crystal_%03d_%d" % (c, j), (x, y, ground(x, y) - h * 0.1),
                  rot(random.uniform(-35, 35), random.uniform(0, 360), random.uniform(-35, 35)), (w / pw, w / pw, h / ph), palette[k], "Crystals")
            n += 1
        if c % 2 == 0:
            town_light("CrystalGlow_%02d" % c, (cx, cy, ground(cx, cy) + 250 * scale), colors[k], 350.0, 1400.0 * scale)
    # Giant spires on the rim, visible from anywhere: the landmarks of the world.
    for i in range(9):
        ang = 2 * math.pi * i / 9 + random.uniform(-0.2, 0.2)
        x, y = math.cos(ang) * 5600 * random.uniform(1.4, 2.2), math.sin(ang) * 4300 * random.uniform(1.4, 2.2)
        h = random.uniform(4000, 9000)
        w = h * 0.12
        place(prism, "CrystalSpire_%d" % i, (x, y, ground(x, y) - 200), rot(random.uniform(-12, 12), random.uniform(0, 360), random.uniform(-12, 12)),
              (w / pw, w / pw, h / ph), palette[i % 3], "Crystals")
    log("crystals %d" % n)


def build_vignettes(mats):
    """Story in the set dressing: small scenes that say what happened here before the squad landed. A crashed Raven,
    a line of dead war-frames, a refugee camp, a field memorial, a supply dump, a toppled relay mast."""
    cone = lib.load_asset("/Engine/BasicShapes/Cone")
    sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
    tent = tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_TentCanvas", (0.42, 0.38, 0.28), roughness=0.95)
    scorch = tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Scorch", (0.025, 0.022, 0.02), metallic=0.2, roughness=0.9)
    spots = []
    for i in range(400):
        ang = random.uniform(0, 2 * math.pi)
        q = random.uniform(0.45, 1.0)
        x, y = math.cos(ang) * 5600 * q, math.sin(ang) * 4300 * q
        if clear_of_gameplay(x, y) and all((x - a) ** 2 + (y - b) ** 2 > 1800 ** 2 for a, b in spots):
            spots.append((x, y))
        if len(spots) >= 6:
            break
    scenes = ["raven", "frames", "camp", "memorial", "dump", "mast"]
    random.shuffle(scenes)
    for (x, y), scene in zip(spots, scenes):
        gz = ground(x, y)
        yaw = random.uniform(0, 360)
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        def at(fx, fy):
            return x + c * fx - sn * fy, y + sn * fx + c * fy
        tag = "Story_%s" % scene
        if scene == "raven":
            # A Raven came down hard: the hull nose-first in a furrow, a wing torn off, scorch and a guttering fire.
            block(tag + "_Scorch", (x, y, gz + 2), (1300, 700, 6), scorch, yaw, folder="Story")
            hull = place(CHAMFER, tag + "_Hull", (x, y, gz + 130), rot(pitch=-12, yaw=yaw, roll=18), (900 / CHAMFER_SIZE.x, 300 / CHAMFER_SIZE.y, 220 / CHAMFER_SIZE.z), mats["gunmetal"], "Story")
            wx, wy = at(350, 520)
            place(CHAMFER, tag + "_Wing", (wx, wy, ground(wx, wy) + 30), rot(pitch=5, yaw=yaw + 35, roll=-10), (500 / CHAMFER_SIZE.x, 160 / CHAMFER_SIZE.y, 25 / CHAMFER_SIZE.z), mats["gunmetal"], "Story")
            tx, ty = at(-520, 0)
            block(tag + "_Tail", (tx, ty, ground(tx, ty) + 260), (160, 30, 260), mats["gunmetal"], yaw, folder="Story")
            block(tag + "_Stripe", (tx, ty, ground(tx, ty) + 300), (162, 32, 30), mats["strip_cyan"], yaw, folder="Story")
            fx, fy = at(250, -60)
            town_light(tag + "_Fire", (fx, fy, ground(fx, fy) + 120), (255, 120, 40), 1800.0, 900.0)
            block(tag + "_Embers", (fx, fy, ground(fx, fy) + 15), (120, 120, 20), mats["ember"], yaw, folder="Story")
        elif scene == "frames":
            # Three war-frames where an Accord patrol stopped them: face-down, optics dark.
            for k in range(3):
                fx, fy = at(-300 + k * 300, random.uniform(-120, 120))
                g = ground(fx, fy)
                block(tag + "_Torso%d" % k, (fx, fy, g + 22), (70, 45, 40), mats["gunmetal"], yaw + random.uniform(-40, 40), folder="Story")
                block(tag + "_Head%d" % k, (fx + 50 * c, fy + 50 * sn, g + 15), (28, 24, 24), mats["gunmetal"], yaw + random.uniform(-60, 60), folder="Story")
                block(tag + "_Leg%d" % k, (fx - 60 * c, fy - 60 * sn, g + 10), (80, 16, 16), mats["gunmetal"], yaw + random.uniform(-30, 30), folder="Story")
            jx, jy = at(0, -350)
            jersey(tag + "_Barrier", jx, jy, yaw, mats)
        elif scene == "camp":
            # Colonists sheltered here: tents round a fire, crates of water, a washing line between two poles.
            for k in range(3):
                a = math.radians(yaw + k * 120)
                tx, ty = x + math.cos(a) * 380, y + math.sin(a) * 380
                place(cone, tag + "_Tent%d" % k, (tx, ty, ground(tx, ty)), rot(yaw=random.uniform(0, 360)), (2.6, 2.6, 1.9), tent, "Story")
            town_light(tag + "_Campfire", (x, y, gz + 60), (255, 150, 70), 1200.0, 1000.0)
            block(tag + "_Firepit", (x, y, gz + 8), (90, 90, 16), mats["ember"], 0, folder="Story")
            for k in range(4):
                cx, cy = at(-150 + k * 70, 240)
                block(tag + "_Crate%d" % k, (cx, cy, ground(cx, cy) + 30), (60, 50, 60), mats["wood"], yaw + random.uniform(-10, 10), folder="Story")
            for side in (-1, 1):
                px, py = at(side * 300, -280)
                block(tag + "_Pole%d" % side, (px, py, ground(px, py) + 110), (8, 8, 220), mats["wood"], 0, folder="Story")
            lx, ly = at(0, -280)
            block(tag + "_Line", (lx, ly, gz + 200), (600, 2, 2), mats["wood"], yaw, folder="Story")
            for k in range(4):
                cx, cy = at(-180 + k * 120, -280)
                block(tag + "_Cloth%d" % k, (cx, cy, gz + 170), (60, 4, 60), random.choice([mats["canvas_red"], mats["canvas_teal"], mats["canvas_sand"]]), yaw, folder="Story")
        elif scene == "memorial":
            # The squad that held here before you: a cairn, rifles planted barrel-down, helmets on the stocks.
            block(tag + "_Cairn", (x, y, gz + 40), (160, 160, 80), mats["concrete"], yaw, folder="Story")
            for k in range(3):
                rx, ry = at(-110 + k * 110, 140)
                block(tag + "_Rifle%d" % k, (rx, ry, ground(rx, ry) + 55), (8, 6, 110), mats["gunmetal"], yaw, folder="Story")
                place(sphere, tag + "_Helmet%d" % k, (rx, ry, ground(rx, ry) + 118), rot(), (0.27, 0.25, 0.22), mats["olive"], "Story")
            town_light(tag + "_Candle", (x, y, gz + 100), (255, 190, 120), 300.0, 400.0)
        elif scene == "dump":
            # An Accord supply dump, half-looted: stacked crates under a tarp, hazard-striped fuel drums.
            for k in range(6):
                cx, cy = at(-200 + (k % 3) * 130, -60 + (k // 3) * 130)
                stack = random.randint(1, 2)
                for h in range(stack):
                    block(tag + "_Crate%d_%d" % (k, h), (cx, cy, ground(cx, cy) + 50 + h * 100), (110, 110, 100), mats["olive"], yaw + random.uniform(-6, 6), folder="Story")
            block(tag + "_Tarp", (x - 70 * c, y - 70 * sn, gz + 230), (480, 340, 8), mats["canvas_sand"], yaw, folder="Story")
            for k in range(4):
                dx, dy = at(260, -120 + k * 80)
                place(lib.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder"), tag + "_Drum%d" % k, (dx, dy, ground(dx, dy)), rot(), (0.6, 0.6, 0.9), mats["hazard"], "Story")
        elif scene == "mast":
            # CINDER's relay mast, cut down: the lattice lying across the ground, its red beacon still blinking.
            for k in range(8):
                mx, my = at(-700 + k * 200, 0)
                block(tag + "_Seg%d" % k, (mx, my, ground(mx, my) + 30), (200, 60, 60), mats["gunmetal"], yaw, folder="Story")
            bx, by = at(-700, 0)
            block(tag + "_Base", (bx, by, ground(bx, by) + 60), (160, 160, 120), mats["concrete_dark"], yaw, folder="Story")
            ex, ey = at(900, 0)
            block(tag + "_Beacon", (ex, ey, ground(ex, ey) + 30), (40, 40, 40), mats["strip_red"], yaw, folder="Story")
            town_light(tag + "_BeaconLight", (ex, ey, ground(ex, ey) + 60), (255, 40, 30), 600.0, 700.0)
    log("story vignettes %d" % min(len(spots), len(scenes)))


def build_horizon(rocks, rock_mat):
    """Close every horizon: ranges of mountains kilometres out, and stars on worlds without an atmosphere or at night,
    so no view ever ends in empty void."""
    verge = "verge" in B["extras"]
    harbour = "harbour" in B["extras"]
    if not verge:
        # Three rings of ranges: near foothills, a main range, and a far range that aerial perspective turns blue.
        for ring, (r0, r1, h0, h1, count) in enumerate(((330000, 420000, 40000, 90000, 30), (480000, 620000, 80000, 170000, 28),
                                                         (750000, 950000, 140000, 280000, 24))):
            for i in range(count):
                a = 2 * math.pi * (i + random.uniform(-0.35, 0.35)) / count
                if harbour and (abs(math.cos(a)) < 0.25 and ring < 2):
                    continue    # keep the strait's mouths open to the sea at both ends
                r = random.uniform(r0, r1)
                h = random.uniform(h0, h1)
                w = h * random.uniform(1.4, 2.6)
                x, y = math.cos(a) * r, math.sin(a) * r
                place(random.choice(rocks), "Range_%d_%02d" % (ring, i), (x, y, -h * 0.25), rot(yaw=random.uniform(0, 360)),
                      (w / 100.0, w * random.uniform(0.7, 1.0) / 100.0, h / 60.0), rock_mat, "Horizon")
    else:
        # The Verge: the megacity runs on past the lake in every direction, lit blocks fading into the haze.
        windows = lib.load_asset(SHARED + "/Materials/MI_Windows_Dim")
        tower = lib.load_asset(SHARED + "/Materials/MI_TowerDark")
        for i in range(140):
            a = random.uniform(0, 2 * math.pi)
            r = random.uniform(30000, 160000)
            x, y = math.cos(a) * r, math.sin(a) * r
            w, d, h = random.uniform(1500, 5000), random.uniform(1500, 5000), random.uniform(6000, 42000)
            block("FarTower_%03d" % i, (x, y, h / 2 - 1500), (w, d, h), tower, random.uniform(0, 90), folder="Horizon")
            for k in range(int(h // 2500)):
                block("FarTowerWin_%03d_%d" % (i, k), (x, y, k * 2500 - 300), (w + 20, d + 20, 260), windows, 0, folder="Horizon")
    if not B["atmosphere"] or verge or B["sun_lux"] < 2.0:
        sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
        stars = place(sphere, "StarSky", (0, 0, 0), rot(), (50000.0, 50000.0, 50000.0), make_star_material(), "Sky")
        smc = stars.static_mesh_component
        smc.set_editor_property("cast_shadow", False)
        smc.set_collision_profile_name("NoCollision")    # a solid sky would push every spawn outside it
        smc.set_editor_property("generate_overlap_events", False)

def build_scatter(rocks, rock_mat):
    """Ground clutter, placed by ADVScatter when the level starts: gravel, stones and (on green worlds) undergrowth."""
    cls = unreal.load_class(None, "/Script/DeltaVDominion.DVScatter")
    if not cls or "verge" in B["extras"]:
        return
    layers = [("Gravel", rocks[0], rock_mat, 9000, 0.03, 0.14, 0.55, 3.0, 0.55, True),
              ("Stones", rocks[1], rock_mat, 1600, 0.14, 0.55, 0.7, 2.2, 0.65, True),
              ("Scree", rocks[2], rock_mat, 2500, 0.05, 0.3, 0.5, 2.0, 0.85, True)]
    if "trees" in B["extras"] or "vale" in B["extras"]:
        tree = lib.load_asset("/Game/ArchVis/SampleScene/Tree/HillTree_02")
        layers.append(("Undergrowth", tree, None, 700, 0.07, 0.16, 1.0, 1.5, 0.7, True))
    if look()["grass"]:
        # Grass (v0.40): blade clumps everywhere the ground is flat enough, thick in meadows, thin on the paths.
        layers.append(("Grass", make_grass_mesh(), make_grass_material(), 26000, 0.9, 1.7, 1.0, 1.1, 0.7, True))
    for i, (name, mesh, mat, count, lo, hi, flat, bias, clump, shadow) in enumerate(layers):
        a = spawn(cls, "Scatter_" + name, (0, 0, 0), folder="Scatter")
        a.set_editor_property("mesh", mesh)
        if mat:
            a.set_editor_property("material", mat)
        a.set_editor_property("count", count)
        a.set_editor_property("extent", unreal.Vector2D(7000.0, 5600.0))
        a.set_editor_property("min_scale", lo)
        a.set_editor_property("max_scale", hi)
        a.set_editor_property("flatten", flat)
        a.set_editor_property("size_bias", bias)
        a.set_editor_property("clump", clump)
        a.set_editor_property("sink", 0.05 if (mat is None or name == "Grass") else 0.3)
        if name == "Grass":
            a.set_editor_property("min_normal_z", 0.8)
        a.set_editor_property("cast_shadow", shadow)
        a.set_editor_property("seed", B["seed"] * 10 + i)


# --------------------------------------------------------------------------------------------
# Rook's Rest (hub town)
# --------------------------------------------------------------------------------------------

def town_light(label, loc, color, candelas, radius):
    l = spawn(unreal.PointLight, label, loc, folder="Lights")
    lc = l.point_light_component
    setp(lc, "intensity_units", unreal.LightUnits.CANDELAS)
    setp(lc, "intensity", candelas)
    setp(lc, "light_color", unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    setp(lc, "attenuation_radius", radius)
    setp(lc, "cast_shadows", False)
    return l


def townsperson(label, loc, yaw, name, trade, wanders=True, radius=1400.0):
    folk = spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVTownsfolk"), label, loc, rot(yaw=yaw), "Townsfolk")
    folk.set_editor_property("display_name", name)
    folk.set_editor_property("trade", trade)
    folk.set_editor_property("wanders", wanders)
    folk.set_editor_property("wander_radius", radius)
    return folk


def stall(i, x, y, facing, canvas, mats, vendor):
    """A market stall facing the street: four poles, a canvas awning, a counter of goods; the vendor stands behind it."""
    gz = ground(x, y)
    c, s_ = math.cos(math.radians(facing)), math.sin(math.radians(facing))
    for k, (ox, oy) in enumerate([(-180, -130), (180, -130), (-180, 130), (180, 130)]):
        rx, ry = ox * -s_ + oy * c, ox * c + oy * s_
        block("Stall%d_Pole%d" % (i, k), (x + rx, y + ry, gz + 140), (10, 10, 280), mats["gunmetal"], folder="Market")
    block("Stall%d_Awning" % i, (x, y, gz + 285), (300, 420, 14), canvas, facing, folder="Market")
    block("Stall%d_Valance" % i, (x + c * 150, y + s_ * 150, gz + 260), (6, 420, 50), canvas, facing, folder="Market")
    block("Stall%d_Counter" % i, (x + c * 90, y + s_ * 90, gz + 50), (70, 380, 100), mats["adobe_dark"], facing, folder="Market")
    for k in range(4):
        goods = random.choice([mats["rust"], mats["navy"], mats["olive"], mats["hazard"], mats["sign_amber"]])
        off = -140 + k * 95
        block("Stall%d_Goods%d" % (i, k), (x + c * 90 - s_ * off, y + s_ * 90 + c * off, gz + 118), (40, 50, 36), goods,
              facing + random.uniform(-20, 20), folder="Market")
    for k in range(3):
        off = -150 + k * 150
        block("Stall%d_Bulb%d" % (i, k), (x + c * 140 - s_ * off, y + s_ * 140 + c * off, gz + 255), (12, 12, 12), mats["lamp"], folder="Market")
    town_light("Stall%d_Light" % i, (x + c * 60, y + s_ * 60, gz + 240), (255, 190, 120), 250.0, 700.0)
    townsperson("Vendor_%d" % i, (x - c * 60, y - s_ * 60, gz + 100), facing, vendor, 0, wanders=False)


def town_house(label, x, y, w, d, h, mats, sign=None):
    """Adobe-and-scrap habitat: thick walls, a lit doorway and windows on the street side, rooftop clutter, maybe a neon sign."""
    gz = ground(x, y)
    block(label, (x, y, gz + h / 2), (w, d, h), random.choice([mats["adobe"], mats["adobe"], mats["adobe_dark"]]), folder="Town")
    block(label + "_Parapet", (x, y, gz + h + 15), (w + 20, d + 20, 30), mats["adobe_dark"], folder="Town")
    face = -1 if y > 0 else 1
    fy = y + face * (d / 2 + 2)
    block(label + "_Door", (x, fy, gz + 120), (130, 6, 230), mats["windows_dim"], folder="Town")
    for k in range(int(w // 400)):
        wx = x - w / 2 + 200 + k * 400
        if abs(wx - x) > 120:
            block(label + "_Win%d" % k, (wx, fy, gz + (460 if h > 600 else 210)), (90, 6, 70), mats["windows_dim"], folder="Town")
    for k in range(random.randint(1, 3)):
        block(label + "_Roof%d" % k, (x + random.uniform(-w / 3, w / 3), y + random.uniform(-d / 3, d / 3), gz + h + 60),
              (random.uniform(80, 200), random.uniform(80, 200), random.uniform(60, 140)), random.choice([mats["gunmetal"], mats["rust"]]),
              random.uniform(0, 90), folder="Town")
    if sign is not None:
        block(label + "_Sign", (x + random.uniform(-w / 4, w / 4), y + face * (d / 2 + 40), gz + h - 120), (220, 14, 90), sign, folder="Town")
    town_light(label + "_DoorLight", (x, fy + face * 120, gz + 260), (255, 175, 100), 150.0, 600.0)


def build_town(mats):
    """Rook's Rest: one main street (along X) of stalls, homes and the Rusty Rook cantina; shuttle pad west, garage east."""
    inter = unreal.load_class(None, "/Script/DeltaVDominion.DVInteractable")
    cyl = lib.load_asset("/Engine/BasicShapes/Cylinder")
    canvases = [mats["canvas_red"], mats["canvas_teal"], mats["canvas_sand"], mats["canvas_red"]]
    signs = [mats["sign_amber"], mats["sign_cyan"], mats["sign_pink"], mats["sign_amber"]]

    # Street: packed earth with salvaged deck plates pressed into it.
    block("MainStreet", (0, 0, ground(0, 0) - 5), (6400, 900, 20), mats["street"], folder="Street")
    for i in range(16):
        block("StreetPlate_%d" % i, (-3000 + i * 400, random.uniform(-40, 40), 3), (300, 160, 6), mats["adobe_dark"], random.uniform(-6, 6), folder="Street")

    # The Rusty Rook: open front, bar and bottles inside, balcony and a big amber sign over the street.
    cx, cy = 0.0, 1150.0
    W, D, H = 1600.0, 900.0, 720.0
    adobe, dark = mats["adobe"], mats["adobe_dark"]
    block("Rook_Back", (cx, cy + D / 2, H / 2), (W, 60, H), adobe, folder="Cantina")
    block("Rook_West", (cx - W / 2, cy, H / 2), (60, D, H), adobe, folder="Cantina")
    block("Rook_East", (cx + W / 2, cy, H / 2), (60, D, H), adobe, folder="Cantina")
    block("Rook_FrontL", (cx - W / 2 + 300, cy - D / 2, H / 2), (600, 60, H), adobe, folder="Cantina")
    block("Rook_FrontR", (cx + W / 2 - 300, cy - D / 2, H / 2), (600, 60, H), adobe, folder="Cantina")
    block("Rook_Lintel", (cx, cy - D / 2, 300 + (H - 300) / 2), (400, 60, H - 300), adobe, folder="Cantina")
    block("Rook_Roof", (cx, cy, H + 20), (W + 120, D + 120, 40), dark, folder="Cantina")
    block("Rook_Floor", (cx, cy, 4), (W - 60, D - 60, 8), mats["wood"], folder="Cantina")
    block("Rook_Balcony", (cx, cy - D / 2 - 160, 380), (W, 320, 20), dark, folder="Cantina")
    for k in range(5):
        block("Rook_BalconyPost%d" % k, (cx - W / 2 + 40 + k * (W - 80) / 4, cy - D / 2 - 300, 190), (24, 24, 380), mats["gunmetal"], folder="Cantina")
    # The sign: a dark board with a neon outline and glowing letter strokes, not a light box.
    sy = cy - D / 2 - 330
    block("Rook_SignBoard", (cx, sy + 12, 520), (900, 14, 170), mats["wood"], folder="Cantina")
    for k, (dx, dz, w, h) in enumerate([(0, 80, 880, 8), (0, -80, 880, 8), (-440, 0, 8, 168), (440, 0, 8, 168)]):
        block("Rook_SignEdge%d" % k, (cx + dx, sy, 520 + dz), (w, 10, h), mats["sign_amber"], folder="Cantina")
    for k in range(9):
        lx = cx - 340 + k * 85
        block("Rook_SignStroke%d" % k, (lx, sy, 520), (14, 10, 90), mats["sign_amber"], folder="Cantina")
        if k % 2 == 0:
            block("Rook_SignBar%d" % k, (lx + 18, sy, 520 + random.choice((-40, 0, 40))), (44, 10, 12), mats["sign_amber"], folder="Cantina")
    block("Rook_SignAccent", (cx + 520, cy - D / 2 - 330, 520), (90, 18, 90), mats["sign_pink"], 45, folder="Cantina")
    block("Rook_Bar", (cx, cy + D / 2 - 220, 55), (1000, 90, 110), mats["wood"], folder="Cantina")
    block("Rook_BarTop", (cx, cy + D / 2 - 220, 114), (1040, 110, 8), mats["gunmetal"], folder="Cantina")
    block("Rook_Shelf", (cx, cy + D / 2 - 50, 200), (1000, 40, 220), mats["wood"], folder="Cantina")
    for k in range(14):
        block("Rook_Bottle%d" % k, (cx - 460 + k * 70, cy + D / 2 - 75, 250 + (k % 2) * 70), (14, 14, 40),
              random.choice([mats["sign_amber"], mats["sign_cyan"], mats["windows"]]), folder="Cantina")
    for k in range(4):
        tx, ty = cx - 500 + k * 330, cy - 100
        place(cyl, "Rook_Table%d" % k, (tx, ty, 38), None, (1.4, 1.4, 0.75), mats["wood"], "Cantina")
        town_light("Rook_Lamp%d" % k, (tx, ty, 420), (255, 170, 90), 280.0, 900.0)
    for k in range(6):
        place(cyl, "Rook_Stool%d" % k, (cx - 400 + k * 160, cy + D / 2 - 330, 23), None, (0.5, 0.5, 0.45), mats["gunmetal"], "Cantina")
    town_light("Rook_Neon", (cx, cy - D / 2 - 420, 500), (255, 150, 60), 600.0, 1500.0)
    for k, name in enumerate(["Drifter", "Off-shift miner", "Ports pilot", "Ice hauler"]):
        townsperson("Patron_%d" % k, (cx - 450 + k * 300, cy + 60 + (k % 2) * 120, 100), random.uniform(0, 360), name, 2, wanders=k % 2 == 0, radius=500.0)

    # Mags Okafor's job board outside the cantina door, and Mags herself.
    board = spawn(inter, "ContractBoard", (cx - 520, cy - D / 2 - 520, 0), folder="Stations")
    board.set_editor_property("interaction", unreal.DVInteraction.CONTRACT_BOARD)
    board.set_editor_property("prompt", "Mags Okafor's job board: take a contract")
    board.set_editor_property("reach", 420.0)
    block("Board_Panel", (cx - 520, cy - D / 2 - 380, 230), (420, 20, 260), mats["wood"], folder="Stations")
    for k in range(6):
        block("Board_Note%d" % k, (cx - 680 + (k % 3) * 160, cy - D / 2 - 392, 180 + (k // 3) * 110), (110, 4, 80),
              mats["sign_amber"] if k == 1 else mats["canvas_sand"], random.uniform(-6, 6), folder="Stations")
    townsperson("Mags_Okafor", (cx - 800, cy - D / 2 - 560, 100), -60, "Mags Okafor, Free Ports fixer", 1, wanders=False)

    # North and south rows of homes and workshops, stalls in front of them.
    north = [(-2400, 800, 650), (-1500, 700, 500), (1400, 800, 700), (2300, 700, 500)]
    south = [(-2300, 900, 550), (-1200, 800, 750), (0, 900, 600), (1200, 800, 500)]
    for i, (x, w, h) in enumerate(north):
        town_house("House_N%d" % i, x, 1150, w, 600, h, mats, sign=signs[i % 4] if i % 2 == 0 else None)
    for i, (x, w, h) in enumerate(south):
        town_house("House_S%d" % i, x, -1150, w, 600, h, mats, sign=signs[(i + 1) % 4] if i % 2 == 1 else None)
    vendors = ["Noodle cart", "Coolant and water", "Spare parts", "Rations trader", "Charm seller", "Scrap dealer"]
    stalls = [(-2100, 560, -90), (-1200, 560, -90), (1300, 560, -90), (-1700, -560, 90), (-500, -560, 90), (1000, -560, 90)]
    for i, (x, y, facing) in enumerate(stalls):
        stall(i, x, y, facing, canvases[i % 4], mats, vendors[i])

    # Juno's garage at the east end: open bay toward the street, skiff bikes parked outside.
    gx, gy = 2900, -1300
    block("Garage_Back", (gx, gy - 400, 300), (1200, 60, 600), mats["rust"], folder="Garage")
    block("Garage_SideW", (gx - 600, gy, 300), (60, 800, 600), mats["rust"], folder="Garage")
    block("Garage_SideE", (gx + 600, gy, 300), (60, 800, 600), mats["rust"], folder="Garage")
    block("Garage_Roof", (gx, gy, 620), (1300, 900, 40), mats["gunmetal"], folder="Garage")
    block("Garage_Sign", (gx, gy + 420, 560), (600, 14, 70), mats["sign_cyan"], folder="Garage")
    for k in range(3):
        block("Garage_Bench%d" % k, (gx - 350 + k * 350, gy - 300, 50), (260, 80, 100), mats["gunmetal"], folder="Garage")
    town_light("Garage_Light", (gx, gy, 560), (190, 220, 255), 400.0, 1400.0)
    townsperson("Mechanic", (gx - 200, gy - 150, 100), 90, "Juno Vasquez, mechanic", 3, wanders=False)

    # Skyline: water tower and comms mast.
    wx, wy = -1800, 2200
    for k, (ox, oy) in enumerate([(-150, -150), (150, -150), (-150, 150), (150, 150)]):
        block("WaterTower_Leg%d" % k, (wx + ox, wy + oy, 600), (30, 30, 1200), mats["gunmetal"], folder="Skyline")
    place(cyl, "WaterTower_Tank", (wx, wy, 1350), None, (5.0, 5.0, 4.0), mats["rust"], "Skyline")
    block("WaterTower_Band", (wx, wy, 1450), (510, 510, 30), mats["sign_amber"], folder="Skyline")
    mx, my = 1900, 2300
    for h in range(0, 2400, 300):
        block("Mast_Seg%d" % h, (mx, my, h + 150), (60 - h / 80.0, 60 - h / 80.0, 300), mats["gunmetal"], folder="Skyline")
    block("Mast_Beacon", (mx, my, 2440), (40, 40, 40), mats["strip_red"], folder="Skyline")

    # String lights across the street.
    for i, x in enumerate((-2950, 2950)):
        block("Pole_%d_A" % i, (x, -470, 300), (24, 24, 600), mats["gunmetal"], folder="Street")
        block("Pole_%d_B" % i, (x, 470, 300), (24, 24, 600), mats["gunmetal"], folder="Street")
    for i in range(9):
        x0 = -2600 + i * 650
        # A sagging cable from rooftop to rooftop with small bulbs hanging off it.
        yaw = math.degrees(math.atan2(920, 140))
        for k in range(10):
            t = k / 9.0
            z = 560 - math.sin(t * math.pi) * 90
            block("Garland_%d_%d" % (i, k), (x0 + (t - 0.5) * 140, -460 + t * 920, z - 10), (8, 8, 9),
                  random.choice([mats["lamp"], mats["sign_amber"], mats["sign_pink"]]), folder="Lights")
            if k < 9:
                t2 = (k + 0.5) / 9.0
                block("GarlandCable_%d_%d" % (i, k), (x0 + (t2 - 0.5) * 140, -460 + t2 * 920, 560 - math.sin(t2 * math.pi) * 90), (104, 2, 2),
                      mats["gunmetal"], yaw, folder="Lights")
        if i % 2 == 0:
            town_light("GarlandLight_%d" % i, (x0, 0, 470), (255, 180, 110), 350.0, 1200.0)

    # The people of Rook's Rest, out on the street.
    walkers = [(1, "Dockhand"), (1, "Freight loader"), (2, "Drifter"), (2, "Prospector"), (2, "Pilgrim"),
               (4, "Colony kid"), (4, "Colony kid"), (1, "Courier"), (2, "Refugee from Ceres")]
    for i, (trade, name) in enumerate(walkers):
        townsperson("Walker_%d" % i, (random.uniform(-2400, 2400), random.uniform(-300, 300), 100), random.uniform(0, 360), name, trade, radius=1800.0)

    # The shuttle home: the Raven on the pad takes Delta back up to the Kestrel.
    shuttle = spawn(inter, "ShuttleHome", (-3000, -700, 0), folder="Stations")
    shuttle.set_editor_property("interaction", unreal.DVInteraction.SHUTTLE)
    shuttle.set_editor_property("prompt", "Shuttle up to the Kestrel")
    shuttle.set_editor_property("destination", "/Game/Maps/Kestrel")
    log("town built")


# --------------------------------------------------------------------------------------------
# Brasshaven
# --------------------------------------------------------------------------------------------

def tube(label, a, b, dia, material, folder):
    """A pipe from a to b (straight, any direction) out of the engine cylinder."""
    cyl = lib.load_asset("/Engine/BasicShapes/Cylinder")
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    r = unreal.MathLibrary.make_rot_from_z(unreal.Vector(dx, dy, dz))   # the cylinder's axis is +Z: point it along a->b
    place(cyl, label, mid, r, (dia / 100.0, dia / 100.0, length / 100.0), material, folder)


def gas_lamp(label, x, y, mats):
    gz = ground(x, y)
    block(label + "_Post", (x, y, gz + 210), (16, 16, 420), mats["soot"], folder="Lamps")
    block(label + "_Arm", (x, y, gz + 420), (60, 8, 8), mats["soot"], folder="Lamps")
    block(label + "_Head", (x, y, gz + 405), (34, 34, 44), mats["gaslamp"], folder="Lamps")
    block(label + "_Cap", (x, y, gz + 435), (46, 46, 10), mats["brass"], folder="Lamps")
    town_light(label + "_Light", (x, y, gz + 380), (255, 165, 80), 260.0, 900.0)


def brass_house(label, x, y, w, d, h, mats):
    """A narrow brick townhouse: brass cornice, a pitched slate roof, chimney, warm windows on the street side."""
    cube = lib.load_asset("/Engine/BasicShapes/Cube")
    gz = ground(x, y)
    block(label, (x, y, gz + h / 2), (w, d, h), random.choice([mats["brick"], mats["brick"], mats["brick_dark"]]), folder="Houses")
    block(label + "_Cornice", (x, y, gz + h + 12), (w + 30, d + 30, 24), mats["brass"], folder="Houses")
    pitch = 32.0
    run = d / 2.0 + 20
    slab = run / math.cos(math.radians(pitch))
    for side in (-1, 1):
        place(cube, label + "_Roof%d" % side, (x, y + side * run / 2, gz + h + 24 + run / 2 * math.tan(math.radians(pitch))),
              rot(roll=-side * pitch), ((w + 50) / 100.0, slab / 100.0, 0.18), mats["soot"], "Houses")
    cx = x + random.uniform(-w / 3, w / 3)
    block(label + "_Chimney", (cx, y, gz + h + 260), (90, 90, 420), mats["brick_dark"], folder="Houses")
    block(label + "_ChimneyCap", (cx, y, gz + h + 475), (110, 110, 18), mats["copper"], folder="Houses")
    face = -1 if y > 0 else 1
    fy = y + face * (d / 2 + 2)
    block(label + "_Door", (x, fy, gz + 130), (120, 6, 250), mats["wood"], folder="Houses")
    block(label + "_Fanlight", (x, fy, gz + 280), (120, 6, 30), mats["windows_dim"], folder="Houses")
    floors = int((h - 120) // 300)
    for f in range(floors):
        for k in range(int(w // 260)):
            wx = x - w / 2 + 130 + k * 260
            if f == 0 and abs(wx - x) < 120:
                continue
            block(label + "_Win%d_%d" % (f, k), (wx, fy, gz + 200 + f * 300), (80, 6, 140),
                  mats["windows"] if random.random() < 0.55 else mats["windows_dim"], folder="Houses")
            block(label + "_Sill%d_%d" % (f, k), (wx, fy + face * 6, gz + 125 + f * 300), (100, 14, 10), mats["brass"], folder="Houses")


def build_brasshaven(mats):
    """The Valve Quarter: a cobbled street of brick townhouses, the clock tower, the Steamheart foundry, a moored airship."""
    cyl = lib.load_asset("/Engine/BasicShapes/Cylinder")
    sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
    cone = lib.load_asset("/Engine/BasicShapes/Cone")

    # Street and square.
    block("Cobbles", (-500, 0, ground(-500, 0) - 4), (6400, 1500, 20), mats["brick_dark"], folder="Street")
    block("FoundryYard", (2300, 0, ground(2300, 0) - 3), (1600, 2600, 18), mats["concrete_dark"], folder="Street")
    for i in range(14):
        block("Kerb_N_%d" % i, (-3200 + i * 420, 740, ground(-3200 + i * 420, 740) + 8), (400, 30, 18), mats["brass"], folder="Street")
        block("Kerb_S_%d" % i, (-3200 + i * 420, -740, ground(-3200 + i * 420, -740) + 8), (400, 30, 18), mats["brass"], folder="Street")

    # Two rows of townhouses facing the street.
    xs = [-2900, -2000, -1100, -200, 700]
    for i, x in enumerate(xs):
        brass_house("House_N%d" % i, x, 1250, random.choice([700, 800, 860]), 700, random.choice([720, 900, 1020, 1200]), mats)
        brass_house("House_S%d" % i, x + 300, -1250, random.choice([700, 800, 860]), 700, random.choice([720, 900, 1020, 1200]), mats)

    # Tube-mail: copper pipes along both rows, and crossings over the street with brass junction drums.
    for side in (-1, 1):
        y = side * 880
        tube("TubeMail_Row%d" % side, (-3300, y, 560), (1300, y, 560), 24, mats["copper"], "TubeMail")
    for i, x in enumerate((-2500, -1300, -100, 1000)):
        tube("TubeMail_Cross%d" % i, (x, -880, 660), (x, 880, 660), 20, mats["copper"], "TubeMail")
        for side in (-1, 1):
            place(cyl, "TubeMail_Drum%d_%d" % (i, side), (x, side * 880, 610), None, (0.6, 0.6, 1.2), mats["brass"], "TubeMail")
            tube("TubeMail_Riser%d_%d" % (i, side), (x, side * 880, 560), (x, side * 880, 660), 20, mats["copper"], "TubeMail")

    # Gas lamps down both kerbs.
    for i, x in enumerate(range(-3100, 1500, 650)):
        gas_lamp("Lamp_N%d" % i, x, 640, mats)
        gas_lamp("Lamp_S%d" % i, x + 325, -640, mats)

    # The clock tower over the north row.
    tx, ty = -600, 2350
    tz = ground(tx, ty)
    block("ClockTower", (tx, ty, tz + 1300), (720, 720, 2600), mats["brick"], folder="ClockTower")
    for k in range(4):
        block("ClockTower_Band%d" % k, (tx, ty, tz + 500 + k * 600), (750, 750, 30), mats["brass"], folder="ClockTower")
    place(cyl, "ClockFace", (tx, ty - 365, tz + 2200), rot(roll=90), (5.2, 5.2, 0.12), mats["clockface"], "ClockTower")
    place(cyl, "ClockRim", (tx, ty - 360, tz + 2200), rot(roll=90), (5.6, 5.6, 0.1), mats["brass"], "ClockTower")
    block("ClockHand_H", (tx + 60, ty - 375, tz + 2240), (150, 8, 18), mats["soot"], 0, folder="ClockTower")
    block("ClockHand_M", (tx, ty - 380, tz + 2300), (14, 8, 210), mats["soot"], folder="ClockTower")
    place(cone, "ClockSpire", (tx, ty, tz + 2600 + 450), None, (8.0, 8.0, 9.0), mats["copper"], "ClockTower")
    town_light("ClockGlow", (tx, ty - 600, tz + 2200), (255, 210, 150), 500.0, 1500.0)

    # The Steamheart: a brick foundry hall with a great gear over its doors and three smoking stacks.
    hx, hy = 3700, 0
    hz = ground(hx, hy)
    W, D, H = 1800.0, 1800.0, 1100.0
    block("Steamheart_Back", (hx + W / 2, hy, hz + H / 2), (60, D, H), mats["brick"], folder="Steamheart")
    block("Steamheart_N", (hx, hy + D / 2, hz + H / 2), (W, 60, H), mats["brick"], folder="Steamheart")
    block("Steamheart_S", (hx, hy - D / 2, hz + H / 2), (W, 60, H), mats["brick"], folder="Steamheart")
    block("Steamheart_FrontN", (hx - W / 2, hy + 600, hz + H / 2), (60, 600, H), mats["brick"], folder="Steamheart")
    block("Steamheart_FrontS", (hx - W / 2, hy - 600, hz + H / 2), (60, 600, H), mats["brick"], folder="Steamheart")
    block("Steamheart_Lintel", (hx - W / 2, hy, hz + 800 + (H - 800) / 2), (60, 600, H - 800), mats["brick_dark"], folder="Steamheart")
    block("Steamheart_Roof", (hx, hy, hz + H + 20), (W + 100, D + 100, 40), mats["soot"], folder="Steamheart")
    block("Steamheart_Cornice", (hx - W / 2 - 20, hy, hz + H - 20), (40, D + 60, 50), mats["brass"], folder="Steamheart")
    block("Steamheart_Glow", (hx + W / 2 - 60, hy, hz + 300), (20, 900, 500), mats["ember"], folder="Steamheart")
    town_light("Steamheart_Furnace", (hx, hy, hz + 400), (255, 120, 40), 1500.0, 2600.0)
    gx, gz = hx - W / 2 - 50, hz + 950
    place(cyl, "Gear_Disc", (gx, hy, gz), rot(pitch=90), (6.5, 6.5, 0.4), mats["brass"], "Steamheart")
    place(cyl, "Gear_Hub", (gx - 25, hy, gz), rot(pitch=90), (1.6, 1.6, 0.6), mats["copper"], "Steamheart")
    for k in range(14):
        a = k * 2 * math.pi / 14
        place(lib.load_asset("/Engine/BasicShapes/Cube"), "Gear_Tooth%d" % k, (gx, hy + math.cos(a) * 360, gz + math.sin(a) * 360),
              rot(roll=-math.degrees(a)), (0.36, 0.7, 0.6), mats["brass"], "Steamheart")
    for k, y in enumerate((-500, 0, 500)):
        sx = hx + 400
        place(cyl, "Stack%d" % k, (sx, y, hz + H + 1300), None, (2.6, 2.6, 26.0), mats["soot"], "Steamheart")
        for r in range(3):
            place(cyl, "Stack%d_Ring%d" % (k, r), (sx, y, hz + H + 400 + r * 700), None, (2.9, 2.9, 0.25), mats["brass"], "Steamheart")
        block("Stack%d_Ember" % k, (sx, y, hz + H + 2620), (180, 180, 20), mats["ember"], folder="Steamheart")
    # Pipes from the hall out to the manifold in the yard.
    tube("FeedPipe_N", (hx - W / 2, 400, 380), (2600, 400, 380), 40, mats["copper"], "Steamheart")
    tube("FeedPipe_S", (hx - W / 2, -400, 380), (2600, -400, 380), 40, mats["copper"], "Steamheart")
    spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVPressureManifold"), "SteamheartManifold", (2250, 0, ground(2250, 0)), rot(yaw=0), "Gameplay")

    # A Guild airship at its mooring mast, and a bigger one far off in the haze.
    ax, ay, az = -1400, -3000, 2500
    place(sphere, "Airship_Envelope", (ax, ay, az), None, (32.0, 9.0, 9.0), mats["canvas_cream"], "Airship")
    for k in range(7):
        place(cyl, "Airship_Rib%d" % k, (ax - 1200 + k * 400, ay, az), rot(pitch=90),
              (9.2 * math.sqrt(max(0.05, 1 - ((k - 3) / 3.6) ** 2)), 9.2 * math.sqrt(max(0.05, 1 - ((k - 3) / 3.6) ** 2)), 0.12), mats["brass"], "Airship")
    block("Airship_Gondola", (ax, ay, az - 620), (1100, 300, 230), mats["wood"], folder="Airship")
    block("Airship_GondolaWin", (ax, ay - 152, az - 600), (900, 6, 70), mats["windows"], folder="Airship")
    for side in (-1, 1):
        tube("Airship_Strut%d" % side, (ax, ay + side * 120, az - 500), (ax, ay + side * 300, az - 300), 14, mats["copper"], "Airship")
        place(cyl, "Airship_Prop%d" % side, (ax - 700, ay + side * 260, az - 560), rot(pitch=90), (0.5, 0.5, 0.6), mats["brass"], "Airship")
        block("Airship_Blade%d" % side, (ax - 735, ay + side * 260, az - 560), (8, 30, 320), mats["wood"], 0, folder="Airship")
    for k, (fy, fz) in enumerate([(0, 900), (900, 0), (-900, 0)]):
        block("Airship_Fin%d" % k, (ax + 1500, ay + fy * 0.6, az + fz * 0.6), (400, 20 if fz else 500, 500 if fz else 20), mats["brass"], folder="Airship")
    mx, my = ax - 2050, ay
    for k, (ox, oy) in enumerate([(-90, -90), (90, -90), (-90, 90), (90, 90)]):
        block("Mast_Leg%d" % k, (mx + ox, my + oy, ground(mx, my) + az / 2), (20, 20, az), mats["soot"], folder="Airship")
    for h in range(300, int(az), 400):
        block("Mast_Brace%d" % h, (mx, my, ground(mx, my) + h), (200, 200, 12), mats["brass"], folder="Airship")
    tube("Mast_Cable", (mx, my, ground(mx, my) + az), (ax - 1550, ay, az), 10, mats["soot"], "Airship")
    place(sphere, "FarAirship", (-9000, 11000, 5200), rot(yaw=30), (60.0, 16.0, 16.0), mats["canvas_cream"], "Airship")
    block("FarAirship_Gondola", (-9000, 11000, 4100), (1800, 500, 380), mats["wood"], 30, folder="Airship")

    # Cover in the square: crates, barrels, handcarts and low brick walls.
    spots = [(-2600, -300), (-2200, 350), (-1600, -150), (-900, 400), (-500, -350), (100, 250), (500, -300), (1300, 150),
             (1600, -600), (1700, 700), (-300, 600), (-1300, -550)]
    for i, (x, y) in enumerate(spots):
        gz = ground(x, y)
        kind = i % 4
        if kind == 0:
            block("Crate_%d" % i, (x, y, gz + 60), (120, 120, 120), mats["wood"], random.uniform(0, 90), folder="Cover")
            block("Crate_%d_Top" % i, (x + 20, y - 10, gz + 165), (90, 90, 90), mats["wood"], random.uniform(0, 90), folder="Cover")
        elif kind == 1:
            for k in range(3):
                place(cyl, "Barrel_%d_%d" % (i, k), (x + (k - 1) * 75, y + random.uniform(-15, 15), gz + 55), None, (0.65, 0.65, 1.1), mats["copper"], "Cover")
        elif kind == 2:
            block("Wall_%d" % i, (x, y, gz + 60), (420, 50, 120), mats["brick_dark"], random.choice([0, 90]), folder="Cover")
        else:
            block("Cart_%d" % i, (x, y, gz + 80), (260, 140, 70), mats["wood"], random.uniform(-30, 30), folder="Cover")
            for side in (-1, 1):
                place(cyl, "Cart_%d_Wheel%d" % (i, side), (x, y + side * 80, gz + 50), rot(roll=90), (1.0, 1.0, 0.08), mats["brass"], "Cover")

    # The people of the Valve Quarter, and the Guildmaster at the foundry gate.
    folk = [("Lamplighter", 1, "Eighty years without a ship from the sky, and the first one brings soldiers."),
            ("Guild apprentice", 3, "Don't touch the constables' keys. They're wound to the Guild's own pattern."),
            ("Tube-mail runner", 1, "Three hundred stations and not one wire. Nothing out there can listen to a pipe."),
            ("Boilermaker", 3, "Can you hear the Steamheart? She's singing too high. That's never good."),
            ("Glassblower", 0, "Your helmet lenses are very fine work. Who blew them? A machine? Oh."),
            ("Schoolmistress", 2, "Inside, children. The soldiers are only passing through."),
            ("Guild child", 4, "Is it true there are cities with no gears in them at all?"),
            ("Coal porter", 1, "My father said the Lattice went quiet and we were lucky. I believe him now."),
            ("Pensioner", 2, "I remember the last ship. I was six. It was smaller than yours."),
            ("Clocksmith", 3, "Somebody punched those cards by hand. Good hand, too. That's what frightens me.")]
    for i, (name, trade, line) in enumerate(folk):
        p = townsperson("Citizen_%d" % i, (random.uniform(-2800, 600), random.uniform(-500, 500), ground(0, 0) + 100), random.uniform(0, 360), name, trade, radius=1500.0)
        p.set_editor_property("custom_line", line)
    g = townsperson("Guildmaster_Ottilie", (1950, 700, ground(1950, 700) + 100), -150, "Guildmaster Ottilie Cogsworth-Vane", 0, wanders=False)
    g.set_editor_property("custom_line", "The Steamheart is the last forge in the sky that the Static cannot reach. Keep your hands off anything with a chip.")
    log("brasshaven built")


# --------------------------------------------------------------------------------------------
# Hollyhock Vale
# --------------------------------------------------------------------------------------------

def cottage(label, x, y, r, h, mats, roof):
    """A round cottage: cream walls, a conical roof, a round green door and warm round windows facing the square."""
    cyl = lib.load_asset("/Engine/BasicShapes/Cylinder")
    cone = lib.load_asset("/Engine/BasicShapes/Cone")
    gz = ground(x, y)
    place(cyl, label, (x, y, gz + h / 2), None, (r / 50.0, r / 50.0, h / 100.0), mats["cream"], "Cottages")
    place(cone, label + "_Roof", (x, y, gz + h + 170), None, (r / 42.0, r / 42.0, 3.6), roof, "Cottages")
    face = math.atan2(-y, -x)   # toward the square
    fx, fy = math.cos(face), math.sin(face)
    place(cyl, label + "_Door", (x + fx * r, y + fy * r, gz + 110), rot(pitch=90, yaw=math.degrees(face)), (1.1, 1.1, 0.08), mats["olive"], "Cottages")
    for k in (-1, 1):
        a = face + k * 0.75
        place(cyl, label + "_Win%d" % k, (x + math.cos(a) * r, y + math.sin(a) * r, gz + 190), rot(pitch=90, yaw=math.degrees(a)), (0.55, 0.55, 0.06), mats["windows"], "Cottages")
        place(cyl, label + "_Box%d" % k, (x + math.cos(a) * (r + 15), y + math.sin(a) * (r + 15), gz + 140), rot(yaw=math.degrees(a)), (0.6, 0.2, 0.15), mats["fence"], "Cottages")
        for f in range(3):
            block(label + "_Bloom%d_%d" % (k, f), (x + math.cos(a) * (r + 18) - math.sin(a) * (f - 1) * 18, y + math.sin(a) * (r + 18) + math.cos(a) * (f - 1) * 18, gz + 160),
                  (14, 14, 14), random.choice([mats["petal_pink"], mats["petal_yellow"], mats["petal_purple"]]), folder="Cottages")
    town_light(label + "_Glow", (x + fx * (r + 120), y + fy * (r + 120), gz + 260), (255, 210, 160), 140.0, 700.0)


def build_hollyhock(mats):
    """Hollyhock Vale: the festival square and maypole, round cottages, flower terraces, Nana's glasshouse,
    the barn and puffbot pen, three storm-broken windpumps, and the puffbots themselves."""
    cyl = lib.load_asset("/Engine/BasicShapes/Cylinder")
    sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
    cube = lib.load_asset("/Engine/BasicShapes/Cube")
    lanterns = [mats["lantern_pink"], mats["lantern_gold"], mats["lantern_sky"]]

    # The square: a round green with a pale path ring, the maypole, picnic tables and strings of lanterns.
    for k in range(28):   # a ring of packed-earth path around the green; the grass inside is the terrain's own
        a = k * 2 * math.pi / 28
        block("Path_%d" % k, (math.cos(a) * 1150, math.sin(a) * 1150, ground(math.cos(a) * 1150, math.sin(a) * 1150) - 2), (270, 220, 14), mats["street"], math.degrees(a), folder="Square")
    gz = ground(0, 0)
    place(cyl, "Maypole", (0, 0, gz + 700), None, (0.35, 0.35, 14.0), mats["white_trim"], "Square")
    place(sphere, "Maypole_Top", (0, 0, gz + 1420), None, (0.7, 0.7, 0.7), mats["lantern_gold"], "Square")
    for k in range(10):
        a = k * 2 * math.pi / 10
        tube_end = (math.cos(a) * 900, math.sin(a) * 900, gz + 20)
        tube("Ribbon_%d" % k, (0, 0, gz + 1380), tube_end, 6, [mats["petal_pink"], mats["petal_yellow"], mats["petal_purple"], mats["petal_white"]][k % 4], "Square")
        for j in range(1, 6):
            t = j / 6.0
            place(sphere, "Lantern_%d_%d" % (k, j), (tube_end[0] * t, tube_end[1] * t, gz + 1380 - (1360) * t - 40), None, (0.36, 0.36, 0.42), lanterns[(k + j) % 3], "Lanterns")
    for i, (x, y, yaw) in enumerate([(-700, 450, 20), (650, -500, -15), (-300, -800, 80), (500, 700, 60)]):
        g = ground(x, y)
        block("Picnic_%d" % i, (x, y, g + 75), (240, 90, 10), mats["wood"], yaw, folder="Square")
        for side in (-1, 1):
            block("PicnicBench_%d_%d" % (i, side), (x - math.sin(math.radians(yaw)) * side * 85, y + math.cos(math.radians(yaw)) * side * 85, g + 45), (240, 30, 8), mats["wood"], yaw, folder="Square")
        block("PicnicCloth_%d" % i, (x, y, g + 82), (200, 70, 3), mats["canvas_red"], yaw, folder="Square")
    town_light("SquareGlow", (0, 0, gz + 900), (255, 200, 170), 900.0, 2400.0)

    # Round cottages in a loose ring around the square.
    roofs = [mats["thatch"], mats["thatch"], mats["barn_red"], mats["petal_purple"]]
    for i in range(9):
        a = i * 2 * math.pi / 9 + 0.2
        rr = 1650 + (i % 3) * 180
        x, y = math.cos(a) * rr, math.sin(a) * rr
        if -2700 < x < -1200 and -2700 < y < -900:
            continue   # leave room for the barn and pen
        cottage("Cottage_%d" % i, x, y, random.choice([240, 280, 320]), random.choice([300, 340]), mats, roofs[i % 4])

    # Flower terraces on the south slope: stepped beds in rows of colour.
    for row in range(5):
        y = -2100 - row * 260
        for k in range(14):
            x = -600 + k * 210
            g = ground(x, y)
            block("Bed_%d_%d" % (row, k), (x, y, g + 20 + row * 20), (190, 200, 40), mats["street"], folder="Terraces")
            for f in range(4):
                block("Flower_%d_%d_%d" % (row, k, f), (x - 70 + f * 46, y + random.uniform(-50, 50), g + 52 + row * 20), (22, 22, 22),
                      [mats["petal_pink"], mats["petal_yellow"], mats["petal_purple"], mats["petal_white"]][(row + k + f) % 4], folder="Terraces")

    # Nana Bramble's glasshouse: a domed conservatory with white ribs.
    hx, hy = 2700, 1300
    hg = ground(hx, hy)
    place(sphere, "Glasshouse", (hx, hy, hg - 50), None, (12.0, 12.0, 9.0), mats["glasshouse"], "Glasshouse")
    for k in range(6):
        place(cyl, "Glasshouse_Rib%d" % k, (hx, hy, hg - 50), rot(pitch=90, yaw=k * 30), (12.1, 9.1, 0.1), mats["white_trim"], "Glasshouse")
    place(cyl, "Glasshouse_Base", (hx, hy, hg + 20), None, (12.4, 12.4, 0.5), mats["white_trim"], "Glasshouse")
    town_light("Glasshouse_Glow", (hx, hy, hg + 250), (200, 255, 220), 600.0, 1800.0)

    # The barn and the pen, with its gate facing the village. The fence is solid; the gap is the way in.
    bx, by = -2000, -2350
    bg = ground(bx, by)
    block("Barn", (bx, by, bg + 300), (900, 600, 600), mats["barn_red"], folder="Barn")
    for side in (-1, 1):
        place(cube, "Barn_Roof%d" % side, (bx, by + side * 165, bg + 715), rot(roll=side * 38), (9.6, 4.0, 0.2), mats["thatch"], "Barn")
    block("Barn_Door", (bx, by + 302, bg + 200), (300, 6, 400), mats["white_trim"], folder="Barn")
    px, py = -2000, -1450
    pg = ground(px, py)
    radius = 520.0
    posts = []
    for k in range(24):
        a = k * 2 * math.pi / 24
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.42:
            continue   # the gate, facing +X toward the village
        posts.append(a)
        x, y = px + math.cos(a) * radius, py + math.sin(a) * radius
        block("PenPost_%d" % k, (x, y, pg + 60), (16, 16, 120), mats["fence"], folder="Pen")
        a2 = a + 2 * math.pi / 24
        if abs(math.atan2(math.sin(a2), math.cos(a2))) >= 0.42:
            x2, y2 = px + math.cos(a2) * radius, py + math.sin(a2) * radius
            for h in (40, 90):
                block("PenRail_%d_%d" % (k, h), ((x + x2) / 2, (y + y2) / 2, pg + h), (math.hypot(x2 - x, y2 - y) + 10, 10, 12), mats["fence"],
                      math.degrees(math.atan2(y2 - y, x2 - x)), folder="Pen")
    pen = spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVPen"), "PuffbotPen", (px, py, pg), folder="Gameplay")
    pen.set_editor_property("radius", radius - 60)
    for k in range(4):
        place(cyl, "HayBale_%d" % k, (px - 200 + (k % 2) * 160, py - 250 + (k // 2) * 120, pg + 45), rot(roll=90), (0.9, 0.9, 1.1), mats["thatch"], "Pen")

    # Three storm-broken windpumps on the terraces and hills.
    pump = unreal.load_class(None, "/Script/DeltaVDominion.DVRepairPoint")
    for i, (x, y) in enumerate([(-900, 2300), (1900, 2300), (3000, -900)]):
        p = spawn(pump, "Windpump_%d" % i, (x, y, ground(x, y)), rot(yaw=random.uniform(-30, 30)), "Gameplay")
        p.set_editor_property("display_name", "Windpump %d" % (i + 1))

    # The puffbots, scattered by the storm.
    puff = unreal.load_class(None, "/Script/DeltaVDominion.DVPuffbot")
    # Inside the path ring and clear of the cottages, so each starts on open, walkable grass.
    for i, (x, y) in enumerate([(450, -650), (760, 160), (-250, 760), (300, 880), (-760, 230)]):
        spawn(puff, "Puffbot_%d" % i, (x, y, ground(x, y) + 60), rot(yaw=random.uniform(0, 360)), "Gameplay")

    # Hay bales and flower carts as cover, and the people of the Vale.
    for i, (x, y) in enumerate([(-1500, 300), (-1200, -400), (1000, -1100), (1800, 200), (300, 1900), (-400, 2000), (2300, -300)]):
        place(cyl, "Bale_%d" % i, (x, y, ground(x, y) + 70), rot(roll=90, yaw=random.uniform(0, 180)), (1.4, 1.4, 1.6), mats["thatch"], "Cover")
    folk = [("Gardener", 3, "The storm took the pumps and the puffbots in one night. Nana didn't sleep a wink."),
            ("Beekeeper", 0, "Mind the hives, dear. The bees are the only ones here who don't like visitors."),
            ("Baker", 0, "There's lantern cake if you finish before dark. There's always lantern cake."),
            ("Village kid", 4, "Are you here to shoot the helpers? Nana says you won't. Will you?"),
            ("Village kid", 4, "Pip carried my kite home once. Pip's nice when it isn't scared."),
            ("Weaver", 2, "We never needed soldiers. We're glad of you. Both are true."),
            ("Fiddler", 2, "I'll play you a reel when the lanterns go up. Bring the sergeant."),
            ("Shepherd", 1, "Puffbots spook easy. Walk up slow and they'll follow you anywhere. Run at them and they scatter.")]
    for i, (name, trade, line) in enumerate(folk):
        p = townsperson("Villager_%d" % i, (random.uniform(-1300, 1300), random.uniform(-1300, 1300), ground(0, 0) + 100), random.uniform(0, 360), name, trade, radius=1300.0)
        p.set_editor_property("custom_line", line)
    n = townsperson("Nana_Bramble", (hx - 900, hy - 300, ground(hx - 900, hy - 300) + 100), 200, "Nana Bramble", 0, wanders=False)
    n.set_editor_property("custom_line", "Gentle hands, dears. Everything here can be mended, if you're patient with it.")
    log("hollyhock built")


# --------------------------------------------------------------------------------------------
# Neon Verge
# --------------------------------------------------------------------------------------------

def neon_tower(label, x, y, w, d, h, mats, band_every=600):
    """A dark tower with neon bands, alternately blue and orange, and lit window strips between them."""
    gz = ground(x, y)
    block(label, (x, y, gz + h / 2), (w, d, h), mats["tower"], folder="City")
    k = 0
    for z in range(int(band_every / 2), int(h), int(band_every)):
        block("%s_Band%d" % (label, k), (x, y, gz + z), (w + 14, d + 14, 16), mats["neon_blue"] if k % 2 else mats["neon_orange"], folder="City")
        block("%s_Win%d" % (label, k), (x, y, gz + z + band_every / 2), (w + 8, d + 8, 60), mats["windows_dim"], folder="City")
        k += 1


def build_neonverge(mats):
    """The Ninth Ring: six broker blocks with ramps and skybridges, relay masts on three roofs, the courier and his
    route to the maglev, street lights and holo billboards, megaspires standing in a black lake, a ringed planet."""
    cyl = lib.load_asset("/Engine/BasicShapes/Cylinder")
    sphere = lib.load_asset("/Engine/BasicShapes/Sphere")
    cube = lib.load_asset("/Engine/BasicShapes/Cube")
    plane = lib.load_asset("/Engine/BasicShapes/Plane")
    term = unreal.load_class(None, "/Script/DeltaVDominion.DVRepairPoint")

    # The lake, and a wet deck over the city floor.
    place(plane, "Lake", (0, 0, -420), rot(), (900.0, 900.0, 1.0), make_water_material(), "Lake")
    place(cyl, "Deck", (0, 0, -6), None, (120.0, 92.0, 0.1), mats["deck_wet"], "Deck")
    for k in range(48):   # the sea wall's light strip
        a = k * 2 * math.pi / 48
        x, y = math.cos(a) * 5950, math.sin(a) * 4560
        block("SeaWallLight_%d" % k, (x, y, 30), (600, 24, 14), mats["neon_orange"] if k % 2 else mats["neon_blue"], math.degrees(a) + 90, folder="Deck")

    # Six broker blocks: roofs you can climb to by ramp, with relay masts on three of them.
    blocks = [(-1800, -1500, 700), (600, -1500, 900), (3000, -1500, 650), (-1800, 1500, 800), (600, 1500, 650), (3000, 1500, 850)]
    for i, (x, y, h) in enumerate(blocks):
        block("Block_%d" % i, (x, y, h / 2), (1400, 1400, h), mats["tower"], folder="Blocks")
        side = -1 if y > 0 else 1   # the street side, where the ramp comes up
        for k, (ox, oy, sx, sy) in enumerate([(0, -side * 705, 1420, 12), (705, 0, 12, 1420), (-705, 0, 12, 1420)]):   # a neon edge round the roof, open on the ramp side
            block("Block_%d_Rim%d" % (i, k), (x + ox, y + oy, h + 8), (sx, sy, 16), mats["neon_blue"] if i % 2 else mats["neon_orange"], folder="Blocks")
        block("Block_%d_Edge" % i, (x - 400, y + side * 705, h + 3), (600, 12, 4), mats["neon_blue"] if i % 2 else mats["neon_orange"], folder="Blocks")
        block("Block_%d_Roof" % i, (x, y, h + 2), (1380, 1380, 6), mats["deck_wet"], folder="Blocks")
        run = 1600.0
        length = math.hypot(run, h)
        pitch = math.degrees(math.atan2(h, run))
        # The ramp climbs along the block's street face and overlaps the roof edge, so its top runs straight onto the roof.
        place(cube, "Block_%d_Ramp" % i, (x - 300, y + side * 780, h / 2), rot(pitch=pitch), (length / 100.0, 2.6, 0.3), mats["concrete_dark"], "Blocks")
        block("Block_%d_RampLight" % i, (x - 300, y + side * 962, h / 2 + 20), (run, 10, 10), mats["neon_orange"], folder="Blocks")
        for k in range(3):
            block("Block_%d_Win%d" % (i, k), (x, y + side * 702, 160 + k * (h - 200) / 3), (1300, 8, 70), mats["windows_dim"], folder="Blocks")
        # Rooftop clutter: AC units and a sign.
        for k in range(3):
            block("Block_%d_AC%d" % (i, k), (x + random.uniform(-400, 400), y - side * random.uniform(100, 500), h + 70), (180, 180, 140), mats["gunmetal"], random.uniform(0, 90), folder="Blocks")
        block("Block_%d_Sign" % i, (x, y - side * 700, h + 260), (900, 30, 300), mats["holo"] if i % 2 else mats["holo_orange"], folder="Blocks")
    # Skybridges across the street between facing roofs.
    for i, x in enumerate((-1800, 3000)):
        hy = min(blocks[0 if i == 0 else 2][2], blocks[3 if i == 0 else 5][2])
        block("Skybridge_%d" % i, (x, 0, hy - 10), (360, 1600, 30), mats["concrete_dark"], folder="Blocks")
        for side in (-1, 1):
            block("Skybridge_%d_Rail%d" % (i, side), (x + side * 175, 0, hy + 50), (10, 1600, 100), mats["neon_blue"], folder="Blocks")
    # The relay masts stand in the street at the foot of three blocks, where Halcyon's response teams can reach you too.
    for i, (x, y) in enumerate([(-1800, 420), (600, -420), (3000, 420)]):
        t = spawn(term, "Relay_%d" % i, (x, y, 0), rot(yaw=180), "Gameplay")
        t.set_editor_property("terminal", True)
        t.set_editor_property("display_name", "Relay %d" % (i + 1))
        t.set_editor_property("repair_seconds", 7.0)

    # Street lights, kiosks and barriers on the deck.
    for i, x in enumerate(range(-4200, 4400, 900)):
        for side in (-1, 1):
            y = side * 700
            block("StreetPole_%d_%d" % (i, side), (x, y, 350), (20, 20, 700), mats["gunmetal"], folder="Street")
            block("StreetLamp_%d_%d" % (i, side), (x, y - side * 60, 690), (30, 140, 14), mats["neon_blue"] if i % 2 else mats["neon_orange"], folder="Street")
            town_light("StreetLight_%d_%d" % (i, side), (x, y - side * 80, 620), (110, 160, 255) if i % 2 else (255, 140, 60), 500.0, 1500.0)
    for i, (x, y, yaw) in enumerate([(-2600, 300, 0), (-400, -300, 20), (1700, 200, -10), (2600, -450, 80), (-1200, 450, 45), (900, 350, 0)]):
        block("Kiosk_%d" % i, (x, y, 110), (240, 160, 220), mats["gunmetal"], yaw, folder="Street")
        block("Kiosk_%d_Screen" % i, (x, y, 250), (250, 20, 80), mats["holo"] if i % 2 else mats["holo_orange"], yaw, folder="Street")
    for i, (x, y, yaw) in enumerate([(-3300, -500, 90), (-500, 500, 0), (1300, -300, 90), (2200, 450, 0), (-2100, 0, 90)]):
        jersey("Barrier_%02d" % i, x, y, yaw, mats)

    # The maglev: an elevated rail on the north edge, out over the lake, and its platform.
    for i, x in enumerate(range(-9000, 9001, 1500)):
        block("MaglevPier_%d" % i, (x, 4300, 100), (160, 160, 1100), mats["tower"], folder="Maglev")
    block("MaglevRail", (0, 4300, 680), (18000, 220, 60), mats["gunmetal"], folder="Maglev")
    block("MaglevRailLight", (0, 4190, 690), (18000, 10, 14), mats["neon_orange"], folder="Maglev")
    block("Maglev_Platform", (-3000, 3800, 60), (1600, 700, 120), mats["concrete_dark"], folder="Maglev")
    block("Maglev_Canopy", (-3000, 3800, 520), (1700, 800, 30), mats["tower"], folder="Maglev")
    block("Maglev_Sign", (-3000, 3410, 470), (700, 14, 80), mats["neon_orange"], folder="Maglev")
    block("Maglev_Car", (-3600, 4300, 900), (2600, 300, 360), mats["gunmetal"], folder="Maglev")
    block("Maglev_CarWin", (-3600, 4140, 930), (2400, 10, 90), mats["windows"], folder="Maglev")

    # The courier, and his route through the streets to the maglev (TargetPoints tagged DV_Route_NN).
    spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVCourier"), "Courier", (2000, 400, 100), rot(yaw=180), "Gameplay")
    for i, (x, y) in enumerate([(2000, 400), (2000, -2600), (-600, -2600), (-600, 2600), (-3000, 2600), (-3000, 3700)]):
        p = spawn(unreal.TargetPoint, "Route_%02d" % i, (x, y, 60), folder="Gameplay")
        p.tags = [unreal.Name("DV_Route_%02d" % i)]
    folk = townsperson("Juno_Kade", (-3900, 600, 100), 200, "Juno Kade, data broker", 0, wanders=False)
    folk.set_editor_property("custom_line", "Everything up here has a price, Commander. Yours is a favour. I'll tell you which one later.")

    # Megaspires standing in the lake, holo billboards, and a ringed planet over all of it.
    for i in range(30):
        a = i * 2 * math.pi / 30 + random.uniform(-0.05, 0.05)
        q = random.uniform(1.7, 3.2)
        x, y = math.cos(a) * 6000 * q, math.sin(a) * 4600 * q
        w = random.uniform(900, 1900)
        h = random.uniform(6000, 22000)
        neon_tower("Spire_%02d" % i, x, y, w, w * random.uniform(0.7, 1.2), h, mats, band_every=random.choice([700, 900, 1200]))
        place(sphere, "Spire_%02d_Cap" % i, (x, y, ground(x, y) + h + 200), None, (w / 300.0, w / 300.0, 6.0), mats["neon_blue"] if i % 3 else mats["neon_orange"], "City")
        if i % 4 == 0:
            block("Billboard_%02d" % i, (x * 0.96, y * 0.96, h * 0.55), (40, w * 1.4, w * 0.8), mats["holo"] if i % 8 else mats["holo_orange"],
                  math.degrees(a), folder="City")
    cx, cy, cz, r = -2400000.0, 1600000.0, 900000.0, 420000.0
    place(sphere, "RingedPlanet", (cx, cy, cz), rot(roll=24), (r / 50.0, r / 50.0, r / 50.0), mats["ring_planet"], "Sky")
    place(cyl, "PlanetRing", (cx, cy, cz), rot(roll=24, pitch=8), (r * 2.4 / 50.0, r * 2.4 / 50.0, 0.4), mats["ring"], "Sky")
    log("neonverge built")


# --------------------------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------------------------

def build():
    global CHAMFER, CHAMFER_SIZE
    CHAMFER = lib.load_asset("/Game/LevelPrototyping/Meshes/SM_ChamferCube")
    b = CHAMFER.get_bounds()
    CHAMFER_SIZE = unreal.Vector(b.box_extent.x * 2, b.box_extent.y * 2, b.box_extent.z * 2)

    if lib.does_asset_exist(MAP_PATH):
        levels.load_level("/Game/Maps/BootCamp")      # release the old map's assets so they can be rebuilt
    import_surfaces()
    make_surface_master()
    grey = lib.load_asset("/Game/Dev/M_GreyBox")   # every glow and the C++ kit's parts: Nanite meshes use it too
    flag_usage(grey)
    lib.save_loaded_asset(grey)
    terrain_mat = make_terrain_material_v2()
    rock_mat = make_rock_material_v2()
    mats = {
        "concrete": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Concrete_Bunker", (0.42, 0.40, 0.37), roughness=0.85),
        "concrete_dark": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Concrete_Dark", (0.16, 0.16, 0.16), roughness=0.9),
        "gunmetal": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Gunmetal", (0.12, 0.125, 0.13), metallic=0.45, roughness=0.55),   # painted, not polished
        "rust": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Container_Rust", (0.30, 0.07, 0.035), metallic=0.6, roughness=0.6),
        "navy": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Container_Navy", (0.03, 0.06, 0.13), metallic=0.6, roughness=0.55),
        "olive": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Container_Olive", (0.08, 0.09, 0.04), metallic=0.5, roughness=0.6),
        "hazard": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Hazard", (0.75, 0.42, 0.02), metallic=0.2, roughness=0.5),
        "lamp": glow("MI_Lamp", (1.0, 0.8, 0.55), 40.0),
        "strip_red": glow("MI_Strip_Red", (1.0, 0.12, 0.05), 25.0),
        "strip_cyan": glow("MI_Strip_Cyan", (0.1, 0.7, 1.0), 20.0),
        "lava": glow("MI_Lava", (1.0, 0.32, 0.04), 60.0),
        "neon_pink": glow("MI_Neon_Pink", (1.0, 0.1, 0.6), 45.0),
        "neon_cyan": glow("MI_Neon_Cyan", (0.05, 0.9, 1.0), 45.0),
        "neon_amber": glow("MI_Neon_Amber", (1.0, 0.55, 0.05), 40.0),
        "sign_pink": glow("MI_Sign_Pink", (1.0, 0.15, 0.55), 9.0),
        "sign_cyan": glow("MI_Sign_Cyan", (0.1, 0.8, 1.0), 8.0),
        "sign_amber": glow("MI_Sign_Amber", (1.0, 0.55, 0.12), 10.0),
        "windows_dim": glow("MI_Windows_Dim", (1.0, 0.8, 0.55), 3.0),
        "windows": glow("MI_Windows", (1.0, 0.85, 0.6), 12.0),
        "giant": glow("MI_GasGiant", (0.85, 0.6, 0.38), 3.0),
        "giant_band": glow("MI_GasGiantBand", (0.55, 0.32, 0.18), 2.0),
        "adobe": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Adobe", (0.46, 0.3, 0.19), roughness=0.95),
        "adobe_dark": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Adobe_Dark", (0.26, 0.17, 0.11), roughness=0.95),
        "street": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_PackedEarth", (0.2, 0.12, 0.07), roughness=1.0),
        "wood": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_OldWood", (0.16, 0.08, 0.035), metallic=0.0, roughness=0.8),
        "canvas_red": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Canvas_Red", (0.45, 0.07, 0.04), roughness=0.9),
        "canvas_teal": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Canvas_Teal", (0.04, 0.22, 0.22), roughness=0.9),
        "canvas_sand": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Canvas_Sand", (0.55, 0.42, 0.24), roughness=0.9),
        "brass": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Brass", (0.55, 0.36, 0.12), metallic=1.0, roughness=0.3),
        "copper": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Copper", (0.6, 0.22, 0.1), metallic=1.0, roughness=0.38),
        "brick": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Brick", (0.24, 0.075, 0.045), roughness=0.92),
        "brick_dark": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Brick_Dark", (0.11, 0.04, 0.028), roughness=0.95),
        "soot": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Soot", (0.03, 0.028, 0.026), metallic=0.4, roughness=0.75),
        "canvas_cream": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Canvas_Cream", (0.6, 0.52, 0.38), roughness=0.85),
        "gaslamp": glow("MI_GasLamp", (1.0, 0.62, 0.25), 30.0),
        "clockface": glow("MI_ClockFace", (0.95, 0.88, 0.7), 2.5),
        "ember": glow("MI_Ember", (1.0, 0.35, 0.08), 25.0),
        "cream": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Cream", (0.78, 0.7, 0.56), roughness=0.9),
        "thatch": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_Thatch", (0.45, 0.3, 0.11), roughness=1.0),
        "barn_red": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_BarnRed", (0.42, 0.07, 0.05), roughness=0.85),
        "white_trim": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_WhiteTrim", (0.85, 0.85, 0.8), roughness=0.7),
        "fence": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_FenceWood", (0.36, 0.23, 0.12), metallic=0.0, roughness=0.85),
        "petal_pink": glow("MI_Bloom_Pink", (1.0, 0.45, 0.65), 0.45),
        "petal_yellow": glow("MI_Bloom_Yellow", (1.0, 0.85, 0.3), 0.45),
        "petal_purple": glow("MI_Bloom_Purple", (0.7, 0.45, 1.0), 0.45),
        "petal_white": glow("MI_Bloom_White", (1.0, 1.0, 0.95), 0.4),
        "lantern_pink": glow("MI_Lantern_Pink", (1.0, 0.5, 0.7), 14.0),
        "lantern_gold": glow("MI_Lantern_Gold", (1.0, 0.8, 0.4), 14.0),
        "lantern_sky": glow("MI_Lantern_Sky", (0.5, 0.8, 1.0), 14.0),
        "glasshouse": glow("MI_Glasshouse", (0.62, 0.9, 0.8), 0.7),
        "deck_wet": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_DeckWet", (0.02, 0.024, 0.032), metallic=0.7, roughness=0.18),
        "tower": tinted("/Game/Building/Materials/MI_StdOpaque_Concrete", "MI_TowerDark", (0.03, 0.033, 0.045), roughness=0.6),
        "neon_blue": glow("MI_Neon_Blue_V", (0.12, 0.45, 1.0), 14.0),
        "neon_orange": glow("MI_Neon_Orange_V", (1.0, 0.42, 0.05), 14.0),
        "holo": glow("MI_Holo_V", (0.15, 0.8, 1.0), 2.0),
        "holo_orange": glow("MI_HoloOrange_V", (1.0, 0.5, 0.12), 2.0),
        "ring_planet": glow("MI_RingPlanet", (0.85, 0.45, 0.25), 2.2),
        "ring": glow("MI_PlanetRing", (0.5, 0.6, 0.85), 1.4),
    }
    terrain = make_terrain()
    rocks = [make_rock(i) for i in range(6)]

    # Rebuild in place when the map exists (deleting a map package that was loaded this session fails).
    if lib.does_asset_exist(MAP_PATH):
        if not levels.load_level(MAP_PATH):
            raise RuntimeError("Could not load " + MAP_PATH)
        actors.destroy_actors([a for a in actors.get_all_level_actors() if not isinstance(a, unreal.WorldSettings)])
    elif not levels.new_level(MAP_PATH):
        raise RuntimeError("Could not create " + MAP_PATH)

    town = "town" in B["extras"]
    brass = "brass" in B["extras"]
    vale = "vale" in B["extras"]
    verge = "verge" in B["extras"]

    # --- Terrain and rocks --------------------------------------------------------------
    global TERRAIN_ACTOR
    TERRAIN_ACTOR = None
    moon = place(terrain, "MoonTerrain", (0, 0, 0), material=terrain_mat, folder="Terrain")
    if frontier():
        TERRAIN_ACTOR = moon
    if "harbour" not in B["extras"] and not verge and "ocean" not in B["extras"]:
        # Plains out to the horizon around the 600 m terrain tile, so the land doesn't end when a Raven climbs.
        edge, far, top = (FRONTIER_R + 7500.0) if frontier() else 29500.0, 1500000.0, 400.0
        if frontier():
            top = ground(FRONTIER_R + 7900.0, 0) - 300.0     # the plains meet the foot of the far range
        for name, cx, cy, sx, sy in (("N", 0, (edge + far) / 2, 2 * far, far - edge), ("S", 0, -(edge + far) / 2, 2 * far, far - edge),
                                     ("E", (edge + far) / 2, 0, far - edge, 2 * edge), ("W", -(edge + far) / 2, 0, far - edge, 2 * edge)):
            # A plain cube: the chamfered block's bevel would grow kilometres wide at this scale.
            place(lib.load_asset("/Engine/BasicShapes/Cube"), "Plains_" + name, (cx, cy, top - 200), None, (sx / 100.0, sy / 100.0, 4.0), terrain_mat, "Terrain")

    # Boulders as cover across the approach, plus big outcrops on the slopes.
    cover_rocks = [(-2600, -1300), (-2300, 900), (-1600, -300), (-900, 1500), (-700, -1600), (-200, 400),
                   (300, -900), (700, 1700), (1100, -2100), (-3300, 300), (-1200, -2600), (200, 2600)]
    for i, (x, y) in enumerate([] if town or brass or vale or verge else cover_rocks):
        s = random.uniform(1.1, 1.8)
        place(random.choice(rocks), "CoverRock_%02d" % i, (x, y, ground(x, y) - 10), rot(yaw=random.uniform(0, 360)),
              (s * random.uniform(0.9, 1.4), s, s * random.uniform(0.8, 1.1)), rock_mat, "Rocks")
    for i in range(0 if verge else 90):
        ang = random.uniform(0, 2 * math.pi)
        q = random.uniform(1.0, 1.9)
        x, y = math.cos(ang) * 5600 * q, math.sin(ang) * 4300 * q
        s = random.uniform(2.5, 6.0)
        # Tall, half-buried spires and crags read as eroded rock instead of floating slabs.
        place(random.choice(rocks), "Outcrop_%02d" % i, (x, y, ground(x, y) - 30 * s), rot(pitch=random.uniform(-8, 8), yaw=random.uniform(0, 360), roll=random.uniform(-8, 8)),
              (s * random.uniform(0.7, 1.1), s * random.uniform(0.7, 1.1), s * random.uniform(1.2, 2.4)), rock_mat, "Rocks")

    # --- Hearthbound compound (east) ----------------------------------------------------
    bx, by = 3000.0, 0.0
    if not town and not brass and not vale and not verge and "walker" not in B["extras"]:   # the Ironstride's loop needs the plain clear
        bz = ground(bx, by)
        # Bunker: thick walls with a doorway facing west, roof slab with overhang, glowing strips.
        block("Bunker_Floor", (bx, by, bz + 10), (1400, 1000, 30), mats["concrete_dark"])
        block("Bunker_WallN", (bx, by + 480, bz + 220), (1400, 60, 440), mats["concrete"])
        block("Bunker_WallS", (bx, by - 480, bz + 220), (1400, 60, 440), mats["concrete"])
        block("Bunker_WallE", (bx + 680, by, bz + 220), (60, 1000, 440), mats["concrete"])
        block("Bunker_WallW_A", (bx - 680, by + 330, bz + 220), (60, 340, 440), mats["concrete"])
        block("Bunker_WallW_B", (bx - 680, by - 330, bz + 220), (60, 340, 440), mats["concrete"])
        block("Bunker_Lintel", (bx - 680, by, bz + 400), (60, 320, 80), mats["concrete"])
        block("Bunker_Roof", (bx, by, bz + 470), (1600, 1200, 60), mats["concrete_dark"])
        block("Bunker_Strip_W", (bx - 712, by, bz + 352), (6, 300, 10), mats["strip_red"])
        block("Bunker_Strip_N", (bx, by + 512, bz + 420), (1300, 6, 8), mats["strip_red"])
        block("Bunker_Vent", (bx + 300, by - 200, bz + 540), (300, 260, 80), mats["gunmetal"])
        inner = spawn(unreal.PointLight, "Bunker_Light", (bx, by, bz + 380), folder="Lights")
        setp(inner.point_light_component, "intensity_units", unreal.LightUnits.CANDELAS)
        setp(inner.point_light_component, "intensity", 600.0)
        setp(inner.point_light_component, "light_color", unreal.Color(r=255, g=60, b=40, a=255))
        setp(inner.point_light_component, "attenuation_radius", 1400.0)

        # Comms tower with a blinking-red top light.
        tx, ty = bx + 1100, by + 900
        tz = ground(tx, ty)
        for i, (ox, oy) in enumerate([(-80, -80), (80, -80), (-80, 80), (80, 80)]):
            block("Tower_Leg%d" % i, (tx + ox, ty + oy, tz + 900), (18, 18, 1800), mats["gunmetal"], folder="Tower")
        for h in range(200, 1800, 300):
            block("Tower_Brace%d" % h, (tx, ty, tz + h), (180, 180, 10), mats["gunmetal"], folder="Tower")
        block("Tower_Dish", (tx, ty, tz + 1850), (260, 40, 160), mats["gunmetal"], 30, folder="Tower")
        block("Tower_Beacon", (tx, ty, tz + 1950), (30, 30, 30), mats["strip_red"], folder="Tower")
        beacon = spawn(unreal.PointLight, "Tower_BeaconLight", (tx, ty, tz + 1960), folder="Lights")
        setp(beacon.point_light_component, "intensity_units", unreal.LightUnits.CANDELAS)
        setp(beacon.point_light_component, "intensity", 400.0)
        setp(beacon.point_light_component, "light_color", unreal.Color(r=255, g=30, b=20, a=255))
        setp(beacon.point_light_component, "attenuation_radius", 900.0)

        # Containers, barriers and sandbag lines around the compound and across no-man's land.
        container("Container_A", bx - 1500, by + 1300, 75, mats["rust"], mats)
        container("Container_B", bx - 1400, by - 1500, 100, mats["navy"], mats)
        container("Container_C", bx + 200, by - 1400, 0, mats["olive"], mats)
        container("Container_D", bx + 200, by - 1400, 0, mats["rust"], mats, stacked=True)
        container("Container_E", bx - 300, by + 1500, 10, mats["navy"], mats)
        container("Container_F", -800, -500, 35, mats["olive"], mats)
        container("Container_G", 600, 1100, -20, mats["rust"], mats)
        for i, (x, y, yaw) in enumerate([(bx - 1100, by - 300, 90), (bx - 1100, by + 400, 90), (bx - 2000, by + 100, 80),
                                         (1200, -700, 60), (1300, 600, 110), (-300, 1100, 0), (-1900, -800, 20), (200, -2000, 70)]):
            jersey("Barrier_%02d" % i, x, y, yaw, mats)

        # v0.47: CINDER's neon on the bunker: roof-edge strips, a holo billboard on the roof, light on the tower.
        N = neon_mats()
        block("Bunker_NeonE", (bx + 812, by, bz + 470), (6, 1200, 14), N["pink"])
        block("Bunker_NeonW", (bx - 812, by, bz + 470), (6, 1200, 14), N["cyan"])
        block("Bunker_NeonS", (bx, by - 612, bz + 470), (1600, 6, 14), N["pink"])
        block("Bunker_Billboard", (bx - 200, by + 300, bz + 720), (20, 700, 360), N["holo_pink"], 0)
        block("Bunker_BillboardFrame", (bx - 200, by + 300, bz + 905), (30, 720, 14), N["violet"], 0)
        for i in range(3):
            block("Tower_Neon%d" % i, (bx + 1100, by + 900, bz + 500 + i * 500), (200, 200, 10), N["cyan"], 0, folder="Tower")
        floodlight("Flood_N", bx - 900, by + 900, 200, mats)
        floodlight("Flood_S", bx - 900, by - 900, 160, mats)
        floodlight("Flood_W", -200, 2300, 250, mats)
        build_fieldworks(mats, bx, by)

    # --- Gameplay -----------------------------------------------------------------------
    start = (-2900, 300) if town else (-4300, 0)
    spawn(unreal.PlayerStart, "PlayerStart", (start[0], start[1], ground(*start) + 110), rot(yaw=0))
    if not town:
        soldier = unreal.load_class(None, "/Script/DeltaVDominion.DVSoldierCharacter")
        enemy_spots = [(bx - 900, by - 250), (bx - 900, by + 450), (bx - 1300, by + 1000), (bx - 1200, by - 1100),
                       (bx - 300, by + 1250), (bx - 450, by), (1300, -500), (1400, 800)]
        if verge:
            # Halcyon's rented war-frames, spread through the streets between the blocks.
            enemy_spots = [(-700, 260), (600, -60), (1600, 500), (-1000, -700), (2600, -300), (200, -1200), (300, 600), (1100, -600)]   # none within 30 m of the start
        if vale:
            # Nana Bramble's helper bots, frightened by the storm and the Static, around the square and the cottages.
            enemy_spots = [(1200, -300), (1500, 900), (300, 1300), (-600, -1000), (2200, 500), (800, -1500)]
        if brass:
            # The Guild's clockwork constables, rewound to shoot uniforms: around the square and the Steamheart's yard.
            enemy_spots = [(2300, -650), (2400, 750), (1700, 1050), (1800, -1050), (900, -400), (1000, 600), (-200, 850), (0, -800)]
        pickets = []
        if not (town or brass or vale or verge or "walker" in B["extras"]):
            # Encounter pacing: a light forward picket (2) about halfway out, dug in behind barriers, before the
            # mid line (2) and the compound (6). Spike, rest, bigger spike.
            # The picket watches the flanks, not the landing zone: you can close in quietly and take it with a
            # takedown, or open fire and start the fight on your terms.
            for k, (px, py) in enumerate(((-400, -650), (-300, 700))):
                pickets.append((px, py, -90 if py < 0 else 90))
                jersey("Picket_Barrier_%d" % k, px, py + (-160 if py < 0 else 160), 0, mats)
            # A landmark you can steer by from anywhere: a red beacon column over the objective.
            gz0 = ground(bx, by)
            block("Objective_Beacon", (bx + 200, by, gz0 + 3600), (36, 36, 6000), mats["strip_red"], folder="Landmark")
            block("Objective_BeaconCap", (bx + 200, by, gz0 + 6650), (140, 140, 140), mats["strip_red"], folder="Landmark")
        for i, (x, y, yaw) in enumerate(pickets):
            e = spawn(soldier, "Picket_%02d" % i, (x, y, ground(x, y) + 105), rot(yaw=yaw), "Enemies")
            e.set_editor_property("team_id", 2)
        for i, (x, y) in enumerate(enemy_spots):
            e = spawn(soldier, ("Constable_%02d" if brass else "HelperBot_%02d" if vale else "Hearthbound_%02d") % i, (x, y, ground(x, y) + 105), rot(yaw=180), "Enemies")
            e.set_editor_property("team_id", 2)
            if vale:
                e.set_editor_property("helper_bot", True)
            if brass:
                e.set_editor_property("clockwork", True)

        # --- Free Ports salvage contracts: optional, off the main path ------------------------------------
        salvage = unreal.load_class(None, "/Script/DeltaVDominion.DVSalvage")
        placed = 0
        for i in range(60):
            ang = random.uniform(0, 2 * math.pi)
            q = random.uniform(0.45, 0.85)
            x, y = math.cos(ang) * 5600 * q, math.sin(ang) * 4300 * q
            if not clear_of_gameplay(x, y) or ("harbour" in B["extras"] and abs(x) < 1500):
                continue
            spawn(salvage, "Salvage_%d" % placed, (x, y, ground(x, y) + 5), rot(yaw=random.uniform(0, 360)), "Contracts")
            placed += 1
            if placed >= 3:
                break
        log("salvage contracts %d" % placed)

    # --- Accord vehicles at the landing zone, and the Kestrel overhead ------------------------------
    ltv = unreal.load_class(None, "/Script/DeltaVDominion.DVGroundVehicle")
    tank = unreal.load_class(None, "/Script/DeltaVDominion.DVTank")
    gunship = unreal.load_class(None, "/Script/DeltaVDominion.DVGunship")
    kestrel = unreal.load_class(None, "/Script/DeltaVDominion.DVKestrel")
    if not town and not vale and not verge:   # no gun trucks in the Vale; the Verge's streets are too tight
        spawn(ltv, "LTV_Jackal", (-3700, 950, ground(-3700, 950) + 120), rot(yaw=10), "Vehicles")
        if not brass and not vale and not verge:   # the Guild allows no armour in its streets, and Nana none in her fields
            spawn(tank, "Tank_Sabre", (-3800, -1050, ground(-3800, -1050) + 140), rot(yaw=-5), "Vehicles")
    bike = unreal.load_class(None, "/Script/DeltaVDominion.DVHoverbike")
    for i, (bx, by) in enumerate([(2900, -650), (2600, -650)] if town else [(-3300, 300), (-3300, -300)]):
        spawn(bike, "Hoverbike_%d" % i, (bx, by, ground(bx, by) + 160), rot(yaw=8), "Vehicles")
    px, py = (-3600, -1300) if town else (-5000, 2300)
    pz = ground(px, py)
    block("LZ_Pad", (px, py, pz + 15), (1600, 1600, 40), mats["concrete_dark"], folder="Vehicles")
    for i, (ox, oy) in enumerate([(-740, -740), (740, -740), (-740, 740), (740, 740)]):
        block("LZ_Light%d" % i, (px + ox, py + oy, pz + 40), (40, 40, 20), mats["strip_cyan"], folder="Vehicles")
    spawn(gunship, "Gunship_Raven", (px, py, pz + 200), rot(yaw=90 if town else 30), "Vehicles")
    spawn(kestrel, "TAS_Kestrel", (230000, 70000, 50000), rot(yaw=110), "Vehicles")   # 2.4 km east, 500 m up: on the horizon over the compound

    nav = spawn(unreal.NavMeshBoundsVolume, "NavMeshBounds", (0, 0, 300), folder="Navigation")
    ext = nav.get_actor_bounds(False)[1]
    if ext.x > 1.0:
        nav.set_actor_scale3d(unreal.Vector(5600.0 / ext.x, 4200.0 / ext.y, 1200.0 / ext.z))
    spawn(unreal.RecastNavMesh, "RecastNavMesh-Default", (0, 0, 0), folder="Navigation")

    # Showcase cameras ("DVShowcase N").
    shots = [((-3300, 0, 320), (2400, 0, 250)),                # 0: down Rook's Rest main street at golden hour
             ((750, -380, 200), (-150, 900, 330)),             # 1: the Rusty Rook cantina and the job board
             ((4600, 3400, 1200), (-700, -400, 100)),          # 2: the town from the dunes, sun behind the camera
             ((900, -150, 170), (1500, -700, 180)),            # 3: a market stall up close
             ((-3000, -2300, 260), (-3600, -1300, 220))] if town else [
             ((-3300, 0, 320), (2400, 0, 420)),               # 0: down the Valve Quarter's main street toward the Steamheart
             ((1550, -520, 190), (2250, 0, 260)),             # 1: the pressure manifold in the foundry yard
             ((-4800, -4600, 1900), (0, -600, 900)),          # 2: over the rooftops, the moored airship in the haze
             ((-1850, -300, 200), (-600, 2300, 1300)),        # 3: gas lamps and the clock tower
             ((1100, 1000, 200), (3600, 0, 1700))] if brass else [
             ((-2200, 900, 380), (600, -200, 400)),           # 0: across the festival square to the maypole and the glasshouse
             ((-700, -700, 260), (-2000, -1500, 120)),        # 1: the barn and the puffbot pen
             ((-4700, -4200, 2100), (300, 300, 300)),         # 2: the whole vale from the hills
             ((-600, 1700, 220), (-900, 2300, 700)),          # 3: a storm-broken windpump
             ((-1200, -2700, 240), (900, -1900, 60))] if vale else [
             ((-3600, 0, 260), (2400, 0, 700)),                # 0: down the broker street, spires beyond
             ((-2500, -250, 300), (-1800, 420, 420)),          # 1: a relay mast in the street
             ((-6400, -5200, 2600), (0, 0, 2400)),             # 2: the district from over the lake, the ringed planet above
             ((-2400, 3000, 260), (-3000, 3800, 500)),         # 3: the maglev platform
             ((2600, -2800, 200), (2000, 600, 600))] if verge else [((-2400, -2900, 700), (2600, 200, 150)),        # 0: overwatch over the approach toward the compound at dusk
             ((-2200, -1500, 220), (2600, 300, 220)),        # 1: low, behind the boulders, looking at the bunker
             ((5600, 2600, 900), (-800, -400, 0)),           # 2: reverse from behind the compound, sun in the lens
             ((bx - 1700, by - 700, 170), (bx - 600, by + 100, 250)),  # 3: close on the bunker doorway
             ((-2500, 1900, 170), (-4200, 300, 140))]          # 4: the landing zone: LTV, tank and gunship up close
    for i, (eye, target) in enumerate(shots):
        cam = spawn(unreal.CameraActor, "ShowcaseCam_%d" % i, (eye[0], eye[1], eye[2] + ground(eye[0], eye[1])), folder="Cameras")
        cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(eye[0], eye[1], eye[2] + ground(eye[0], eye[1])),
                                                                        unreal.Vector(target[0], target[1], target[2] + ground(target[0], target[1]))), False)
        cam.tags = [unreal.Name("Showcase%d" % i)]
        cc = cam.camera_component
        setp(cc, "field_of_view", 62.0)

    # --- Sky, sun, fog, post ------------------------------------------------------------
    sun = spawn(unreal.DirectionalLight, "Sun", (0, 0, 2000), rot(pitch=B["sun"][0], yaw=B["sun"][1]), "Lighting")
    sl = sun.light_component
    setp(sl, "atmosphere_sun_light", True)
    setp(sl, "intensity", B["sun_lux"])
    setp(sl, "light_color", unreal.Color(r=B["sun_color"][0], g=B["sun_color"][1], b=B["sun_color"][2], a=255))
    setp(sl, "enable_light_shaft_bloom", True)
    setp(sl, "bloom_scale", 0.08)
    setp(sl, "volumetric_scattering_intensity", 2.0)
    setp(sl, "light_source_angle", 0.9)          # soft-edged sun shadows, as a real sun casts (v0.40)
    setp(sl, "shadow_cascade_bias_distribution", 1.0)
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    if B["atmosphere"]:
        sky_atmo = spawn(unreal.SkyAtmosphere, "SkyAtmosphere", (0, 0, 0), folder="Lighting")
        ac = sky_atmo.get_component_by_class(unreal.SkyAtmosphereComponent)
        setp(ac, "mie_scattering_scale", B["mie"])      # dust / haze level
        setp(ac, "mie_anisotropy", 0.8)

    sky = spawn(unreal.SkyLight, "SkyLight", (0, 0, 800), folder="Lighting")
    setp(sky.light_component, "real_time_capture", B["atmosphere"] or B["clouds"])   # real-time capture needs a sky to capture
    setp(sky.light_component, "intensity", B["sky_light"])
    sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    fog = spawn(unreal.ExponentialHeightFog, "HeightFog", (0, 0, -200), folder="Lighting")
    fc = fog.component
    setp(fc, "fog_density", B["fog"])
    setp(fc, "fog_height_falloff", 0.2)
    setp(fc, "fog_inscattering_luminance", unreal.LinearColor(B["fog_color"][0], B["fog_color"][1], B["fog_color"][2], 1.0))
    setp(fc, "enable_volumetric_fog", True)
    setp(fc, "volumetric_fog_scattering_distribution", 0.75)
    setp(fc, "volumetric_fog_albedo", unreal.Color(r=255, g=220, b=190, a=255))
    setp(fc, "volumetric_fog_extinction_scale", 0.6)
    setp(fc, "fog_cutoff_distance", 2000000.0)   # fog stops at 20 km, so the star sky beyond it stays clear
    # v0.40 atmospheric depth: a second, low fog layer that pools in the hollows, and the sun glowing through the haze.
    second = unreal.ExponentialHeightFogData()
    second.set_editor_property("fog_density", B["fog"] * 0.9)
    second.set_editor_property("fog_height_falloff", 1.1)
    second.set_editor_property("fog_height_offset", -150.0)
    setp(fc, "second_fog_data", second)
    sc = B["sun_color"]
    setp(fc, "directional_inscattering_luminance", unreal.LinearColor(sc[0] / 255.0 * 0.6, sc[1] / 255.0 * 0.6, sc[2] / 255.0 * 0.6, 1.0))
    setp(fc, "directional_inscattering_exponent", 7.0)
    setp(fc, "directional_inscattering_start_distance", 1500.0)
    if B["clouds"]:
        spawn(unreal.VolumetricCloud, "Clouds", (0, 0, 0), folder="Lighting")

    pp = spawn(unreal.PostProcessVolume, "GlobalPost", (0, 0, 0), folder="Lighting")
    pp.set_editor_property("unbound", True)
    s = pp.settings

    def setpp(name, value):
        try:
            s.set_editor_property("override_" + name, True)
            s.set_editor_property(name, value)
        except Exception as err:   # property names drift between engine versions; skip rather than fail
            log("post setting skipped: %s (%s)" % (name, err))

    setpp("auto_exposure_bias", B["exposure"])
    setpp("color_saturation", unreal.Vector4(1.0, 1.0, 1.0, B["saturation"]))
    setpp("color_contrast", unreal.Vector4(1.0, 1.0, 1.0, B["contrast"]))
    setpp("bloom_intensity", 0.9)
    setpp("bloom_threshold", 1.2)
    setpp("lens_flare_intensity", 0.15)
    setpp("vignette_intensity", 0.5)
    setpp("film_grain_intensity", 0.12)
    setpp("scene_fringe_intensity", 0.25)
    setpp("motion_blur_amount", 0.35)
    setpp("ambient_occlusion_intensity", 0.6)
    setpp("lumen_final_gather_quality", 2.0)
    setpp("lumen_reflection_quality", 2.0)
    setpp("lumen_scene_lighting_quality", 2.0)
    setpp("lumen_ray_lighting_mode", unreal.LumenRayLightingModeOverride.HIT_LIGHTING_FOR_REFLECTIONS)
    # v0.40 grade: cool the shadows and warm the highlights toward this world's light, keep detail in both with local
    # exposure, and a little more ambient occlusion so things sit on the ground.
    L = look()
    setpp("color_gain_shadows", unreal.Vector4(L["shadows"][0], L["shadows"][1], L["shadows"][2], 1.0))
    setpp("color_gain_highlights", unreal.Vector4(L["highlights"][0], L["highlights"][1], L["highlights"][2], 1.0))
    setpp("color_contrast_shadows", unreal.Vector4(1.0, 1.0, 1.0, 1.06))
    setpp("local_exposure_highlight_contrast_scale", 0.8)
    setpp("local_exposure_shadow_contrast_scale", 0.85)
    setpp("local_exposure_detail_strength", 1.15)
    setpp("ambient_occlusion_radius", 220.0)
    setpp("ambient_occlusion_intensity", 0.7)
    setpp("lumen_scene_detail", 2.0)
    pp.settings = s

    # The world coat every structure, vehicle and rock picks up (MPC_DVWorld, set by ADVWorldLook at runtime).
    look_cls = unreal.load_class(None, "/Script/DeltaVDominion.DVWorldLook")
    if look_cls:
        wl = spawn(look_cls, "WorldLook", (0, 0, 600), folder="Lighting")
        sa = B["sand_a"]
        wl.set_editor_property("dust_color", unreal.LinearColor(min(1.0, sa[0] * 1.15), min(1.0, sa[1] * 1.15), min(1.0, sa[2] * 1.15), 1.0))
        wl.set_editor_property("dust", L["dust"])
        wl.set_editor_property("snow", L["snow"])
        wl.set_editor_property("wet", L["wet"])

    build_extras(mats, rocks, rock_mat)
    build_horizon(rocks, rock_mat)
    if not (town or brass or vale or verge):
        build_vignettes(mats)
    biome_name = [k for k, v in BIOMES.items() if v is B][0]
    if biome_name in WEATHER:
        name, scale, tint = WEATHER[biome_name]
        w = spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVWeather"), "Weather", (0, 0, 500), folder="Gameplay")
        w.set_editor_property("front_name", name)
        w.set_editor_property("fog_scale", scale)
        w.set_editor_property("front_color", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    build_scatter(rocks, rock_mat)
    if frontier():
        build_frontier(mats, rocks, rock_mat)
    build_skyline(mats)
    if brass:
        build_brasshaven(mats)
    if vale:
        build_hollyhock(mats)
    if verge:
        build_neonverge(mats)
    if town:
        build_town(mats)
    if "walker" in B["extras"]:
        # The Ironstride strides a loop around the centre of the plain (see ADVWalker).
        spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVWalker"), "Ironstride", (0, 0, ground(0, 0) + 2200), rot(), "Gameplay")

    if not levels.save_current_level():
        raise RuntimeError("Could not save " + MAP_PATH)
    unreal.SystemLibrary.execute_console_command(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), "RebuildNavigation")
    log("OK actors=%d" % len(actors.get_all_level_actors()))


# --------------------------------------------------------------------------------------------
# The frontier (v0.46): open country around the operation, CINDER sites to take, a sci-fi skyline
# --------------------------------------------------------------------------------------------

_NEON = {}
SITE_NAMES = ["Kappa", "Sigma", "Vesper", "Halcyon", "Orrin", "Tessaract", "Lumen", "Cobalt", "Nyx", "Argent"]
SITE_LINES = {
    "spire": "The relay's dark. CINDER's blind on this side of the valley.",
    "forge": "Forge outpost's cold. That's one less frame off the line.",
    "lander": "Black box recovered. Their supply route's on it.",
    "obelisk": "Signal obelisk silenced. Whatever it was saying, it's stopped.",
}


def neon_mats():
    if "neon" not in _NEON:
        _NEON["neon"] = {
            "pink": glow("MI_Neon_Pink", (1.0, 0.1, 0.6), 45.0),
            "cyan": glow("MI_Neon_Cyan", (0.05, 0.9, 1.0), 45.0),
            "violet": glow("MI_Neon_Violet", (0.55, 0.15, 1.0), 40.0),
            "holo": glow("MI_Holo_V", (0.15, 0.8, 1.0), 2.0),
            "holo_pink": glow("MI_HoloPink", (1.0, 0.2, 0.7), 2.2),
            "black": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_Obsidian", (0.012, 0.012, 0.016), metallic=0.8, roughness=0.22),
            "panel": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_SciPanel", (0.2, 0.21, 0.23), metallic=0.75, roughness=0.32),
            "white": tinted("/Game/Building/Materials/MI_StdOpaque_Brushed", "MI_SciWhite", (0.62, 0.63, 0.65), metallic=0.3, roughness=0.35),
        }
    return _NEON["neon"]


def site_light(label, loc, color, candelas, radius):
    l = spawn(unreal.PointLight, label, loc, folder="Frontier")
    pc = l.point_light_component
    setp(pc, "intensity_units", unreal.LightUnits.CANDELAS)
    setp(pc, "intensity", candelas)
    setp(pc, "light_color", unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255))
    setp(pc, "attenuation_radius", radius)
    setp(pc, "cast_shadows", False)
    return l


def site_spire(tag, x, y, mats, N):
    """A CINDER relay spire: a hexagonal plinth, a 70 m tapering mast ringed with neon, a holo panel at its foot."""
    gz = ground(x, y)
    block(tag + "_Plinth", (x, y, gz + 60), (1800, 1800, 160), N["panel"], 30, folder="Frontier")
    block(tag + "_Plinth2", (x, y, gz + 170), (1100, 1100, 90), N["black"], 0, folder="Frontier")
    h, w, z = 0.0, 520.0, gz + 215
    k = 0
    while h < 7000:
        seg = 900.0
        block("%s_Mast%d" % (tag, k), (x, y, z + seg / 2), (w, w, seg), N["black"] if k % 2 else N["panel"], 45 * (k % 2), folder="Frontier")
        block("%s_Ring%d" % (tag, k), (x, y, z + seg - 40), (w + 60, w + 60, 26), N["pink"] if k % 2 else N["cyan"], 45 * (k % 2), folder="Frontier")
        z += seg
        h += seg
        w *= 0.82
        k += 1
    block(tag + "_Tip", (x, y, z + 300), (40, 40, 600), N["pink"], folder="Frontier")
    site_light(tag + "_TipLight", (x, y, z + 650), (1.0, 0.15, 0.6), 4000.0, 6000.0)
    site_light(tag + "_BaseLight", (x + 600, y, gz + 500), (0.1, 0.8, 1.0), 900.0, 2600.0)
    block(tag + "_Holo", (x + 700, y - 300, gz + 420), (20, 560, 340), N["holo_pink"], 0, folder="Frontier")
    for i in range(3):
        a = math.radians(120 * i + 20)
        px, py = x + math.cos(a) * 1500, y + math.sin(a) * 1500
        block("%s_Pylon%d" % (tag, i), (px, py, ground(px, py) + 250), (140, 140, 500), N["panel"], 120 * i, folder="Frontier")
        block("%s_PylonCap%d" % (tag, i), (px, py, ground(px, py) + 520), (160, 160, 30), N["cyan"], 120 * i, folder="Frontier")


def site_forge(tag, x, y, mats, N):
    """A CINDER forge outpost: prefab modules round a landing pad, neon trim, a frame on the line."""
    gz = ground(x, y)
    block(tag + "_Pad", (x, y, gz + 20), (1500, 1500, 50), mats["concrete_dark"], 0, folder="Frontier")
    for i, (ox, oy) in enumerate([(-700, -700), (700, -700), (-700, 700), (700, 700)]):
        block("%s_PadLight%d" % (tag, i), (x + ox, y + oy, gz + 50), (50, 50, 20), N["cyan"], folder="Frontier")
    for i, (ox, oy, w, d, hh, yaw) in enumerate([(-1500, 900, 1200, 700, 600, 10), (1400, 1000, 900, 900, 800, -15), (1300, -1300, 1300, 600, 520, 30)]):
        mx, my = x + ox, y + oy
        mz = ground(mx, my)
        block("%s_Module%d" % (tag, i), (mx, my, mz + hh / 2), (w, d, hh), N["white"] if i % 2 else N["panel"], yaw, folder="Frontier")
        block("%s_ModuleTrim%d" % (tag, i), (mx, my, mz + hh - 40), (w + 16, d + 16, 14), N["pink"] if i % 2 else N["violet"], yaw, folder="Frontier")
        block("%s_ModuleSign%d" % (tag, i), (mx, my, mz + hh + 160), (w * 0.6, 14, 180), N["holo"], yaw, folder="Frontier")
        site_light("%s_ModuleLight%d" % (tag, i), (mx, my, mz + hh + 200), (1.0, 0.2, 0.7), 500.0, 1800.0)
    container(tag + "_Crate", x - 300, y - 1400, 70, mats["navy"], mats)
    floodlight(tag + "_Flood", x - 1200, y - 600, 30, mats)


def site_lander(tag, x, y, mats, N):
    """A crashed CINDER lander: a tilted wedge hull dug into a scorched furrow, fires still burning."""
    gz = ground(x, y)
    yaw = random.uniform(0, 360)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    block(tag + "_Furrow", (x - c * 1400, y - s_ * 1400, gz - 30), (3200, 900, 120), mats["concrete_dark"], yaw, folder="Frontier")
    hull = place(CHAMFER, tag + "_Hull", (x, y, gz + 260), rot(pitch=-14, yaw=yaw, roll=16), (2400 / CHAMFER_SIZE.x, 900 / CHAMFER_SIZE.y, 620 / CHAMFER_SIZE.z), N["panel"], "Frontier")
    place(CHAMFER, tag + "_Spine", (x, y, gz + 600), rot(pitch=-14, yaw=yaw, roll=16), (1900 / CHAMFER_SIZE.x, 300 / CHAMFER_SIZE.y, 200 / CHAMFER_SIZE.z), N["black"], "Frontier")
    for k, side in enumerate((-1, 1)):
        wx, wy = x - s_ * side * 900, y + c * side * 900
        place(CHAMFER, "%s_Wing%d" % (tag, k), (wx, wy, ground(wx, wy) + 120), rot(pitch=4, yaw=yaw + side * 25, roll=side * 18),
              (1300 / CHAMFER_SIZE.x, 500 / CHAMFER_SIZE.y, 50 / CHAMFER_SIZE.z), N["black"], "Frontier")
    block(tag + "_Engine", (x - c * 1150, y - s_ * 1150, gz + 280), (220, 520, 220), N["violet"], yaw, folder="Frontier")
    for k in range(3):
        fx, fy = x + random.uniform(-900, 900), y + random.uniform(-900, 900)
        site_light("%s_Fire%d" % (tag, k), (fx, fy, ground(fx, fy) + 120), (1.0, 0.42, 0.1), 1400.0, 1500.0)
        block("%s_Ember%d" % (tag, k), (fx, fy, ground(fx, fy) + 10), (160, 160, 20), mats["ember"] if "ember" in mats else N["pink"], random.uniform(0, 90), folder="Frontier")


def site_obelisk(tag, x, y, mats, N):
    """A CINDER signal obelisk: a 40 m black monolith with glowing seams, inside a ring of standing pylons."""
    gz = ground(x, y)
    block(tag + "_Mono", (x, y, gz + 2000), (700, 260, 4200), N["black"], 15, folder="Frontier")
    for k, z in enumerate(range(400, 4000, 700)):
        block("%s_Seam%d" % (tag, k), (x, y, gz + z), (712, 272, 18), N["cyan"], 15, folder="Frontier")
    block(tag + "_SeamV", (x, y, gz + 2000), (720, 20, 4000), N["violet"], 15, folder="Frontier")
    site_light(tag + "_Glow", (x, y - 600, gz + 900), (0.1, 0.85, 1.0), 2500.0, 4000.0)
    for i in range(8):
        a = math.radians(45 * i)
        px, py = x + math.cos(a) * 1700, y + math.sin(a) * 1700
        hh = random.uniform(500, 900)
        block("%s_Stone%d" % (tag, i), (px, py, ground(px, py) + hh / 2 - 40), (180, 120, hh), N["black"], 45 * i + 90, folder="Frontier")
        block("%s_StoneCap%d" % (tag, i), (px, py, ground(px, py) + hh - 30), (190, 130, 14), N["pink"], 45 * i + 90, folder="Frontier")


SITES = [("spire", "Relay Spire", site_spire), ("forge", "Forge Outpost", site_forge),
         ("lander", "Crashed Lander", site_lander), ("obelisk", "Signal Obelisk", site_obelisk)]


def build_frontier(mats, rocks, rock_mat):
    """Open country out to the far range: four CINDER sites, each a side mission with its own garrison and a neon
    trail of path pylons back to the operation; rocks, outcrops and clutter all the way out."""
    N = neon_mats()
    soldier = unreal.load_class(None, "/Script/DeltaVDominion.DVSoldierCharacter")
    site_cls = unreal.load_class(None, "/Script/DeltaVDominion.DVFrontierSite")
    scatter_cls = unreal.load_class(None, "/Script/DeltaVDominion.DVScatter")
    names = list(SITE_NAMES)
    random.shuffle(names)
    base = random.uniform(0, 90)
    order = list(SITES)
    random.shuffle(order)
    for i, (kind, title, builder) in enumerate(order):
        a = math.radians(base + 90 * i + random.uniform(-20, 20))
        r = random.uniform(32000, 72000)
        x, y = math.cos(a) * r, math.sin(a) * r
        tag = "Site_%s" % kind
        builder(tag, x, y, mats, N)
        site_dressing(tag, x, y, mats, N)
        name = "%s %s" % (title, names[i])
        gz = ground(x, y)
        if site_cls:
            site = spawn(site_cls, tag, (x, y, gz + 200), folder="Frontier")
            site.set_editor_property("site_name", name)
            site.set_editor_property("secured_line", SITE_LINES[kind])
            site.set_editor_property("requisition", 60 + 20 * (i % 2))
            site.tags = [unreal.Name("Frontier_" + kind)]     # "DVViewTag Frontier_spire" frames it for captures
        # The garrison: four frames round the site, facing out.
        for k in range(4):
            ga = math.radians(90 * k + 45 + random.uniform(-20, 20))
            gx, gy = x + math.cos(ga) * random.uniform(1300, 2400), y + math.sin(ga) * random.uniform(1300, 2400)
            e = spawn(soldier, "%s_Garrison%d" % (tag, k), (gx, gy, ground(gx, gy) + 105), rot(yaw=math.degrees(ga)), "Enemies")
            e.set_editor_property("team_id", 2)
            e.tags = [unreal.Name("DV_Frontier")]
        nav = spawn(unreal.NavMeshBoundsVolume, tag + "_Nav", (x, y, gz + 300), folder="Navigation")
        ext = nav.get_actor_bounds(False)[1]
        if ext.x > 1.0:
            nav.set_actor_scale3d(unreal.Vector(4200.0 / ext.x, 4200.0 / ext.y, 1500.0 / ext.z))
        # A trail of path pylons from the edge of the arena out to the site, neon caps every 60 m.
        steps = int((r - 9000) / 6000)
        for k in range(steps):
            t = 9000 + k * 6000 + 3000
            px, py = math.cos(a) * t + random.uniform(-250, 250), math.sin(a) * t + random.uniform(-250, 250)
            pz = ground(px, py)
            block("%s_Trail%02d" % (tag, k), (px, py, pz + 160), (60, 60, 320), N["panel"], math.degrees(a), folder="Frontier")
            block("%s_TrailCap%02d" % (tag, k), (px, py, pz + 330), (70, 70, 24), N["cyan"] if kind in ("spire", "obelisk") else N["pink"], math.degrees(a), folder="Frontier")
        if scatter_cls:
            sc = spawn(scatter_cls, tag + "_Clutter", (x, y, 0), folder="Scatter")
            sc.set_editor_property("mesh", rocks[1])
            sc.set_editor_property("material", rock_mat)
            sc.set_editor_property("count", 900)
            sc.set_editor_property("extent", unreal.Vector2D(5000.0, 5000.0))
            sc.set_editor_property("min_scale", 0.1)
            sc.set_editor_property("max_scale", 0.6)
            sc.set_editor_property("seed", B["seed"] * 10 + 50 + i)
        log("frontier site %s at %d m" % (name, int(r / 100)))
    # Hunter drones (v0.48): red-eyed pairs roaming wide loops across the open country.
    drone = unreal.load_class(None, "/Script/DeltaVDominion.DVSentryDrone")
    for k in range(6 if drone else 0):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(30000, 70000)
        hx, hy = math.cos(a) * r, math.sin(a) * r
        d = spawn(drone, "Hunter_Drone%d" % k, (hx, hy, ground(hx, hy) + 1400), folder="Enemies")
        d.set_editor_property("hunter", True)
        d.set_editor_property("patrol_radius", random.uniform(8000, 18000))
        d.set_editor_property("altitude", random.uniform(1000, 1600))
        d.set_editor_property("sight_range", 6000.0)
    power_line(mats, N)
    wrecks(mats, N)
    # A vista over the frontier from above the arena ("DVShowcase 9").
    vx, vy = -9000.0, -6000.0
    cam = spawn(unreal.CameraActor, "ShowcaseCam_9", (vx, vy, ground(vx, vy) + 4200), folder="Cameras")
    cam.set_actor_rotation(rot(pitch=-9, yaw=math.degrees(math.atan2(-vy, -vx)) + 15), False)
    cam.tags = [unreal.Name("Showcase9")]
    setp(cam.camera_component, "field_of_view", 70.0)
    # Open country: big rocks and spires all the way to the far range.
    for i in range(220):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(14000, FRONTIER_R * 0.95)
        x, y = math.cos(a) * r, math.sin(a) * r
        s = random.uniform(2.0, 9.0) * (1.0 + r / FRONTIER_R)
        place(random.choice(rocks), "Frontier_Rock_%03d" % i, (x, y, ground(x, y) - 30 * s),
              rot(pitch=random.uniform(-10, 10), yaw=random.uniform(0, 360), roll=random.uniform(-10, 10)),
              (s * random.uniform(0.7, 1.2), s * random.uniform(0.7, 1.2), s * random.uniform(0.8, 2.2)), rock_mat, "Frontier")
    if scatter_cls:
        sc = spawn(scatter_cls, "Scatter_FrontierStones", (0, 0, 0), folder="Scatter")
        sc.set_editor_property("mesh", rocks[2])
        sc.set_editor_property("material", rock_mat)
        sc.set_editor_property("count", 6000)
        sc.set_editor_property("extent", unreal.Vector2D(FRONTIER_R * 0.9, FRONTIER_R * 0.9))
        sc.set_editor_property("min_scale", 0.3)
        sc.set_editor_property("max_scale", 2.2)
        sc.set_editor_property("clump", 0.85)
        sc.set_editor_property("seed", B["seed"] * 10 + 90)
        if look()["grass"]:
            g = spawn(scatter_cls, "Scatter_FrontierGrass", (0, 0, 0), folder="Scatter")
            g.set_editor_property("mesh", make_grass_mesh())
            g.set_editor_property("material", make_grass_material())
            g.set_editor_property("count", 60000)
            g.set_editor_property("extent", unreal.Vector2D(60000.0, 60000.0))
            g.set_editor_property("min_scale", 1.0)
            g.set_editor_property("max_scale", 2.0)
            g.set_editor_property("clump", 0.9)
            g.set_editor_property("min_normal_z", 0.8)
            g.set_editor_property("cast_shadow", False)
            g.set_editor_property("seed", B["seed"] * 10 + 91)
    # The forward camp at the landing zone: Accord crew to talk to before you head out.
    folk = unreal.load_class(None, "/Script/DeltaVDominion.DVTownsfolk")
    if folk:
        crew = [("Cpl. Imani Okafor - Quartermaster", 0, "Frontier sites pay out in requisition. Clear one, I'll stock you better."),
                ("Lt. Sora Velasquez - Raven Pilot", 2, "The Jackal's fuelled. It's a long walk to those spires, Commander."),
                ("Doc Anselm Price - Field Medic", 1, "Those magenta markers? CINDER sites. Bring me back everybody, please."),
                ("Sgt. Rook Abernathy - Recon", 3, "Follow the light trails out. CINDER lines them up like breadcrumbs.")]
        for k, (who, uniform, line) in enumerate(crew):
            cx, cy = -4700 + 260 * k, -700 - 180 * (k % 2)
            f = spawn(folk, "Crew_%d" % k, (cx, cy, ground(cx, cy) + 100), rot(yaw=20 + 30 * k), "Characters")
            f.set_editor_property("display_name", who)
            f.set_editor_property("custom_line", line)
            f.set_editor_property("uniform", uniform)
            f.set_editor_property("wander_radius", 500.0)
        block("Camp_Canopy", (-4300, -760, ground(-4300, -760) + 300), (1100, 600, 20), mats["olive"], 0, folder="Characters")
        for k, (ox, oy) in enumerate([(-520, -280), (520, -280), (-520, 280), (520, 280)]):
            block("Camp_Post%d" % k, (-4300 + ox, -760 + oy, ground(-4300 + ox, -760 + oy) + 150), (14, 14, 300), mats["gunmetal"], folder="Characters")
        block("Camp_Table", (-4300, -760, ground(-4300, -760) + 80), (300, 120, 10), mats["gunmetal"], 0, folder="Characters")
        block("Camp_HoloMap", (-4300, -760, ground(-4300, -760) + 150), (240, 100, 6), N["holo"], 0, folder="Characters")


def kit(name):
    if name not in _NEON:
        _NEON[name] = lib.load_asset("/Game/Characters/Gear/" + name) or CHAMFER
    return _NEON[name]


def kbox(label, loc, size, mat, yaw=0.0, pitch=0.0, roll=0.0, folder="Frontier"):
    """A small detail box from the gear kit (bevelled, with collision), sized in cm."""
    return place(kit("SM_Kit_Box"), label, loc, rot(pitch=pitch, yaw=yaw, roll=roll), (size[0] / 100.0, size[1] / 100.0, size[2] / 100.0), mat, folder)


def kcyl(label, loc, dia, h, mat, pitch=0.0, yaw=0.0, folder="Frontier"):
    return place(kit("SM_Kit_Cyl"), label, loc, rot(pitch=pitch, yaw=yaw), (dia / 100.0, dia / 100.0, h / 100.0), mat, folder)


def cable(label, a, b, dia, mat, folder="Frontier"):
    """A straight cable or pipe run from a to b."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1.0:
        return
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.sqrt(dx * dx + dy * dy)))
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    kbox(label, mid, (length, dia, dia), mat, yaw=yaw, pitch=pitch, folder=folder)


def site_dressing(tag, x, y, mats, N):
    """The lived-in layer on every frontier site (v0.47): supply crates and fuel cells, cable runs snaking to
    the generators, antenna masts with blinking caps, hazard-striped pads, barriers, hovering sentry drones and
    holo warning panels. Seeded per site, so rebuilds match."""
    rng = random.Random(tag)
    gz = ground(x, y)
    metal = mats["gunmetal"]
    # Generators: a pair of humming units with glowing vents, cables from each to the heart of the site.
    for k in range(2):
        a = rng.uniform(0, 2 * math.pi)
        gx, gy = x + math.cos(a) * rng.uniform(1100, 1700), y + math.sin(a) * rng.uniform(1100, 1700)
        g = ground(gx, gy)
        yaw = math.degrees(a)
        kbox("%s_Gen%d" % (tag, k), (gx, gy, g + 75), (240, 140, 150), N["panel"], yaw)
        kbox("%s_GenVent%d" % (tag, k), (gx, gy, g + 152), (180, 100, 10), N["cyan"] if k else N["pink"], yaw)
        kcyl("%s_GenStack%d" % (tag, k), (gx + 60, gy, g + 220), 30, 160, metal)
        kbox("%s_GenStripe%d" % (tag, k), (gx, gy, g + 2), (300, 200, 4), mats["hazard"], yaw)
        # The cable dips to the ground and runs in, in three segments.
        p0 = (gx, gy, g + 40)
        p1 = (gx + (x - gx) * 0.35, gy + (y - gy) * 0.35, ground(gx + (x - gx) * 0.35, gy + (y - gy) * 0.35) + 6)
        p2 = (gx + (x - gx) * 0.75, gy + (y - gy) * 0.75, ground(gx + (x - gx) * 0.75, gy + (y - gy) * 0.75) + 6)
        p3 = (x + (gx - x) * 0.3, y + (gy - y) * 0.3, gz + 80)
        for j, (u, v) in enumerate(((p0, p1), (p1, p2), (p2, p3))):
            cable("%s_Cable%d_%d" % (tag, k, j), u, v, 9, mats["concrete_dark"])
    # Supply crates and fuel cells, stacked in a lot.
    lx, ly = x + rng.uniform(-1800, 1800), y + rng.uniform(-1800, 1800)
    for k in range(7):
        cx, cy = lx + rng.uniform(-350, 350), ly + rng.uniform(-350, 350)
        c = ground(cx, cy)
        w = rng.choice((90, 120, 160))
        stack = 1 + (rng.random() < 0.35)
        for j in range(stack):
            kbox("%s_Crate%d_%d" % (tag, k, j), (cx, cy, c + w * 0.35 + j * w * 0.7), (w, w * 0.8, w * 0.7),
                 rng.choice((N["white"], N["panel"], mats["olive"], mats["navy"])), rng.uniform(0, 90))
        if rng.random() < 0.5:
            kbox("%s_CrateTag%d" % (tag, k), (cx, cy, c + w * 0.72 + (stack - 1) * w * 0.7), (w * 0.5, 6, 6), N["cyan"] if k % 2 else N["pink"], rng.uniform(0, 90))
    for k in range(4):
        fx, fy = lx + rng.uniform(-400, 400), ly + rng.uniform(-400, 400)
        f = ground(fx, fy)
        kcyl("%s_Cell%d" % (tag, k), (fx, fy, f + 70), 55, 140, N["white"])
        kcyl("%s_CellBand%d" % (tag, k), (fx, fy, f + 95), 58, 10, N["violet"])
    # Antenna masts with blinking caps.
    for k in range(2):
        a = rng.uniform(0, 2 * math.pi)
        ax, ay = x + math.cos(a) * rng.uniform(600, 1400), y + math.sin(a) * rng.uniform(600, 1400)
        g = ground(ax, ay)
        h = rng.uniform(900, 1500)
        kcyl("%s_Mast%d" % (tag, k), (ax, ay, g + h / 2), 14, h, metal)
        for j in range(3):
            kbox("%s_MastDish%d_%d" % (tag, k, j), (ax, ay, g + h * (0.55 + 0.15 * j)), (60, 8, 40), metal, rng.uniform(0, 360))
        kbox("%s_MastCap%d" % (tag, k), (ax, ay, g + h + 15), (24, 24, 24), mats["strip_red"])
        for j in range(3):
            b = math.radians(120 * j)
            cable("%s_Guy%d_%d" % (tag, k, j), (ax, ay, g + h * 0.8), (ax + math.cos(b) * h * 0.4, ay + math.sin(b) * h * 0.4, ground(ax + math.cos(b) * h * 0.4, ay + math.sin(b) * h * 0.4)), 2.5, metal)
    # Barrier line on the approach.
    a = math.atan2(-y, -x)
    for k in range(3):
        bx_, by_ = x + math.cos(a) * 2400 + math.cos(a + 1.57) * (k - 1) * 420, y + math.sin(a) * 2400 + math.sin(a + 1.57) * (k - 1) * 420
        jersey("%s_Barrier%d" % (tag, k), bx_, by_, math.degrees(a) + 90 + rng.uniform(-10, 10), mats)
    # Sentry drones (v0.48, ADVSentryDrone): they patrol round the site and come for you when you're seen.
    drone = unreal.load_class(None, "/Script/DeltaVDominion.DVSentryDrone")
    for k in range(3 if drone else 0):
        a = rng.uniform(0, 2 * math.pi)
        dx, dy = x + math.cos(a) * rng.uniform(500, 1600), y + math.sin(a) * rng.uniform(500, 1600)
        d = spawn(drone, "%s_Drone%d" % (tag, k), (x, y, ground(x, y) + rng.uniform(600, 900)), folder="Enemies")
        d.set_editor_property("patrol_radius", rng.uniform(900, 1900))
        d.set_editor_property("altitude", rng.uniform(550, 850))
        d.tags = [unreal.Name("Drone_" + tag)]
    # A holo warning panel on posts, facing the way you come in.
    hx, hy = x + math.cos(a) * 2900, y + math.sin(a) * 2900
    h0 = ground(hx, hy)
    for j in (-1, 1):
        kcyl("%s_SignPost%d" % (tag, j), (hx + math.cos(a + 1.57) * j * 120, hy + math.sin(a + 1.57) * j * 120, h0 + 120), 10, 240, metal)
    kbox("%s_Sign" % tag, (hx, hy, h0 + 230), (8, 300, 120), N["holo_pink"], math.degrees(a))
    kbox("%s_SignBar" % tag, (hx, hy, h0 + 296), (10, 300, 10), N["pink"], math.degrees(a))


def power_line(mats, N):
    """A line of CINDER power pylons striding across the frontier, insulators glowing, cables slung between them:
    scale for the open country and a line to steer by."""
    rng = random.Random(B["seed"] * 3 + 1)
    a0 = rng.uniform(0, 2 * math.pi)
    metal = mats["gunmetal"]
    prev = None
    for i in range(16):
        t = -1.0 + 2.0 * i / 15.0
        # A straight line across the country, passing 450 m from the operation.
        x = math.cos(a0) * 45000 + math.cos(a0 + 1.57) * t * 95000
        y = math.sin(a0) * 45000 + math.sin(a0 + 1.57) * t * 95000
        if math.sqrt(x * x + y * y) > FRONTIER_R * 0.92:
            prev = None
            continue
        g = ground(x, y)
        h = 2600.0
        yaw = math.degrees(a0)
        for lx, ly in ((-160, -160), (160, -160), (-160, 160), (160, 160)):
            px = x + lx * math.cos(a0) - ly * math.sin(a0)
            py = y + lx * math.sin(a0) + ly * math.cos(a0)
            cable("Pylon%02d_Leg%d%d" % (i, lx > 0, ly > 0), (px, py, ground(px, py)), (x + lx * 0.25, y + ly * 0.25, g + h), 26, metal, "Frontier")
        kbox("Pylon%02d_Arm" % i, (x, y, g + h), (60, 1300, 60), metal, yaw)
        kbox("Pylon%02d_Arm2" % i, (x, y, g + h - 500), (50, 900, 50), metal, yaw)
        tips = []
        for j, (off, z) in enumerate(((-620, h), (620, h), (-420, h - 500), (420, h - 500))):
            ix = x - off * math.sin(math.radians(yaw))
            iy = y + off * math.cos(math.radians(yaw))
            kcyl("Pylon%02d_Ins%d" % (i, j), (ix, iy, g + z - 60), 34, 110, N["cyan"])
            tips.append((ix, iy, g + z - 120))
        if prev:
            for j in range(4):
                a, b = prev[j], tips[j]
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - 380)   # the sag
                cable("Pylon%02d_Wire%d_a" % (i, j), a, mid, 5, mats["concrete_dark"], "Frontier")
                cable("Pylon%02d_Wire%d_b" % (i, j), mid, b, 5, mats["concrete_dark"], "Frontier")
        prev = tips


def wrecks(mats, N):
    """Old battles out in the country: burnt-out Accord trucks and fallen frames, half sunk in the ground."""
    rng = random.Random(B["seed"] * 5 + 2)
    for i in range(7):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(15000, 80000)
        x, y = math.cos(a) * r, math.sin(a) * r
        g = ground(x, y)
        yaw = rng.uniform(0, 360)
        tilt = rng.uniform(-14, 14)
        burnt = mats["soot"] if "soot" in mats else mats["concrete_dark"]
        kbox("Wreck%d_Hull" % i, (x, y, g + 80), (520, 240, 160), burnt, yaw, pitch=tilt, roll=rng.uniform(-20, 20))
        kbox("Wreck%d_Cab" % i, (x + math.cos(math.radians(yaw)) * 220, y + math.sin(math.radians(yaw)) * 220, g + 150), (160, 220, 130), burnt, yaw, pitch=tilt)
        for j in range(3):
            wx, wy = x + rng.uniform(-300, 300), y + rng.uniform(-300, 300)
            kcyl("Wreck%d_Wheel%d" % (i, j), (wx, wy, ground(wx, wy) + 20), 110, 40, mats["concrete_dark"], pitch=90 if j else 20, yaw=rng.uniform(0, 360))
        for j in range(5):
            dx_, dy_ = x + rng.uniform(-600, 600), y + rng.uniform(-600, 600)
            kbox("Wreck%d_Debris%d" % (i, j), (dx_, dy_, ground(dx_, dy_) + 8), (rng.uniform(40, 140), rng.uniform(30, 90), 12), burnt, rng.uniform(0, 360), roll=rng.uniform(-30, 30))
        if rng.random() < 0.5:
            site_light("Wreck%d_Ember" % i, (x, y, g + 120), (1.0, 0.4, 0.1), 300.0, 900.0)


def build_skyline(mats):
    """A sci-fi skyline on every world: a space tether climbing out of the far haze with lit rings on it, and the
    dark arcologies of the colony on the horizon, banded in neon. No view ends without telling you where you are."""
    if "verge" in B["extras"]:
        return
    N = neon_mats()
    a = math.radians(random.uniform(20, 70))
    tx, ty = math.cos(a) * 900000, math.sin(a) * 900000
    tether = lib.load_asset("/Engine/BasicShapes/Cylinder")
    t = place(tether, "Sky_Tether", (tx, ty, 2400000), rot(), (60.0, 60.0, 48000.0), N["black"], "Horizon")
    t.static_mesh_component.set_collision_profile_name("NoCollision")
    for k in range(14):
        z = 40000 + k * k * 22000
        r = place(tether, "Sky_TetherRing%02d" % k, (tx, ty, z), rot(), (160.0, 160.0, 4.0), N["cyan"] if k % 3 else N["pink"], "Horizon")
        r.static_mesh_component.set_collision_profile_name("NoCollision")
    base = place(tether, "Sky_TetherBase", (tx, ty, 30000), rot(), (900.0, 900.0, 900.0), N["panel"], "Horizon")
    base.static_mesh_component.set_collision_profile_name("NoCollision")
    for i in range(9):
        ang = a + random.uniform(-0.5, 0.5)
        d = random.uniform(480000, 820000)
        x, y = math.cos(ang) * d, math.sin(ang) * d
        w, h = random.uniform(9000, 22000), random.uniform(50000, 170000)
        block("Sky_Arcology%d" % i, (x, y, h / 2 - 2000), (w, w * random.uniform(0.6, 1.0), h), N["black"], random.uniform(0, 90), folder="Horizon")
        for k in range(int(h // 18000)):
            block("Sky_ArcologyBand%d_%d" % (i, k), (x, y, 9000 + k * 18000), (w * 1.02, w * 1.02, 700), N["pink"] if (i + k) % 2 else N["cyan"], 0, folder="Horizon")


def selected_biomes():
    for a in sys.argv:
        if a.startswith("-biome="):
            name = a.split("=", 1)[1]
            return list(BIOMES.keys()) if name == "all" else name.split(",")
    return ["mars"]


try:
    for biome in selected_biomes():
        use_biome(biome)
        log("building %s -> %s" % (biome, MAP_PATH))
        build()
finally:
    if "-quit" in sys.argv:
        unreal.SystemLibrary.quit_editor()
