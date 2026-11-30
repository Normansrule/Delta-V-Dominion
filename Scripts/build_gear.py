"""Builds the character gear library (v0.41): the shapes soldiers' and robots' kit is assembled from, and the material
it wears. Run headless like the map builders (path without spaces):
  UnrealEditor-Cmd.exe DeltaVDominion.uproject -ExecutePythonScript="<path>/build_gear.py -quit" -nullrhi -unattended

  /Game/Characters/Gear/SM_Gear_*   rounded and curved primitives (superellipsoids): a bevelled box, a soft pouch,
                                    a curved plate, a helmet shell, a rounded cylinder, a tapered wedge, a wrap visor
  /Game/Characters/Gear/M_DVGear    ripstop fabric with a printed four-colour camo, or painted metal chipped back to
                                    bare steel, by its Fabric / Camo / Metal parameters; Color and Emissive like
                                    M_GreyBox, so the C++ kit sets it the same way
Textures come from Scripts/make_surface_textures.py (T_Fabric, T_Camo, T_Worn).
"""

import math
import os
import sys

import unreal

lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
gs = unreal
GEAR = "/Game/Characters/Gear"
REBUILD = "-rebuild" in sys.argv


def log(msg):
    unreal.log("GEAR " + msg)


def spow(v, e):
    return math.copysign(abs(v) ** e, v)


def superquadric(name, e1, e2, post=None, steps=(40, 56), collision=False):
    """A superellipsoid of radius 50 (e near 0: a box with rounded edges; 1: a sphere), then reshaped by post(x, y, z)."""
    path = GEAR + "/" + name
    if lib.does_asset_exist(path) and not REBUILD:
        return lib.load_asset(path)
    dm = unreal.DynamicMesh()
    gs.GeometryScript_Primitives.append_sphere_lat_long(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 50.0, steps[0], steps[1])
    _, positions, _ = gs.GeometryScript_MeshQueries.get_all_vertex_positions(dm, False)
    pts = list(gs.GeometryScript_List.convert_vector_list_to_array(positions))
    for i, p in enumerate(pts):
        l = math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z) or 1.0
        nx, ny, nz = p.x / l, p.y / l, p.z / l
        th = math.atan2(ny, nx)
        ph = math.asin(max(-1.0, min(1.0, nz)))
        x = 50.0 * spow(math.cos(ph), e1) * spow(math.cos(th), e2)
        y = 50.0 * spow(math.cos(ph), e1) * spow(math.sin(th), e2)
        z = 50.0 * spow(math.sin(ph), e1)
        if post:
            x, y, z = post(x, y, z)
        pts[i] = unreal.Vector(x, y, z)
    gs.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, gs.GeometryScript_List.convert_array_to_vector_list(pts))
    gs.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    gs.GeometryScript_UVs.set_mesh_u_vs_from_box_projection(dm, 0, unreal.Transform(scale=unreal.Vector(1.0, 1.0, 1.0)), unreal.GeometryScriptMeshSelection())
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    o.set_editor_property("enable_nanite", False)
    o.set_editor_property("enable_collision", collision)
    mesh, _ = gs.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, o)
    if collision:
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    lib.save_loaded_asset(mesh)
    log("mesh " + name)
    return mesh


def helmet(x, y, z):
    # A high-cut shell: the rim sits level at the back and sides and rides up over the brow and the ears.
    rim = -14.0 if x < 10 else -14.0 + (x - 10) * 0.45
    if abs(y) > 30 and x > -10:
        rim = max(rim, -2.0)    # cut high over the ears
    return x, y, max(z, rim)


def plate(x, y, z):
    return x - 0.018 * y * y + 22.0, y, z    # curves back at the sides, like a chest plate round a ribcage


def visor(x, y, z):
    return x - 0.03 * y * y + 35.0, y, z


def wedge(x, y, z):
    return x * (1.0 - 0.35 * (z + 50.0) / 100.0), y * (1.0 - 0.15 * (z + 50.0) / 100.0), z


