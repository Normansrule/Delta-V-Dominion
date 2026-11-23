#include "Core/DVSpace.h"
#include "DeltaVDominion.h"
#include "Core/DVFx.h"
#include "Core/DVGameMode.h"
#include "Characters/DVSoldierCharacter.h"
#include "Vehicles/DVGunship.h"
#include "Vehicles/DVVehicleKit.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

// ---------------------------------------------------------------------------
// Target
// ---------------------------------------------------------------------------

ADVSpaceTarget::ADVSpaceTarget()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void ADVSpaceTarget::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ADVSpaceTarget, Health);
	DOREPLIFETIME(ADVSpaceTarget, bDestroyed);
}

void ADVSpaceTarget::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
}

void ADVSpaceTarget::TakeBlast(float Damage, ADVSoldierCharacter* Shooter)
{
	if (!HasAuthority() || bDestroyed || Damage <= 0.f || (Shooter && Shooter->TeamId != 1))
	{
		return;
	}
	Health = FMath::Max(0.f, Health - Damage);
	if (Health <= 0.f)
	{
		bDestroyed = true;
		MulticastBlown(GetActorLocation(), HitRadius / 300.f);
		OnDestroyedInBattle();
		if (ADVGameMode* GM = GetWorld()->GetAuthGameMode<ADVGameMode>())
		{
			GM->OnSpaceTargetDown(this);
		}
	}
}

void ADVSpaceTarget::MulticastBlown_Implementation(FVector_NetQuantize Location, float Scale)
{
	DVFx::Explosion(GetWorld(), Location, FMath::Clamp(Scale, 0.6f, 3.f));
	DVSound::At(GetWorld(), TEXT("SW_Explosion"), Location, 1.f, 2);
}

// ---------------------------------------------------------------------------
// Fighter
// ---------------------------------------------------------------------------

namespace DVSpaceParts	// named: unity builds merge anonymous namespaces
{
	UStaticMeshComponent* Part(AActor* Owner, USceneComponent* Parent, const TCHAR* Name, UStaticMesh* Mesh, UMaterialInterface* Mat,
		const FVector& Loc, const FRotator& Rot, const FVector& Size)
	{
		UStaticMeshComponent* C = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Parent);
		C->SetStaticMesh(Mesh);
		C->SetMaterial(0, Mat);
		// Guns find it (weapon and visibility traces), nothing else bumps into it.
		C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		C->SetCollisionResponseToAllChannels(ECR_Ignore);
		C->SetCollisionResponseToChannel(DV_TRACE_WEAPON, ECR_Block);
		C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		C->SetRelativeLocationAndRotation(Loc, Rot);
		const FVector Extent = Mesh ? Mesh->GetBounds().BoxExtent * 2.f : FVector(100.f);
		C->SetRelativeScale3D(Size / Extent);
		return C;
	}
}

