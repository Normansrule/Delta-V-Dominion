#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInterface;

/** Who is wearing the kit: each faction's armour has its own silhouette, not just its own paint. */
enum class EDVArmourStyle : uint8
{
	Marine,		// Accord marines: covered high-cut helmet, smoked AR visor, plate carrier with pouches, pack, pads
	WarFrame,	// CINDER war-frames: armoured military robots, graphite plate over a hydraulic endoskeleton
	Clockwork,	// Brasshaven constables: a brass helmet like a bell, twin amber lenses, a boiler on the back
	Helper,		// Nana's helper-bots: a round dome head with two rosy eyes, a soft apron plate
	Civilian,	// townsfolk (v0.43): work clothes, a cap, hood or wrap, a vest, a satchel, boots
};

/**
 * The shapes and material the kit is built from (v0.41): bevelled and curved gear primitives made by
 * Scripts/build_gear.py, and M_DVGear (fabric with printed camo, or painted metal chipped to steel). Box/Sphere/
 * Cylinder are the plain fallbacks if the gear library is missing.
 */
struct FDVArmourMeshes
{
	UStaticMesh* Box = nullptr;
	UStaticMesh* Sphere = nullptr;
	UStaticMesh* Cylinder = nullptr;
	UMaterialInterface* Base = nullptr;	// Color and Emissive parameters (M_DVGear, or M_GreyBox)
	UStaticMesh* GearBox = nullptr;
	UStaticMesh* Pouch = nullptr;
	UStaticMesh* Plate = nullptr;
	UStaticMesh* Helmet = nullptr;
	UStaticMesh* Cyl = nullptr;
	UStaticMesh* Wedge = nullptr;
	UStaticMesh* Visor = nullptr;
	UStaticMesh* Ball = nullptr;
	UStaticMesh* Torso = nullptr;	// v0.42 sculpted shapes: a V-shaped cuirass, tapered limb shells, a shallow dome, a robot helm
	UStaticMesh* Limb = nullptr;
	UStaticMesh* Dome = nullptr;
	UStaticMesh* Helm = nullptr;
};

/**
 * Kit-bashed armour bolted to a mannequin's skeleton. Pieces are placed against the body's bones in the pose the
 * skeleton is in when the kit is built, then attached to those bones, so they follow every animation afterwards.
 * Limb plates are aligned along the limb (from one joint to the next), so they sit right whatever the pose was.
 */
namespace DVArmour
{
	/** Builds the kit on Body (owned by Owner), replacing any earlier kit in Parts. Paint tints the main plates or
	 *  camouflage. Variant (0-3) picks a role: rifleman, medic, radio operator or gunner for marines; trooper, hunter,
	 *  breacher or sentinel for war-frames. bHideHead hides the helmet from the owning player's first-person camera. */
	DELTAVDOMINION_API void Build(AActor* Owner, USkeletalMeshComponent* Body, EDVArmourStyle Style, const FLinearColor& Paint,
		const FDVArmourMeshes& Meshes, TArray<UStaticMeshComponent*>& Parts, bool bHideHead, int32 Variant = 0);

	/** Dresses the body itself in Base (camouflage fatigues for marines, a graphite endoskeleton for war-frames).
	 *  Returns false if Base isn't the gear material. */
	DELTAVDOMINION_API bool SkinBody(USkeletalMeshComponent* Body, EDVArmourStyle Style, const FLinearColor& Paint, UMaterialInterface* Base);

	/** Loads the gear library at runtime (for actors without constructor references). Returns false if it's missing. */
	DELTAVDOMINION_API bool LoadGear(FDVArmourMeshes& Out);

	/** Darkens the optics of a kit whose wearer is down or calmed. */
	DELTAVDOMINION_API void SetOptics(TArray<UStaticMeshComponent*>& Parts, bool bOn);
}