def torso(x, y, z):
    t = (z + 50.0) / 100.0      # 0 at the waist, 1 at the shoulders: a V-shaped cuirass
    return x * (0.78 + 0.22 * t), y * (0.7 + 0.3 * t), z


def limb(x, y, z):
    t = (x + 50.0) / 100.0      # along the limb (X): tapers toward the far joint
    k = 1.0 - 0.28 * t
    return x, y * k, z * k


def dome(x, y, z):
    return x, y, max(z * 0.8, -6.0)    # a shallow shell: pauldrons, knee caps, the back of a helm


def helm(x, y, z):
    # A robot's head: a rounded skull narrowing into a jaw, the brow pushed forward over the optics.
    if z < 0:
        y *= 1.0 + z / 160.0
        x *= 1.0 + z / 260.0
    if z > 5 and x > 0:
        x *= 1.06
    return x, y, z


def import_textures():
    root = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art", "Surfaces")
    tasks = []
    for asset in ("T_Fabric_M", "T_Fabric_N", "T_Camo_M", "T_Worn_M", "T_Worn_N"):
        if lib.does_asset_exist(GEAR + "/" + asset) and not REBUILD and "-surfaces" not in sys.argv:
            continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", os.path.join(root, asset + ".png"))
        task.set_editor_property("destination_path", GEAR)
        task.set_editor_property("destination_name", asset)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        tasks.append(task)
    if tasks:
        tools.import_asset_tasks(tasks)
        for task in tasks:
            name = task.get_editor_property("destination_name")
            t = lib.load_asset(GEAR + "/" + name)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if name.endswith("_N") else unreal.TextureCompressionSettings.TC_MASKS)
            t.set_editor_property("srgb", False)
            lib.save_loaded_asset(t)
        log("textures %d" % len(tasks))


