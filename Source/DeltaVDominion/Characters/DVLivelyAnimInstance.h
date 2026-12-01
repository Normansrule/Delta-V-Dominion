#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "DVLivelyAnimInstance.generated.h"

/** What the procedural layer needs from the pawn, copied on the game thread each update. */
struct FDVLivelyInputs
{
	float Time = 0.f;
	float Seed = 0.f;
	float Speed = 0.f;		// cm/s, ground
	float TurnRate = 0.f;	// deg/s, smoothed
	float Relax = 0.f;		// 0 combat-ready .. 1 at ease (rifle lowered, looking about)
	bool bArmed = false;
	bool bDead = false;
};

/**
 * The procedural life layer (v0.46) that runs after the animation graph of every character: breathing in the chest
 * and shoulders, a slow idle sway, leaning into turns, a forward lean when moving, a lowered rifle and a wandering
 * gaze when at ease, all small and smoothed so the authored animation still reads. The graph is evaluated as
 * normal, then the proxy adds rotations to a handful of spine, neck, head and clavicle bones.
 *
 * The animation blueprints (ABP_TP_Rifle for soldiers, ABP_Unarmed for townsfolk) are reparented onto this class by
 * Scripts/setup_lively_anim.py, so they keep their graphs and gain the layer.
 */
struct FDVLivelyProxy : public FAnimInstanceProxy
{
	FDVLivelyProxy() = default;
	explicit FDVLivelyProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	FDVLivelyInputs In;

protected:
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode) override;
};

UCLASS(Transient, Blueprintable)
class DELTAVDOMINION_API UDVLivelyAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Scales the whole layer (0 off). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lively") float Liveliness = 1.f;

	FDVLivelyInputs Gather(float DeltaSeconds);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FDVLivelyProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete static_cast<FDVLivelyProxy*>(InProxy); }

	float Clock = 0.f;
	float SmoothTurn = 0.f;
	float LastYaw = 0.f;
	float Relax = 0.f;
	float CalmFor = 0.f;
	bool bHaveYaw = false;
};
