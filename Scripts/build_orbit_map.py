"""Builds /Game/Maps/Orbit: Operation Hullbreaker, a space battle over the Second Fleet's anchorage at Sirius.

The squad launches in the Raven from an Accord carrier's flight deck, into a debris field where the fleet is burning,
to burn out the four reactor vents (ADVFrigateNode) on a CINDER frigate while its interceptors (ADVSpaceFighter,
spawned by the game mode) make attack runs. Run headless (script path without spaces):
  UnrealEditor-Cmd.exe DeltaVDominion.uproject -ExecutePythonScript="<path>/build_orbit_map.py -quit" -nullrhi -unattended
Uses materials and meshes the planet builders made (the star sky, rocks, the shared kit-bash materials).
"""

import math
import random
import sys

import unreal

MAP_PATH = "/Game/Maps/Orbit"
SHARED = "/Game/Environment/Outpost/Materials/"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
lib = unreal.EditorAssetLibrary
random.seed(359)
CHAMFER = None
CHAMFER_SIZE = None


def log(msg):
    unreal.log("ORBIT " + msg)


def rot(pitch=0.0, yaw=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def mat(name):
    return lib.load_asset(SHARED + name)


def place(mesh, label, loc, rotation=None, scale=(1, 1, 1), material=None, folder="Space", shadows=True):
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(*loc), rotation or rot())
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.set_actor_scale3d(unreal.Vector(*scale))
    comp = a.static_mesh_component
    if material:
        for i in range(comp.get_num_materials()):
            comp.set_material(i, material)
    if not shadows:
        comp.set_editor_property("cast_shadow", False)
    return a


def block(label, centre, size, material, yaw=0.0, pitch=0.0, roll=0.0, folder="Space"):
    return place(CHAMFER, label, centre, rot(pitch, yaw, roll), (size[0] / CHAMFER_SIZE.x, size[1] / CHAMFER_SIZE.y, size[2] / CHAMFER_SIZE.z), material, folder)