ADVSpaceFighter::ADVSpaceFighter()
{
	PrimaryActorTick.bCanEverTick = true;
	SetReplicateMovement(true);
	MaxHealth = 220.f;
	HitRadius = 500.f;
	Label = TEXT("INTERCEPTOR");

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Box(TEXT("/Game/LevelPrototyping/Meshes/SM_ChamferCube.SM_ChamferCube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Gunmetal(TEXT("/Game/Environment/Outpost/Materials/MI_Gunmetal.MI_Gunmetal"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Glow(TEXT("/Game/Dev/M_GreyBox.M_GreyBox"));
	// A dart: long nose, swept wings, twin tail fins, a red cockpit slit and a hot engine.
	Hull = DVSpaceParts::Part(this, GetRootComponent(), TEXT("Hull"), Box.Object, Gunmetal.Object, FVector::ZeroVector, FRotator::ZeroRotator, FVector(900.f, 160.f, 120.f));
	for (const float S : { -1.f, 1.f })
	{
		DVSpaceParts::Part(this, GetRootComponent(), S < 0 ? TEXT("WingL") : TEXT("WingR"), Box.Object, Gunmetal.Object, FVector(-120.f, 330.f * S, 0.f), FRotator(0.f, -25.f * S, 0.f), FVector(420.f, 420.f, 20.f));
		DVSpaceParts::Part(this, GetRootComponent(), S < 0 ? TEXT("FinL") : TEXT("FinR"), Box.Object, Gunmetal.Object, FVector(-380.f, 120.f * S, 110.f), FRotator(0.f, 0.f, 20.f * S), FVector(200.f, 15.f, 180.f));
	}
	UStaticMeshComponent* Slit = DVSpaceParts::Part(this, GetRootComponent(), TEXT("Slit"), Box.Object, Glow.Object, FVector(250.f, 0.f, 62.f), FRotator::ZeroRotator, FVector(160.f, 70.f, 8.f));
	UStaticMeshComponent* Engine = DVSpaceParts::Part(this, GetRootComponent(), TEXT("Engine"), Box.Object, Glow.Object, FVector(-460.f, 0.f, 0.f), FRotator::ZeroRotator, FVector(30.f, 120.f, 90.f));
	EngineGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("EngineGlow"));
	EngineGlow->SetupAttachment(GetRootComponent());
	EngineGlow->SetRelativeLocation(FVector(-520.f, 0.f, 0.f));
	EngineGlow->SetLightColor(FLinearColor(1.f, 0.25f, 0.1f));
	EngineGlow->SetIntensity(8000.f);
	EngineGlow->SetAttenuationRadius(1500.f);
	EngineGlow->SetCastShadows(false);
	Slit->ComponentTags.Add(TEXT("DVRedGlow"));
	Engine->ComponentTags.Add(TEXT("DVRedGlow"));
}

void ADVSpaceFighter::BeginPlay()
{
	Super::BeginPlay();
	for (UActorComponent* C : GetComponents())
	{
		if (UStaticMeshComponent* M = Cast<UStaticMeshComponent>(C); M && M->ComponentHasTag(TEXT("DVRedGlow")))
		{
			DVKit::SetGlow(M, FLinearColor(1.f, 0.12f, 0.04f), 30.f);
		}
	}
	Waypoint = GetActorLocation();
}

void ADVSpaceFighter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority() || bDestroyed)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Prey.IsValid())
	{
		for (TActorIterator<ADVGunship> It(GetWorld()); It; ++It)
		{
			if (It->GetController())
			{
				Prey = *It;
				break;
			}
		}
	}
	const ADVGunship* Target = Prey.Get();
	// Attack runs: head for the Raven, break off past it to a point out in the field, come round again.
	if (Target && Now >= NextDecision)
	{
		const float Dist = FVector::Dist(Target->GetActorLocation(), GetActorLocation());
		if (bAttacking && Dist < 2500.f)
		{
			bAttacking = false;
			Waypoint = Target->GetActorLocation() + FMath::VRand() * FMath::FRandRange(7000.f, 12000.f);
			NextDecision = Now + FMath::FRandRange(4.f, 7.f);
		}
		else if (!bAttacking)
		{
			bAttacking = true;
			NextDecision = Now + 1.f;
		}
	}
	FVector Goal = bAttacking && Target ? Target->GetActorLocation() + Target->GetVelocity() * 0.6f : Waypoint;
	if (FVector::Dist(Goal, Anchor) > LeashRadius)
	{
		Goal = Anchor;
	}
	const FVector Want = (Goal - GetActorLocation()).GetSafeNormal();
	const FQuat Current = GetActorQuat();
	const FQuat Desired = Want.ToOrientationQuat();
	const float MaxStep = FMath::DegreesToRadians(TurnRate) * DeltaSeconds;
	const float Angle = Current.AngularDistance(Desired);
	const FQuat Next = Angle <= MaxStep ? Desired : FQuat::Slerp(Current, Desired, MaxStep / Angle);
	// Bank into the turn so it reads as flying, not sliding.
	const float Bank = FMath::Clamp(FVector::DotProduct(Current.GetRightVector(), Want) * 70.f, -60.f, 60.f);
	FRotator Rot = Next.Rotator();
	Rot.Roll = FMath::FInterpTo(GetActorRotation().Roll, Bank, DeltaSeconds, 3.f);
	SetActorLocationAndRotation(GetActorLocation() + Next.GetForwardVector() * Speed * DeltaSeconds, Rot);

	// Guns: short bursts when the Raven is in the nose cone and in range.
	if (Target && bAttacking && Now - LastShot > 0.22)
	{
		const FVector To = Target->GetActorLocation() - GetActorLocation();
		if (To.Size() < 9000.f && FVector::DotProduct(To.GetSafeNormal(), GetActorForwardVector()) > 0.985f)
		{
			LastShot = Now;
			const bool bHit = FMath::FRand() < 0.35f;
			const FVector Impact = bHit ? Target->GetActorLocation() + FMath::VRand() * 200.f : Target->GetActorLocation() + FMath::VRand() * 900.f;
			if (bHit)
			{
				if (UDVSeatComponent* Seat = UDVSeatComponent::FindOn(const_cast<ADVGunship*>(Target)))
				{
					Seat->ApplyHullDamage(9.f, nullptr, true);
				}
			}
			MulticastShot(GetActorLocation() + GetActorForwardVector() * 500.f, Impact);
		}
	}
}

void ADVSpaceFighter::MulticastShot_Implementation(FVector_NetQuantize From, FVector_NetQuantize To)
{
	DVFx::Beam(GetWorld(), From, To, FLinearColor(60.f, 4.f, 2.f), 8.f, 0.06f);
	DVSound::At(GetWorld(), TEXT("SW_Pulse"), From, 0.5f, 1);
}

void ADVSpaceFighter::OnDestroyedInBattle()
{
	SetActorHiddenInGame(true);
	SetActorTickEnabled(false);
	SetLifeSpan(2.f);
}

// ---------------------------------------------------------------------------
// Frigate node
// ---------------------------------------------------------------------------

ADVFrigateNode::ADVFrigateNode()
{
	PrimaryActorTick.bCanEverTick = false;
	MaxHealth = 900.f;
	HitRadius = 600.f;
	Label = TEXT("REACTOR VENT");
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GlowMat(TEXT("/Game/Dev/M_GreyBox.M_GreyBox"));
	Core = DVSpaceParts::Part(this, GetRootComponent(), TEXT("Core"), Sphere.Object, GlowMat.Object, FVector::ZeroVector, FRotator::ZeroRotator, FVector(500.f, 500.f, 500.f));
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(GetRootComponent());
	Glow->SetLightColor(FLinearColor(1.f, 0.3f, 0.08f));
	Glow->SetIntensity(40000.f);
	Glow->SetAttenuationRadius(4000.f);
	Glow->SetCastShadows(false);
}

void ADVFrigateNode::BeginPlay()
{
	Super::BeginPlay();
	DVKit::SetGlow(Core, FLinearColor(1.f, 0.35f, 0.06f), 25.f);
}

void ADVFrigateNode::OnDestroyedInBattle()
{
	DVKit::SetGlow(Core, FLinearColor(0.05f, 0.04f, 0.04f), 0.f);
	Glow->SetIntensity(0.f);
}
