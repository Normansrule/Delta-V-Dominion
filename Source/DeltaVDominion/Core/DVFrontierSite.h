#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DVFrontierSite.generated.h"

class ADVSoldierCharacter;

/**
 * An open-world site out in a world's frontier (v0.46): a CINDER relay spire, a forge outpost, a crashed lander or a
 * signal obelisk, kilometres of open ground away from the operation. Placed by Scripts/build_planet_map.py with its
 * garrison (soldiers tagged DV_Frontier, which don't count toward the operation's own clear).
 *
 * The site is a directed side mission: the HUD marks it with its name and distance until it's secured, and the
 * server secures it once every frame of its garrison is down, paying requisition and calling it on the radio.
 */
UCLASS()
class DELTAVDOMINION_API ADVFrontierSite : public AActor
{
	GENERATED_BODY()

public:
	ADVFrontierSite();
	virtual void BeginPlay() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Shown on the HUD marker and in the radio call: "Relay Spire Kappa". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frontier") FString SiteName = TEXT("Relay Spire");
	/** What securing it means, for the radio: "The relay's dark. CINDER's blind on this side of the valley." */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frontier") FString SecuredLine;
	/** Garrison members within this distance belong to the site. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frontier") float Radius = 4500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Frontier") int32 Requisition = 60;

	bool IsSecured() const { return bSecured; }
	int32 GetGarrison() const { return Garrison; }
	int32 GetRemaining() const { return Remaining; }

protected:
	void Check();
	UPROPERTY(Replicated) bool bSecured = false;
	UPROPERTY(Replicated) int32 Garrison = 0;
	UPROPERTY(Replicated) int32 Remaining = 0;
	TArray<TWeakObjectPtr<ADVSoldierCharacter>> Members;
	FTimerHandle CheckTimer;
};