def spawn(cls, label, loc, rotation=None, folder="Gameplay"):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*loc), rotation or rot())
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def light(label, loc, color, candelas, radius):
    l = spawn(unreal.PointLight, label, loc, folder="Lights")
    lc = l.point_light_component
    lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    lc.set_editor_property("intensity", candelas)
    lc.set_editor_property("light_color", unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    lc.set_editor_property("attenuation_radius", radius)
    lc.set_editor_property("cast_shadows", False)


def build():
    global CHAMFER, CHAMFER_SIZE
    CHAMFER = lib.load_asset("/Game/LevelPrototyping/Meshes/SM_ChamferCube")
    b = CHAMFER.get_bounds()
    CHAMFER_SIZE = unreal.Vector(b.box_extent.x * 2, b.box_extent.y * 2, b.box_extent.z * 2)
    if lib.does_asset_exist(MAP_PATH):
        levels.load_level(MAP_PATH)
        actors.destroy_actors([a for a in actors.get_all_level_actors() if not isinstance(a, unreal.WorldSettings)])
    elif not levels.new_level(MAP_PATH):
        raise RuntimeError("Could not create " + MAP_PATH)
    gunmetal, dark, red, cyan, lamp = mat("MI_Gunmetal"), mat("MI_Concrete_Dark"), mat("MI_Strip_Red"), mat("MI_Strip_Cyan"), mat("MI_Lamp")
    hazard, navy, ember = mat("MI_Hazard"), mat("MI_Container_Navy"), mat("MI_Ember")
    sphere = lib.load_asset("/Engine/BasicShapes/Sphere")

    # --- Light and sky ---------------------------------------------------------------------
    sun = spawn(unreal.DirectionalLight, "Sirius", (0, 0, 0), rot(pitch=-22, yaw=40), "Lighting")
    sun.light_component.set_editor_property("intensity", 9.0)
    sun.light_component.set_editor_property("light_color", unreal.Color(r=220, g=232, b=255, a=255))
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky = spawn(unreal.SkyLight, "SkyLight", (0, 0, 0), folder="Lighting")
    sky.light_component.set_editor_property("intensity", 0.6)
    sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    star_mat = lib.load_asset("/Game/Environment/Planets/Europa/Materials/M_StarSky")
    stars = place(sphere, "StarSky", (0, 0, 0), rot(), (50000.0, 50000.0, 50000.0), star_mat, "Sky", shadows=False)
    stars.static_mesh_component.set_collision_profile_name("NoCollision")
    # The world below: a pale blue-white ocean planet filling the lower sky, and Sirius B as a hard white point.
    planet_mat = lib.load_asset("/Game/Environment/Kestrel/M_PlanetMars")
    planet_mesh = lib.load_asset("/Game/Environment/Kestrel/SM_PlanetSphere") or sphere
    planet = place(planet_mesh, "Planet", (300000, -900000, -3200000), rot(pitch=20), (3000000 / 50.0,) * 3, planet_mat, "Sky", shadows=False)
    planet.static_mesh_component.set_collision_profile_name("NoCollision")
    pp = spawn(unreal.PostProcessVolume, "Post", (0, 0, 0), folder="Lighting")
    pp.set_editor_property("unbound", True)
    s = pp.settings
    for name, value in (("auto_exposure_bias", 0.4), ("auto_exposure_min_brightness", 0.8), ("auto_exposure_max_brightness", 3.0),
                        ("bloom_intensity", 1.0), ("vignette_intensity", 0.45), ("film_grain_intensity", 0.08), ("motion_blur_amount", 0.4)):
        try:
            s.set_editor_property("override_" + name, True)
            s.set_editor_property(name, value)
        except Exception as err:
            log("post skipped %s (%s)" % (name, err))
    pp.settings = s

    # --- The Accord carrier's flight deck: where the Raven launches ---------------------------
    dx = -22000
    block("Deck", (dx, 0, -60), (4200, 2400, 120), dark, folder="Carrier")
    block("DeckHull", (dx - 600, 0, -900), (6000, 3000, 1500), navy, folder="Carrier")
    block("DeckBridge", (dx - 2600, -900, 900), (900, 600, 1900), navy, folder="Carrier")
    block("DeckBridgeGlass", (dx - 2140, -900, 1400), (20, 560, 200), cyan, folder="Carrier")
    for i in range(6):
        block("DeckLight_%d" % i, (dx - 1800 + i * 700, 1150, 2), (300, 30, 8), cyan, folder="Carrier")
        block("DeckLightS_%d" % i, (dx - 1800 + i * 700, -1150, 2), (300, 30, 8), cyan, folder="Carrier")
    block("DeckStripe", (dx + 1700, 0, 2), (700, 80, 6), hazard, folder="Carrier")
    light("DeckFlood", (dx, 0, 900), (200, 230, 255), 9000.0, 4000.0)
    spawn(unreal.PlayerStart, "PlayerStart", (dx - 1200, 300, 110), rot(yaw=0))
    raven = spawn(unreal.load_class(None, "/Script/DeltaVDominion.DVGunship"), "Raven", (dx + 200, 0, 220), rot(yaw=0), "Vehicles")

    # --- The Second Fleet, burning ---------------------------------------------------------------
    for i, (x, y, z, l, yaw, roll) in enumerate(((-30000, 18000, 4000, 16000, 20, 8), (-8000, -26000, -6000, 12000, -35, -14),
                                                (6000, 30000, 9000, 14000, 60, 25), (-42000, -12000, -2000, 18000, 5, 0))):
        hull = block("FleetHull_%d" % i, (x, y, z), (l, l * 0.18, l * 0.16), navy, yaw, roll=roll, folder="Fleet")
        block("FleetTower_%d" % i, (x, y, z + l * 0.13), (l * 0.12, l * 0.05, l * 0.12), navy, yaw, folder="Fleet")
        for k in range(3):
            fx = x + math.cos(math.radians(yaw)) * (k - 1) * l * 0.3
            fy = y + math.sin(math.radians(yaw)) * (k - 1) * l * 0.3
            block("FleetFire_%d_%d" % (i, k), (fx, fy, z + l * 0.09), (l * 0.06, l * 0.06, l * 0.02), ember, yaw, folder="Fleet")
            light("FleetFireLight_%d_%d" % (i, k), (fx, fy, z + l * 0.1), (255, 120, 40), 30000.0, 6000.0)

    # --- The CINDER frigate and its four reactor vents -------------------------------------------
    fx, fy, fz = 26000, 2000, 2500
    block("Frigate_Hull", (fx, fy, fz), (20000, 3600, 3000), gunmetal, folder="Frigate")
    block("Frigate_Prow", (fx + 11500, fy, fz - 300), (4000, 2200, 1800), gunmetal, folder="Frigate")
    block("Frigate_Spine", (fx - 2000, fy, fz + 1900), (12000, 1200, 900), gunmetal, folder="Frigate")
    block("Frigate_Tower", (fx - 6000, fy, fz + 3200), (2000, 1000, 2200), gunmetal, folder="Frigate")
    block("Frigate_Eye", (fx - 4980, fy, fz + 3600), (40, 900, 160), red, folder="Frigate")
    for side in (-1, 1):
        block("Frigate_Strip_%d" % side, (fx, fy + side * 1810, fz), (19000, 30, 120), red, folder="Frigate")
        for k in range(5):
            block("Frigate_Turret_%d_%d" % (side, k), (fx - 8000 + k * 4000, fy + side * 1500, fz + 1700), (600, 600, 400), dark, folder="Frigate")
            block("Frigate_Barrel_%d_%d" % (side, k), (fx - 7600 + k * 4000, fy + side * 1500, fz + 1800), (900, 80, 80), dark, folder="Frigate")
    block("Frigate_Engines", (fx - 10600, fy, fz), (1200, 3000, 2400), dark, folder="Frigate")
    for k in range(3):
        block("Frigate_Exhaust_%d" % k, (fx - 11250, fy - 900 + k * 900, fz), (100, 600, 600), red, folder="Frigate")
    # Searchlights and running lights along the hull so its shape reads against the black.
    for k in range(5):
        for side in (-1, 1):
            light("Frigate_Running_%d_%d" % (k, side), (fx - 8000 + k * 4000, fy + side * 2600, fz + 800), (170, 200, 255), 60000.0, 7000.0)
    light("Frigate_Top", (fx, fy, fz + 6000), (220, 230, 255), 120000.0, 14000.0)
    node = unreal.load_class(None, "/Script/DeltaVDominion.DVFrigateNode")
    for i, (ox, oy, oz) in enumerate(((-5000, 1900, 400), (3000, 1900, -400), (-1000, -1900, 400), (6000, -1900, -200))):
        spawn(node, "ReactorVent_%d" % i, (fx + ox, fy + oy, fz + oz), folder="Frigate")

    # --- Debris field ------------------------------------------------------------------------------
    rocks = [lib.load_asset("/Game/Environment/Planets/Eridani/Meshes/SM_Rock_%02d" % k) for k in range(6)]
    rocks = [r for r in rocks if r] or [sphere]
    rock_mat = lib.load_asset("/Game/Environment/Planets/Eridani/Materials/M_Rock")
    for i in range(140):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(9000, 70000)
        x, y, z = math.cos(a) * r, math.sin(a) * r, random.uniform(-14000, 14000)
        if abs(x - dx) < 6000 and abs(y) < 6000:
            continue    # keep the launch lane clear
        sc = random.uniform(3.0, 30.0) * (0.4 + r / 70000.0)
        place(random.choice(rocks), "Asteroid_%03d" % i, (x, y, z), rot(random.uniform(0, 360), random.uniform(0, 360), random.uniform(0, 360)),
              (sc, sc * random.uniform(0.6, 1.2), sc * random.uniform(0.6, 1.1)), rock_mat, "Debris")
    for i in range(60):
        x, y, z = random.uniform(-40000, 40000), random.uniform(-30000, 30000), random.uniform(-8000, 10000)
        block("Wreckage_%02d" % i, (x, y, z), (random.uniform(200, 1600), random.uniform(100, 800), random.uniform(50, 400)), random.choice([navy, gunmetal, dark]),
              random.uniform(0, 360), random.uniform(0, 360), random.uniform(0, 360), folder="Debris")

    if not levels.save_current_level():
        raise RuntimeError("Could not save " + MAP_PATH)
    log("OK actors=%d" % len(actors.get_all_level_actors()))


try:
    build()
finally:
    if "-quit" in sys.argv:
        unreal.SystemLibrary.quit_editor()