def expr(mat, cls, x, y, **props):
    e = mel.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def material():
    name = "M_DVGear_v2"   # the graph version is in the name: bump it to rebuild (live assets can't be deleted)
    path = GEAR + "/" + name
    if lib.does_asset_exist(path) and not REBUILD:
        return lib.load_asset(path)
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    mat = tools.create_asset(name, GEAR, unreal.Material, unreal.MaterialFactoryNew())

    def vparam(n, v, y):
        return expr(mat, unreal.MaterialExpressionVectorParameter, -1600, y, parameter_name=n, default_value=unreal.LinearColor(v[0], v[1], v[2], 1))

    def sparam(n, v, y):
        return expr(mat, unreal.MaterialExpressionScalarParameter, -1600, y, parameter_name=n, default_value=v)

    def tex(n, y):
        return expr(mat, unreal.MaterialExpressionTextureObject, -1300, y, texture=lib.load_asset(GEAR + "/" + n))

    code = r"""
float2 uv = UV * UVScale;
float4 fm = Texture2DSample(FabM, FabMSampler, uv);
float2 fn = Texture2DSample(FabN, FabNSampler, uv).xy * 2 - 1;
float4 wm = Texture2DSample(WornM, WornMSampler, uv * 0.5);
float2 wn = Texture2DSample(WornN, WornNSampler, uv * 0.5).xy * 2 - 1;
float4 cm = Texture2DSample(CamoM, CamoMSampler, uv * 0.3);
// Camouflage: the unit colour, a tan, a dark and a light shade of it, in blots.
float3 base = Color;
float3 tan = Color * float3(0.8, 0.72, 0.55) + float3(0.045, 0.035, 0.015);
base = lerp(base, tan, cm.r * Camo);
base = lerp(base, Color * 0.42, cm.g * Camo);
base = lerp(base, Color * 1.3 + 0.01, cm.b * Camo * 0.8);
base = lerp(base, base * 0.6, cm.a * Camo * 0.5);
// Fabric: the weave's shading and wear. Plate: paint chipped back to steel where the wear mask says so.
float3 fab = base * saturate(fm.r * 2.0);
float bare = saturate(wm.g * Wear * (1.0 - Fabric));
float3 paint = base * saturate(wm.r * 2.0);
float3 col = lerp(paint, fab, Fabric);
col = lerp(col, float3(0.42, 0.42, 0.44), bare);
float2 g = lerp(wn * 0.22, fn * 0.55, Fabric);   // paint is smooth; the weave is fine
Nrm = normalize(float3(g, 1.0));
Rgh = saturate(lerp(lerp(wm.b, fm.b, Fabric) * Roughness * 1.6, 0.35, bare));
Mtl = saturate(lerp(Metal, 1.0, bare));
AOo = lerp(1.0, fm.g, Fabric * 0.8);
return col;
"""
    uv = expr(mat, unreal.MaterialExpressionTextureCoordinate, -1600, 900)
    names = [("UV", uv), ("UVScale", sparam("UVScale", 1.0, 0)), ("Color", vparam("Color", (0.3, 0.3, 0.3), -600)),
             ("Roughness", sparam("Roughness", 0.55, 100)), ("Fabric", sparam("Fabric", 0.0, 200)), ("Camo", sparam("Camo", 0.0, 300)),
             ("Metal", sparam("Metal", 0.0, 400)), ("Wear", sparam("Wear", 0.6, 500)),
             ("FabM", tex("T_Fabric_M", 1000)), ("FabN", tex("T_Fabric_N", 1150)), ("CamoM", tex("T_Camo_M", 1300)),
             ("WornM", tex("T_Worn_M", 1450)), ("WornN", tex("T_Worn_N", 1600))]
    c = expr(mat, unreal.MaterialExpressionCustom, -800, 0)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for n, _ in names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        pins.append(ci)
    c.set_editor_property("inputs", pins)
    outs = []
    for n, k in (("Nrm", unreal.CustomMaterialOutputType.CMOT_FLOAT3), ("Rgh", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                 ("Mtl", unreal.CustomMaterialOutputType.CMOT_FLOAT1), ("AOo", unreal.CustomMaterialOutputType.CMOT_FLOAT1)):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", k)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    c.set_editor_property("code", code)
    for n, src in names:
        mel.connect_material_expressions(src, "", c, n)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(c, "Nrm", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(c, "Rgh", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(c, "Mtl", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(c, "AOo", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(vparam("Emissive", (0, 0, 0), 700), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    for usage in ("MATUSAGE_SKELETAL_MESH", "MATUSAGE_STATIC_LIGHTING", "MATUSAGE_INSTANCED_STATIC_MESHES"):
        if hasattr(unreal.MaterialUsage, usage):
            mel.set_material_usage(mat, getattr(unreal.MaterialUsage, usage))
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    log("material built")
    return mat


try:
    import_textures()
    material()
    superquadric("SM_Gear_Box", 0.16, 0.16)
    superquadric("SM_Gear_Pouch", 0.4, 0.22)
    superquadric("SM_Gear_Plate", 0.12, 0.12, plate)
    superquadric("SM_Gear_Helmet", 0.75, 0.85, helmet, steps=(48, 64))
    superquadric("SM_Gear_Cyl", 0.14, 1.0)
    superquadric("SM_Gear_Wedge", 0.16, 0.16, wedge)
    superquadric("SM_Gear_Visor", 0.3, 0.2, visor)
    superquadric("SM_Gear_Ball", 1.0, 1.0)
    superquadric("SM_Gear_Torso", 0.35, 0.32, torso, steps=(48, 64))
    superquadric("SM_Gear_Limb", 0.45, 0.6, limb)
    superquadric("SM_Gear_Dome", 0.6, 0.7, dome)
    superquadric("SM_Gear_Helm", 0.55, 0.5, helm, steps=(48, 64))
    # The vehicle and ship kit (v0.43): the same bevelled box and rounded cylinder, with collision, so hulls, decks and
    # the walker's back stay solid where the C++ kit makes them so.
    superquadric("SM_Kit_Box", 0.1, 0.1, collision=True, steps=(32, 40))
    superquadric("SM_Kit_Cyl", 0.1, 1.0, collision=True, steps=(32, 40))
    log("OK")
finally:
    if "-quit" in sys.argv:
        unreal.SystemLibrary.quit_editor()
