#include "Core/DVSentryDrone.h"
#include "Core/DVFx.h"
#include "Core/DVGameState.h"
#include "Core/DVPlayerController.h"
#include "Characters/DVSoldierCharacter.h"
#include "Combat/DVCombatEffects.h"
#include "DVGameplayTags.h"
#include "Vehicles/DVVehicleKit.h"
#include "DeltaVDominion.h"

#include "AbilitySystemComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

ADVSentryDrone::ADVSentryDrone()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicateMovement(true);
	SetNetUpdateFrequency(20.f);

	Body = CreateDefaultSubobject<USphereComponent>(TEXT("Body"));
	Body->InitSphereRadius(Radius);
	Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Body->SetCollisionResponseToChannel(DV_TRACE_WEAPON, ECR_Block);
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);	// it flies over the squad, never shoves them
	RootComponent = Body;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Box(TEXT("/Game/Characters/Gear/SM_Kit_Box.SM_Kit_Box"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Game/Characters/Gear/SM_Kit_Cyl.SM_Kit_Cyl"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Shell(TEXT("/Game/Environment/Outpost/Materials/MI_Obsidian.MI_Obsidian"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Metal(TEXT("/Game/Environment/Outpost/Materials/MI_Gunmetal.MI_Gunmetal"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GlowMat(TEXT("/Game/Dev/M_GreyBox.M_GreyBox"));
	UMaterialInterface* ShellMat = Shell.Object ? Shell.Object : Metal.Object;

	// A black shell, a band round its equator, the eye, and four rotor arms on a spinning hub.
	auto Make = [&](const TCHAR* Name, UStaticMesh* Mesh, UMaterialInterface* Mat, USceneComponent* Parent, const FVector& Loc, const FRotator& Rot, const FVector& Size)
	{
		UStaticMeshComponent* C = DVKit::Part(this, Parent, Name, Mesh, Mat, Loc, Rot, Size);
		if (C)
		{
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(true);
		}
		return C;
	};
	Make(TEXT("Shell"), Sphere.Object, ShellMat, Body, FVector::ZeroVector, FRotator::ZeroRotator, FVector(96.f, 96.f, 70.f));
	Make(TEXT("Band"), Cyl.Object, Metal.Object, Body, FVector::ZeroVector, FRotator::ZeroRotator, FVector(104.f, 104.f, 12.f));
	Eye = Make(TEXT("Eye"), Box.Object, GlowMat.Object, Body, FVector(44.f, 0.f, -6.f), FRotator::ZeroRotator, FVector(10.f, 34.f, 10.f));
	Make(TEXT("Gun"), Cyl.Object, Metal.Object, Body, FVector(30.f, 0.f, -34.f), FRotator(-90.f, 0.f, 0.f), FVector(10.f, 10.f, 50.f));
	Rotor = CreateDefaultSubobject<USceneComponent>(TEXT("Rotor"));
	Rotor->SetupAttachment(Body);
	Rotor->SetRelativeLocation(FVector(0.f, 0.f, 30.f));
	for (int32 i = 0; i < 4; ++i)
	{
		const float A = i * 90.f + 45.f;
		const FVector Dir = FRotator(0.f, A, 0.f).Vector();
		Make(*FString::Printf(TEXT("Arm%d"), i), Box.Object, Metal.Object, Rotor, Dir * 55.f, FRotator(0.f, A, 0.f), FVector(70.f, 8.f, 5.f));
		Make(*FString::Printf(TEXT("Fan%d"), i), Cyl.Object, Metal.Object, Rotor, Dir * 92.f, FRotator::ZeroRotator, FVector(44.f, 44.f, 3.f));
	}
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Body);
	Glow->SetRelativeLocation(FVector(60.f, 0.f, 0.f));
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(60.f);
	Glow->SetAttenuationRadius(700.f);
	Glow->SetCastShadows(false);
}

void ADVSentryDrone::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ADVSentryDrone, bDown);
}

void ADVSentryDrone::BeginPlay()
{
	Super::BeginPlay();
	Home = GetActorLocation();
	Health = MaxHealth * (bHunter ? 1.3f : 1.f);
	Phase = FMath::FRandRange(0.f, 2.f * PI);
	const FLinearColor EyeColor = bHunter ? FLinearColor(1.f, 0.08f, 0.05f) : FLinearColor(0.1f, 0.85f, 1.f);
	DVKit::SetGlow(Eye, EyeColor, 40.f);
	Glow->SetLightColor(EyeColor);
}

