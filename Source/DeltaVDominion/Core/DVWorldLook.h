#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DVWorldLook.generated.h"

class UMaterialParameterCollection;

/**
 * The world coat for this map (v0.40): how much dust or snow has settled on every upward face, how wet everything is,
 * and the colour of the dust. Every structure, vehicle and rock material reads these from MPC_DVWorld, so one actor
 * per map makes the whole kit-bashed world look like it belongs to its planet. Weather fronts add to it while they
 * blow: rain and monsoons soak the ground into mirror puddles, blizzards pile snow on the tops. Cosmetic, so every
 * machine runs its own from the replicated front strength.
 */
UCLASS()
class DELTAVDOMINION_API ADVWorldLook : public AActor
{
	GENERATED_BODY()

public:
	ADVWorldLook();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category = "Look") FLinearColor DustColor = FLinearColor(0.3f, 0.22f, 0.15f, 1.f);
	UPROPERTY(EditAnywhere, Category = "Look", meta = (ClampMin = "0", ClampMax = "1")) float Dust = 0.f;
	UPROPERTY(EditAnywhere, Category = "Look", meta = (ClampMin = "0", ClampMax = "1")) float Snow = 0.f;
	UPROPERTY(EditAnywhere, Category = "Look", meta = (ClampMin = "0", ClampMax = "1")) float Wet = 0.f;

	/** Puts the coat back to nothing (the Kestrel, the galaxy map): called when a map without one loads. */
	static void Clear(UObject* WorldContext);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Push(float WetNow, float SnowNow) const;
	float ShownWet = -1.f;
	float ShownSnow = -1.f;
};
