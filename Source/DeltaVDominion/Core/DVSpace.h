#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DVSpace.generated.h"

class ADVSoldierCharacter;
class ADVGunship;
class UStaticMeshComponent;
class UPointLightComponent;

/**
 * Anything in a space battle that the Raven's guns can break: a fighter, a frigate's reactor vent. Takes damage from
 * DVCombat::RadialDamage like a vehicle hull (cannon splash and rockets), replicates its health, and tells the game mode
 * when it goes.
 */
UCLASS(Abstract)
class DELTAVDOMINION_API ADVSpaceTarget : public AActor
{
	GENERATED_BODY()

public:
	ADVSpaceTarget();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(EditAnywhere, Category = "Space") float MaxHealth = 300.f;
	/** Blast reach is measured to this sphere, not the actor's centre (a frigate vent is bigger than a fighter). */
	UPROPERTY(EditAnywhere, Category = "Space") float HitRadius = 300.f;
	UPROPERTY(EditAnywhere, Category = "Space") FString Label = TEXT("TARGET");

	bool IsDestroyed() const { return bDestroyed; }
	float GetHealthFraction() const { return MaxHealth > 0.f ? Health / MaxHealth : 0.f; }

	/** Server: Damage from Shooter's blast. */
	void TakeBlast(float Damage, ADVSoldierCharacter* Shooter);

protected:
	virtual void BeginPlay() override;
	virtual void OnDestroyedInBattle() {}
	UFUNCTION(NetMulticast, Reliable) void MulticastBlown(FVector_NetQuantize Location, float Scale);

	UPROPERTY(Replicated) float Health = 300.f;
	UPROPERTY(Replicated) bool bDestroyed = false;
};

/** A CINDER interceptor: makes attack runs on the player's Raven, breaks off, comes round again. */
UCLASS()
class DELTAVDOMINION_API ADVSpaceFighter : public ADVSpaceTarget
{
	GENERATED_BODY()

public:
	ADVSpaceFighter();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category = "Space") float Speed = 3800.f;
	UPROPERTY(EditAnywhere, Category = "Space") float TurnRate = 75.f;
	/** Centre of the battle space; fighters never stray more than LeashRadius from it. */
	FVector Anchor = FVector::ZeroVector;
	float LeashRadius = 60000.f;

protected:
	virtual void BeginPlay() override;
	virtual void OnDestroyedInBattle() override;
	UFUNCTION(NetMulticast, Unreliable) void MulticastShot(FVector_NetQuantize From, FVector_NetQuantize To);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Hull;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> EngineGlow;

	FVector Waypoint = FVector::ZeroVector;
	bool bAttacking = true;
	double LastShot = 0.0;
	double NextDecision = 0.0;
	TWeakObjectPtr<ADVGunship> Prey;
};

/** A frigate's reactor vent: the weak point to destroy. Glows hot until it's broken. */
UCLASS()
class DELTAVDOMINION_API ADVFrigateNode : public ADVSpaceTarget
{
	GENERATED_BODY()

public:
	ADVFrigateNode();

protected:
	virtual void BeginPlay() override;
	virtual void OnDestroyedInBattle() override;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Core;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;
};