FVector ADVSentryDrone::Hover(const FVector& Where) const
{
	// Ground under the point, then the drone's altitude over it.
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(DVDroneGround), false, this);
	const FVector Top = Where + FVector(0.f, 0.f, 20000.f);
	float Ground = Where.Z - Altitude;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Top, Where - FVector(0.f, 0.f, 40000.f), ECC_Visibility, Params))
	{
		Ground = Hit.ImpactPoint.Z;
	}
	return FVector(Where.X, Where.Y, Ground + Altitude);
}

ADVSoldierCharacter* ADVSentryDrone::FindTarget() const
{
	ADVSoldierCharacter* Best = nullptr;
	float BestDist = SightRange;
	for (TActorIterator<ADVSoldierCharacter> It(GetWorld()); It; ++It)
	{
		if (It->TeamId != 1 || It->IsOutOfAction())
		{
			continue;
		}
		const float D = FVector::Dist(It->GetActorLocation(), GetActorLocation());
		if (D >= BestDist)
		{
			continue;
		}
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(DVDroneSight), false, this);
		Params.AddIgnoredActor(*It);
		if (!GetWorld()->LineTraceSingleByChannel(Hit, GetActorLocation(), It->GetActorLocation() + FVector(0.f, 0.f, 50.f), ECC_Visibility, Params))
		{
			Best = *It;
			BestDist = D;
		}
	}
	return Best;
}

void ADVSentryDrone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float T = GetWorld()->GetTimeSeconds();
	if (Rotor)
	{
		Rotor->AddLocalRotation(FRotator(0.f, (bDown ? 300.f : 1400.f) * DeltaSeconds, 0.f));
	}
	if (!HasAuthority())
	{
		return;
	}
	if (bDown)
	{
		// Spinning out: fall, tumble, and burst on the ground.
		FallSpeed += 1400.f * DeltaSeconds;
		FHitResult Hit;
		AddActorWorldOffset(FVector(0.f, 0.f, -FallSpeed * DeltaSeconds), true, &Hit);
		AddActorLocalRotation(FRotator(200.f * DeltaSeconds, 340.f * DeltaSeconds, 0.f));
		if (Hit.bBlockingHit || GetActorLocation().Z < Home.Z - 20000.f)
		{
			MulticastBurst();
			if (LastHitBy.IsValid())
			{
				DVCombat::RadialDamage(LastHitBy.Get(), GetActorLocation(), 350.f, 15.f, false);
			}
			SetLifeSpan(0.1f);
			SetActorTickEnabled(false);
		}
		return;
	}

	// Re-acquire twice a second; let go of a target that's out of action or far away.
	if (FMath::Fmod(T + Phase, 0.5f) < DeltaSeconds || (Target.IsValid() && Target->IsOutOfAction()))
	{
		Target = FindTarget();
	}
	FVector Goal;
	float Speed = 520.f;
	if (ADVSoldierCharacter* Foe = Target.Get())
	{
		// Circle the target at stand-off range, bobbing, and turn to face it.
		const FVector Offset = FRotator(0.f, FMath::RadiansToDegrees(T * 0.45f + Phase), 0.f).Vector() * 1400.f;
		Goal = Hover(Foe->GetActorLocation() + Offset) + FVector(0.f, 0.f, FMath::Sin(T * 2.f + Phase) * 60.f - 200.f);
		Speed = bHunter ? 900.f : 650.f;
		const FRotator Face = (Foe->GetActorLocation() - GetActorLocation()).Rotation();
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.f, Face.Yaw, 0.f), DeltaSeconds, 6.f));
		if (T >= NextShot)
		{
			Fire(Foe);
			if (--BurstLeft > 0)
			{
				NextShot = T + 0.16f;
			}
			else
			{
				BurstLeft = bHunter ? 4 : 3;
				NextShot = T + FMath::FRandRange(1.6f, 2.4f);
			}
		}
	}
	else
	{
		// Patrol: a slow orbit round home with a lazy bob.
		const float A = T * (bHunter ? 0.05f : 0.18f) + Phase;
		Goal = Hover(Home + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * PatrolRadius) + FVector(0.f, 0.f, FMath::Sin(T * 1.3f + Phase) * 50.f);
		const FVector Ahead = Goal - GetActorLocation();
		if (Ahead.SizeSquared2D() > 100.f)
		{
			SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.f, Ahead.Rotation().Yaw, 0.f), DeltaSeconds, 2.f));
		}
		BurstLeft = bHunter ? 4 : 3;
	}
	const FVector To = Goal - GetActorLocation();
	const float Step = FMath::Min(To.Size(), Speed * DeltaSeconds);
	if (Step > 0.5f)
	{
		AddActorWorldOffset(To.GetSafeNormal() * Step, true);
	}
}

