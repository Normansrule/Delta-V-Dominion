#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GenericTeamAgentInterface.h"
#include "DVSentryDrone.generated.h"

class ADVSoldierCharacter;
class USphereComponent;
class UStaticMeshComponent;
class UPointLightComponent;

/**
 * A CINDER sentry drone (v0.48): a black sphere on a ring of rotor arms with one glowing eye. It patrols an orbit
 * round its home (a frontier site, or a long loop across the open country), and when a squad soldier comes within
 * sight it closes to a stand-off range, circles them and fires short bursts of bolts. Fragile but fast: shoot it
 * down and it spins out and bursts. Server-authoritative; movement replicates.
 */
UCLASS()
class DELTAVDOMINION_API ADVSentryDrone : public AActor, public IGenericTeamAgentInterface
{
	GENERATED_BODY()

public:
	ADVSentryDrone();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual FGenericTeamId GetGenericTeamId() const override { return FGenericTeamId(2); }

	/** How far out it patrols round its home, and how high over the ground it flies. */
	UPROPERTY(EditAnywhere, Category = "Drone") float PatrolRadius = 1500.f;
	UPROPERTY(EditAnywhere, Category = "Drone") float Altitude = 700.f;
	UPROPERTY(EditAnywhere, Category = "Drone") float SightRange = 4500.f;
	UPROPERTY(EditAnywhere, Category = "Drone") float MaxHealth = 90.f;
	/** Red-eyed hunters (roaming the open country) hit harder than the cyan-eyed site sentries. */
	UPROPERTY(EditAnywhere, Category = "Drone") bool bHunter = false;

	/** Server: a hit from Shooter (bullets, blasts, rams). */
	void TakeHit(float Damage, ADVSoldierCharacter* Shooter);
	bool IsDown() const { return bDown; }

	static constexpr float Radius = 64.f;	// the hit sphere is a little bigger than the shell: forgiving to shoot

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Eye;
	UPROPERTY() TObjectPtr<USceneComponent> Rotor;
	UPROPERTY() TObjectPtr<UPointLightComponent> Glow;

	UFUNCTION(NetMulticast, Unreliable) void MulticastBolt(FVector From, FVector To);
	UFUNCTION(NetMulticast, Reliable) void MulticastBurst();
	UFUNCTION() void OnRep_Down();
	UPROPERTY(ReplicatedUsing = OnRep_Down) bool bDown = false;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	ADVSoldierCharacter* FindTarget() const;
	void Fire(ADVSoldierCharacter* Target);
	FVector Hover(const FVector& Where) const;

	FVector Home = FVector::ZeroVector;
	float Health = 110.f;
	float Phase = 0.f;
	float NextShot = 0.f;
	int32 BurstLeft = 0;
	float FallSpeed = 0.f;
	TWeakObjectPtr<ADVSoldierCharacter> Target;
	TWeakObjectPtr<ADVSoldierCharacter> LastHitBy;
};
