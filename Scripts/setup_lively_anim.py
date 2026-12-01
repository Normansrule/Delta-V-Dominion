"""Reparents the characters' animation blueprints onto UDVLivelyAnimInstance (v0.46), so every soldier, war-frame and
townsperson gets the procedural life layer (breathing, sway, turn lean, low ready, a wandering gaze) on top of the
authored animation. Their graphs are untouched. Run headless:
  UnrealEditor-Cmd.exe DeltaVDominion.uproject -ExecutePythonScript="<path>/setup_lively_anim.py -quit" -nullrhi -unattended
"""

import sys

import unreal

ABPS = ["/Game/Variant_Shooter/Anims/ABP_TP_Rifle", "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"]

try:
    lively = unreal.load_class(None, "/Script/DeltaVDominion.DVLivelyAnimInstance")
    for path in ABPS:
        bp = unreal.EditorAssetLibrary.load_asset(path)
        if not bp or not lively:
            unreal.log_warning("LIVELY missing %s" % path)
            continue
        gen = bp.generated_class()
        parent = unreal.SystemLibrary.get_class_display_name(gen.get_super_class()) if hasattr(gen, "get_super_class") else "?"
        unreal.log("LIVELY %s parent was %s" % (path, parent))
        unreal.BlueprintEditorLibrary.reparent_blueprint(bp, lively)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        unreal.EditorAssetLibrary.save_loaded_asset(bp)
        unreal.log("LIVELY reparented %s" % path)
    unreal.log("LIVELY OK")
finally:
    if "-quit" in sys.argv:
        unreal.SystemLibrary.quit_editor()