void ADVSentryDrone::Fire(ADVSoldierCharacter* Foe)
{
	const FVector From = GetActorLocation() + GetActorForwardVector() * 60.f - FVector(0.f, 0.f, 30.f);
	const float Dist = FVector::Dist(From, Foe->GetActorLocation());
	// Accuracy falls off with range and with how fast the target is moving.
	const float Moving = FMath::Clamp(Foe->GetVelocity().Size() / 600.f, 0.f, 1.f);
	const float HitChance = FMath::Clamp(0.75f - Dist / 9000.f - 0.3f * Moving, 0.15f, 0.8f);
	const bool bHit = FMath::FRand() < HitChance;
	FVector Aim = Foe->GetActorLocation() + FVector(0.f, 0.f, 40.f);
	if (!bHit)
	{
		Aim += FMath::VRand() * FMath::FRandRange(80.f, 220.f);
	}
	UE_LOG(LogTemp, Verbose, TEXT("DVDrone %s fires at %s (%s)"), *GetName(), *Foe->GetName(), bHit ? TEXT("hit") : TEXT("miss"));
	MulticastBolt(From, Aim);
	if (!bHit)
	{
		return;
	}
	if (UAbilitySystemComponent* ASC = Foe->GetAbilitySystemComponent())
	{
		// The drone has no ability system of its own: the hit is applied to the soldier from their own, with the
		// drone as the instigator, so damage arcs point back at it.
		FGameplayEffectContextHandle Context = ASC->MakeEffectContext();
		Context.AddInstigator(this, this);
		Context.AddOrigin(From);
		FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UDVDamageEffect::StaticClass(), 1.f, Context);
		if (Spec.IsValid())
		{
			Spec.Data->SetSetByCallerMagnitude(DVTags::SetByCaller_Damage, bHunter ? 8.f : 5.f);
			ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
		}
	}
}

void ADVSentryDrone::MulticastBolt_Implementation(FVector From, FVector To)
{
	const FLinearColor C = bHunter ? FLinearColor(30.f, 1.5f, 0.6f) : FLinearColor(1.f, 12.f, 30.f);
	DVFx::Beam(GetWorld(), From, To, C, 5.f, 0.07f);
	DVFx::Flash(GetWorld(), From, bHunter ? FLinearColor(1.f, 0.15f, 0.1f) : FLinearColor(0.2f, 0.8f, 1.f), 400.f, 500.f, 0.05f);
	DVSound::At(GetWorld(), TEXT("SW_Pulse"), From, 0.45f, 1, 0.1f);
}

void ADVSentryDrone::MulticastBurst_Implementation()
{
	DVFx::Explosion(GetWorld(), GetActorLocation(), 0.5f);
}

void ADVSentryDrone::OnRep_Down()
{
	DVKit::SetGlow(Eye, FLinearColor::Black, 0.f);
	Glow->SetVisibility(false);
}

void ADVSentryDrone::TakeHit(float Damage, ADVSoldierCharacter* Shooter)
{
	if (!HasAuthority() || bDown || Damage <= 0.f)
	{
		return;
	}
	UE_LOG(LogTemp, Verbose, TEXT("DVDrone %s hit for %.0f by %s"), *GetName(), Damage, *GetNameSafe(Shooter));
	Health -= Damage;
	LastHitBy = Shooter;
	if (Shooter && !Target.IsValid())
	{
		Target = Shooter;	// shot from out of sight: it comes for whoever fired
	}
	const bool bKilled = Health <= 0.f;
	if (Shooter)
	{
		if (ADVPlayerController* PC = Cast<ADVPlayerController>(Shooter->GetController()))
		{
			PC->ClientHitConfirmed(bKilled, false);
		}
	}
	if (!bKilled)
	{
		return;
	}
	bDown = true;
	UE_LOG(LogTemp, Log, TEXT("DVDrone %s shot down by %s"), *GetName(), *GetNameSafe(Shooter));
	OnRep_Down();
	DVFx::Flash(GetWorld(), GetActorLocation(), FLinearColor(1.f, 0.5f, 0.2f), 3000.f, 900.f, 0.08f);
	if (ADVGameState* GS = GetWorld()->GetGameState<ADVGameState>())
	{
		const FString Killer = !Shooter ? FString() : Shooter->IsPlayerControlled() ? FString(TEXT("You")) : Shooter->GetSoldierName();
		GS->MulticastKillFeed(Killer, bHunter ? TEXT("CINDER hunter drone") : TEXT("CINDER sentry drone"), false);
		GS->MulticastRequisition(bHunter ? 12 : 6, TEXT("Drone down"));
	}
}
